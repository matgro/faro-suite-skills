import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { FaroBand, Icon, ListItem, ListName, Look, Mood, ProjectIcons } from '../types'

// Barra de FARO encima del prompt. La mascota es un pez con farol, sobre
// el isotipo de Mefiboset, que cambia según el estado: nada con un RM, persigue
// un bicho con un BUG, espera mirando al texto, duerme sin trabajo y anda entre
// niebla fuera de un workspace. En la app de escritorio es un SVG animado; en la terminal, un PNG.
// Un botón la cambia por el faro y la elección se recuerda entre sesiones. Los
// íconos de .faro-band/ en la raíz del proyecto reemplazan a los dos. Al lado:
// nombre, código, versión, estado del proyecto y el recorrido del RM o BUG.
// Cuatro botones despliegan work items, DF, entregables y media; tocar un ítem
// escribe en el prompt el pedido de abrirlo en el panel de archivos.
// Sólo lee archivos del workspace; no los escribe ni consulta el gestor. Lo único
// que guarda es el logo elegido, en el almacén propio del mod.

const band = atom({ plugin: 'faro-band', key: 'band' } as const, null, { shape: 'band-4' })
const isHidden = atom({ plugin: 'faro-band', key: 'isHidden' } as const, false)
const blink = atom({ plugin: 'faro-band', key: 'blink' } as const, false)
const openList = atom({ plugin: 'faro-band', key: 'openList' } as const, null)
const look = atom({ plugin: 'faro-band', key: 'look' } as const, 'pez')

/** Juegos de imágenes de la barra: assets/<logo>-<estado>. */
const LOOKS: readonly Look[] = ['pez', 'faro']
/** Clave del logo elegido en el almacén del mod, que dura entre sesiones. */
const LOOK_KEY = 'look'

/** Columnas desde las que la barra usa tres renglones. */
const WIDE_MIN_COLUMNS = 70
/** Carpeta de íconos propios del proyecto, fuera de context/ para no tocar el contrato. */
const ICONS_DIR = '.faro-band'
/** Nombres fijos de los íconos propios: uno para todos los estados o uno por estado. */
const ICON_NAMES = ['logo', 'rm', 'bug', 'espera', 'libre', 'niebla'] as const
/** Ubicación anterior del logo, leída sólo si no hay .faro-band/. */
const LEGACY_LOGO = '.claude/faro-logo.png'
/** Lo más que la barra acepta de un SVG. */
const SVG_MAX = 131072

/** Ciclo de un RM o BUG: la ruta siguiente del workflow marca el tramo actual. */
const STEPS: readonly { label: string; routes: readonly string[] }[] = [
  { label: 'ingeniería', routes: ['faro-req-ingenieria'] },
  { label: 'análisis', routes: ['faro-req-analisis-tecnico'] },
  { label: 'desarrollo', routes: ['faro-req-desarrollo', 'faro-ux'] },
  { label: 'QA', routes: ['faro-qa-ejecucion'] },
  { label: 'validación', routes: ['faro-req-validacion'] },
  { label: 'cierre', routes: ['faro-cierre', 'faro-entrega'] },
]

/** Ítems que una lista muestra; el resto se resume en una línea. */
const LIST_MAX = 30

const LISTS: readonly { name: ListName; label: string }[] = [
  { name: 'workItems', label: 'Work items' },
  { name: 'df', label: 'DF' },
  { name: 'entregables', label: 'Entregables' },
  { name: 'media', label: 'Media' },
]

/** Tope de lectura de un catálogo. */
const CATALOG_MAX = 262144

const NO_LISTS: Record<ListName, ListItem[]> = { workItems: [], df: [], entregables: [], media: [] }

const MOOD_COLOR: Record<Mood, string> = {
  rm: '#FFC96B',
  bug: '#FF6B5B',
  espera: '#FFA62B',
  libre: 'gray',
  niebla: 'gray',
}

/** Ámbar apagado para la línea de espera debajo del título. */
const WAITING_SOFT = '#B8955E'

const STATE_COLOR: Record<string, string> = {
  available: 'green',
  initializing: '#FFA62B',
  new: '#FFA62B',
  disabled: 'gray',
}

type Json = Record<string, unknown>

async function readText($: EngineInterface, path: string, length = 65536): Promise<string | null> {
  try {
    return await $.fs.read(path, { length })
  } catch {
    return null
  }
}

async function readJson($: EngineInterface, path: string): Promise<Json | null> {
  const text = await readText($, path)
  if (text === null) return null
  try {
    const parsed: unknown = JSON.parse(text)
    return parsed !== null && typeof parsed === 'object' ? (parsed as Json) : null
  } catch {
    return null
  }
}

/** Un PNG en base64; null si falta. */
async function png($: EngineInterface, path: string): Promise<string | null> {
  try {
    return (await $.fs.read(path, { as: 'bytes' })).base64
  } catch {
    return null
  }
}

function pick(obj: unknown, key: string): unknown {
  return obj !== null && typeof obj === 'object' ? (obj as Json)[key] : undefined
}

function str(value: unknown): string | null {
  return typeof value === 'string' && value.trim() !== '' ? value.trim() : null
}

/** Etiqueta corta de un valor de workflow (texto u objeto). */
function label(value: unknown): string | null {
  const text = str(value)
  if (text !== null) return text
  for (const key of ['label', 'reason', 'type', 'kind', 'who', 'id']) {
    const inner = str(pick(value, key))
    if (inner !== null) return inner
  }
  return value !== null && value !== undefined ? 'una respuesta' : null
}

/** Primer valor no nulo de `key:` en el YAML del perfil, a la sangría dada. */
function yamlValue(text: string, key: string, indent: string): string | null {
  const match = text.match(new RegExp(`^${indent}${key}:[ \\t]*["']?([^"'#\\n]*?)["']?[ \\t]*(?:#.*)?$`, 'm'))
  const value = match?.[1]?.trim()
  return value && value !== 'null' && value !== '~' && value !== 'PENDIENTE' ? value : null
}

/** Versión del frontmatter de faro/SKILL.md. */
async function suiteVersion($: EngineInterface, path: string): Promise<string | null> {
  const text = await readText($, path, 8192)
  const front = text?.match(/^---\n([\s\S]*?)\n---/)?.[1]
  return front?.match(/^version:\s*["']?([^"'\s]+)/m)?.[1] ?? null
}

/** Código del proyecto según el proveedor de seguimiento del perfil. */
function projectCode(profile: string): string | null {
  const front = profile.match(/^---\n([\s\S]*?)\n---/)?.[1] ?? ''
  const provider = yamlValue(front, 'provider', ' {2}')?.toUpperCase()
  const jira = yamlValue(front, 'project_key', ' {4}')
  const plane = yamlValue(front, 'project_identifier', ' {4}')
  const azure = yamlValue(front, 'project', ' {4}')
  if (provider === 'JIRA') return jira
  if (provider === 'PLANE') return plane
  if (provider === 'AZURE_DEVOPS') return azure
  return jira ?? plane ?? azure
}

/** Documento principal de cada ID según un catálogo FARO: la columna «Documento principal». */
async function mainDocuments($: EngineInterface, path: string): Promise<Map<string, string>> {
  const names = new Map<string, string>()
  let idColumn = -1
  let nameColumn = -1
  for (const line of ((await readText($, path, CATALOG_MAX)) ?? '').split(/\r?\n/)) {
    if (!line.startsWith('|')) {
      nameColumn = -1
      continue
    }
    const cells = line.split('|').map(cell => cell.trim().replace(/^`|`$/g, ''))
    if (cells.includes('Documento principal')) {
      idColumn = cells.indexOf('ID')
      nameColumn = cells.indexOf('Documento principal')
      continue
    }
    const id = cells[idColumn]
    const name = nameColumn < 0 ? undefined : cells[nameColumn]
    // Sólo un nombre de archivo: el catálogo no puede apuntar fuera del expediente.
    if (id && name && /^[^\\/]+\.md$/.test(name)) names.set(id, name)
  }
  return names
}

/** Título del expediente: `title:` del front matter o el primer encabezado, sin el ID. */
async function workItemTitle($: EngineInterface, root: string, id: string, main: string): Promise<string | null> {
  const text = await readText($, `${root}/${main}`, 16384)
  if (text === null) return null
  const front = text.match(/^---\n([\s\S]*?)\n---/)?.[1]
  const title = (front && yamlValue(front, 'title', '')) ?? text.match(/^#\s+(.+)$/m)?.[1]?.trim() ?? null
  if (title === null) return null
  return title.replace(new RegExp(`^${id}\\s*[-—:·]?\\s*`), '').trim() || null
}

/** Entradas de una carpeta; vacía si no existe. */
async function entries($: EngineInterface, path: string, kind: 'file' | 'dir') {
  try {
    return (await $.fs.list(path)).filter(entry => entry.kind === kind && !entry.name.startsWith('.'))
  } catch {
    return []
  }
}

/** Expedientes (RM/BUG/TEC/INC o DF): una carpeta por ID, con su título.
 * El ítem apunta al documento principal del catálogo, o `<ID>.md` si no figura; si no está, a la carpeta. */
async function dossiers(
  $: EngineInterface,
  root: string,
  folder: string,
  pattern: RegExp,
  mains: Map<string, string>,
): Promise<ListItem[]> {
  const dirs = (await entries($, `${root}/${folder}`, 'dir')).filter(dir => pattern.test(dir.name))
  const ids = dirs.map(dir => dir.name).sort((a, b) => b.localeCompare(a)).slice(0, LIST_MAX + 1)
  const items: ListItem[] = []
  for (const id of ids) {
    const main = `${folder}/${id}/${mains.get(id) ?? `${id}.md`}`
    const hasMain = items.length < LIST_MAX && (await readText($, `${root}/${main}`, 1)) !== null
    const title = hasMain ? await workItemTitle($, root, id, main) : null
    items.push({ label: title ? `${id} ${title}` : id, path: hasMain ? main : `${folder}/${id}/` })
  }
  return items
}

/** Archivos de una carpeta, el más nuevo primero (los nombres empiezan con la fecha). */
async function files($: EngineInterface, root: string, folder: string): Promise<ListItem[]> {
  const names = (await entries($, `${root}/${folder}`, 'file')).map(file => file.name)
  return names
    .sort((a, b) => b.localeCompare(a))
    .slice(0, LIST_MAX + 1)
    .map(name => ({ label: name, path: `${folder}/${name}` }))
}

/** Íconos de .faro-band/ por nombre fijo; sin la carpeta, el logo de .claude/faro-logo.png. */
async function projectIcons($: EngineInterface, root: string): Promise<ProjectIcons> {
  const names = new Set((await entries($, `${root}/${ICONS_DIR}`, 'file')).map(file => file.name))
  if (names.size === 0) {
    const legacy = await png($, `${root}/${LEGACY_LOGO}`)
    return legacy !== null ? { logo: { svg: null, png: legacy } } : {}
  }
  const icons: ProjectIcons = {}
  for (const name of ICON_NAMES) {
    const svg = names.has(`${name}.svg`) ? await readText($, `${root}/${ICONS_DIR}/${name}.svg`, SVG_MAX) : null
    const image = names.has(`${name}.png`) ? await png($, `${root}/${ICONS_DIR}/${name}.png`) : null
    if (svg !== null || image !== null) icons[name] = { svg, png: image }
  }
  return icons
}

function stepOf(route: string | null): number | null {
  if (route === null) return null
  const index = STEPS.findIndex(step => step.routes.includes(route))
  return index === -1 ? null : index
}

/** Carpeta de configuración de Claude Code: CLAUDE_CONFIG_DIR, o la carpeta .claude del usuario.
 * Como os.homedir: en Windows el usuario está en USERPROFILE, en los demás sistemas en HOME. */
async function claudeConfigDir($: EngineInterface): Promise<string | null> {
  const custom = str(await $.env.get('CLAUDE_CONFIG_DIR'))
  if (custom !== null) return custom.replace(/[\\/]+$/, '')
  const isWindows = (str(await $.env.get('OS'))) === 'Windows_NT'
  const home = isWindows
    ? ((str(await $.env.get('USERPROFILE'))) ?? (str(await $.env.get('HOME'))))
    : ((str(await $.env.get('HOME'))) ?? (str(await $.env.get('USERPROFILE'))))
  return home === null ? null : `${home.replace(/[\\/]+$/, '')}/.claude`
}

/** Última parte de la ruta del proyecto; acepta barras normales e invertidas (Windows). */
function folderName(root: string): string {
  return root.split(/[\\/]/).filter(Boolean).pop() ?? root
}

async function load($: EngineInterface): Promise<FaroBand> {
  const root = await $.session.root()
  const configDir = await claudeConfigDir($)
  const folder = folderName(root)

  const projectSuite = await suiteVersion($, `${root}/.claude/skills/faro/SKILL.md`)
  const userSuite = configDir === null ? null : await suiteVersion($, `${configDir}/skills/faro/SKILL.md`)
  const version = projectSuite ?? userSuite
  const icons = await projectIcons($, root)

  const empty: FaroBand = {
    mood: 'niebla',
    suiteVersion: version,
    isProjectSuite: projectSuite !== null,
    hasWorkspace: false,
    projectName: folder,
    projectCode: null,
    projectState: null,
    icons,
    workItemId: null,
    workItemTitle: null,
    phase: null,
    step: null,
    waitingOn: null,
    lists: NO_LISTS,
  }

  const manifest = await readJson($, `${root}/context/faro-workspace.json`)
  if (manifest === null) return empty

  const stats = await readJson($, `${root}/context/stats.json`)
  const profile = (await readText($, `${root}/context/requirements/project-profile.md`)) ?? ''
  const workflow = await readJson($, `${root}/context/workflow.json`)
  const workItemDocs = await mainDocuments($, `${root}/context/requirements/requirements-catalog.md`)
  const functionalDocs = await mainDocuments($, `${root}/context/requirements/functional-documents-catalog.md`)
  const ref = pick(workflow, 'workItemRef')
  const id = str(pick(ref, 'id'))
  const path = str(pick(ref, 'path'))
  const waitingOn = label(pick(workflow, 'waitingOn'))
  const profileName = yamlValue(profile.match(/^---\n([\s\S]*?)\n---/)?.[1] ?? '', 'project', '')
  const isBug = id !== null && /^(BUG|INC)-/.test(id)

  let mood: Mood = 'libre'
  if (waitingOn !== null) mood = 'espera'
  else if (id !== null) mood = isBug ? 'bug' : 'rm'

  return {
    ...empty,
    mood,
    hasWorkspace: true,
    projectName: str(pick(pick(stats, 'project'), 'name')) ?? profileName ?? folder,
    projectCode: projectCode(profile),
    projectState: str(pick(stats, 'state')),
    workItemId: id,
    workItemTitle: id && path ? await workItemTitle($, root, id, `${path}/${workItemDocs.get(id) ?? `${id}.md`}`) : null,
    phase: str(pick(workflow, 'phase')),
    step: id !== null ? stepOf(str(pick(workflow, 'nextRoute'))) : null,
    waitingOn,
    lists: {
      workItems: await dossiers($, root, 'context/requirements/work-items', /^(RM|BUG|TEC|INC)-\d+$/, workItemDocs),
      df: await dossiers($, root, 'context/requirements/functional', /^DF-\d+$/, functionalDocs),
      entregables: await files($, root, 'context/entregables'),
      media: await files($, root, 'context/media'),
    },
  }
}

async function refresh($: EngineInterface): Promise<void> {
  const next = await load($)
  await update($, band, () => next)
  const saved = await savedLook($)
  await update($, look, () => saved)
}

/** Logo elegido; el pez si no se eligió ninguno o no se puede leer. */
async function savedLook($: EngineInterface): Promise<Look> {
  try {
    return (await $.store.get(LOOK_KEY)) === 'faro' ? 'faro' : 'pez'
  } catch {
    return 'pez'
  }
}

/** Cambia el logo en todos los proyectos; las otras sesiones lo toman al actualizarse. */
async function chooseLook($: EngineInterface, next: Look): Promise<void> {
  await update($, look, () => next)
  try {
    await $.store.set(LOOK_KEY, next)
  } catch {
    $.ui.toast('El logo cambió sólo en esta sesión: no se pudo guardar.')
  }
}

export const register: Register = on => {
  // Las variantes de la mascota, leídas una vez por sesión: PNG para la terminal,
  // SVG animado para las demás superficies.
  const mascot: Record<Look, Partial<Record<Mood | 'espera-off', string>>> = { pez: {}, faro: {} }
  const mascotSvg: Record<Look, Partial<Record<Mood, string>>> = { pez: {}, faro: {} }
  let isWaiting = false

  on('session.start', async ($, e, next) => {
    const result = await next(e)
    for (const set of LOOKS) {
      for (const name of ['rm', 'bug', 'espera', 'espera-off', 'libre', 'niebla'] as const) {
        const image = await png($, `${$.plugin.root}/assets/${set}-${name}.png`)
        if (image !== null) mascot[set][name] = image
      }
      for (const name of ['rm', 'bug', 'espera', 'libre', 'niebla'] as const) {
        const svg = await readText($, `${$.plugin.root}/assets/${set}-${name}.svg`, SVG_MAX)
        if (svg !== null) mascotSvg[set][name] = svg
      }
    }
    await refresh($)
    isWaiting = (await read($, band))?.mood === 'espera'
    // El farol titila sólo mientras FARO espera algo.
    $.clock.every(900, () => {
      if (isWaiting) void update($, blink, lit => !lit)
    })
    return result
  })

  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    await refresh($)
    isWaiting = (await read($, band))?.mood === 'espera'
    return result
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const data = await read($, band)
    if (e.props.hasSurvey || data === null || (await read($, isHidden))) {
      return next(e)
    }

    const elements = $.ui.resolve(e)
    const { Box, Button, Image, Text } = elements
    const Svg = 'Svg' in elements ? elements.Svg : null

    // El ícono propio del estado, o si no `logo`, reemplaza a la mascota. Un SVG va
    // donde la superficie lo dibuja; la terminal toma el PNG.
    const custom: Icon | undefined = data.icons[data.mood] ?? data.icons.logo
    const isCustom = custom !== undefined && ((Svg !== null && custom.svg !== null) || custom.png !== null)
    const activeLook = await read($, look)
    const faceKey = isCustom ? 'icono-proyecto' : activeLook
    const faceAlt = isCustom ? data.projectName : 'FARO'
    let faceSvg: string | null = null
    let face: string | null = null
    if (isCustom) {
      faceSvg = Svg !== null ? custom.svg : null
      face = faceSvg === null ? custom.png : null
    } else if (Svg !== null && mascotSvg[activeLook][data.mood] !== undefined) {
      faceSvg = mascotSvg[activeLook][data.mood] ?? null
    } else {
      const isOff = data.mood === 'espera' && (await read($, blink))
      face = mascot[activeLook][isOff ? 'espera-off' : data.mood] ?? null
    }
    const drawFace = (isNarrow: boolean) => {
      if (faceSvg !== null && Svg !== null) {
        const size = isNarrow ? 18 : 52
        return <Svg key={faceKey} source={faceSvg} alt={faceAlt} width={size} height={size} isInteractive />
      }
      if (face === null) return null
      return isNarrow ? (
        <Image key={faceKey} source={{ png: face }} columns={2} rows={1} alt={faceAlt} />
      ) : (
        <Image key={faceKey} source={{ png: face }} columns={6} rows={3} alt={faceAlt} />
      )
    }
    const color = MOOD_COLOR[data.mood]

    const version = data.suiteVersion
      ? `FARO ${data.suiteVersion}${data.isProjectSuite ? ' (del proyecto)' : ''}`
      : 'FARO sin instalar'
    const title = data.projectCode ? `${data.projectCode} · ${data.projectName}` : data.projectName

    let work: string
    if (!data.hasWorkspace) {
      work = 'sin workspace FARO en esta carpeta'
    } else if (data.workItemId) {
      work = [data.workItemId, data.workItemTitle].filter(Boolean).join(' ')
    } else {
      work = 'sin RM ni BUG en curso'
    }

    const state =
      data.projectState !== null ? (
        <Text color={STATE_COLOR[data.projectState] ?? 'gray'}>● {data.projectState}</Text>
      ) : null
    const waiting =
      data.waitingOn !== null ? (
        <Text color={MOOD_COLOR.espera} bold>
          ⏳ espera: {data.waitingOn}
        </Text>
      ) : null
    const waitingLine =
      data.waitingOn !== null ? (
        // Más chica y en ámbar apagado: informa, pero no compite con el RM o BUG.
        <Text color={WAITING_SOFT} size="footnote" weight="regular">
          ⏳ Esperando: {data.waitingOn}
        </Text>
      ) : null
    const buttons = [
      <Button key="refresh" label="Actualizar" onPress={() => refresh($)} />,
      <Button key="hide" label="Ocultar" onPress={() => update($, isHidden, () => true)} />,
    ]

    // Angosta: un renglón con la mascota chica.
    if (e.props.bodyColumns < WIDE_MIN_COLUMNS || e.props.maxRows < 3) {
      return (
        <Box flexDirection="row" gap={1}>
          {drawFace(true)}
          <Text bold>{title}</Text>
          <Text color={color}>{data.workItemId ?? work}</Text>
          {waiting}
          {buttons}
        </Box>
      )
    }

    // Con íconos propios del proyecto el botón no cambiaría nada: no se muestra.
    const otherLook: Look = activeLook === 'pez' ? 'faro' : 'pez'
    const lookButton = isCustom ? null : (
      <Button key="look" label={`Cambiar a ${otherLook}`} onPress={() => chooseLook($, otherLook)} />
    )

    const shown = await read($, openList)
    // Una sola fila de botones: las listas y después el logo, Actualizar y Ocultar.
    const actions = (
      <Box flexDirection="row" gap={1}>
        {data.hasWorkspace &&
          LISTS.map(list => (
            <Button
              key={`lista-${list.name}`}
              label={`${list.label} ${shown === list.name ? '▴' : '▾'}`}
              onPress={() => update($, openList, open => (open === list.name ? null : list.name))}
            />
          ))}
        {lookButton}
        {buttons}
      </Box>
    )

    let listBody = null
    if (data.hasWorkspace && shown !== null) {
      const items = data.lists[shown]
      const name = LISTS.find(list => list.name === shown)?.label ?? shown
      listBody = (
        <Box flexDirection="column">
          {items.length === 0 && <Text dimColor>sin {name.toLowerCase()} en este workspace</Text>}
          {items.slice(0, LIST_MAX).map(item => (
            <Button
              key={`item-${item.path}`}
              label={item.label}
              onPress={() => $.prompt.fill({ text: `Abrí @${item.path} en el panel`, mode: 'insert' })}
            />
          ))}
          {items.length > LIST_MAX && <Text dimColor>… y más en la carpeta</Text>}
        </Box>
      )
    }

    const current = data.step
    const track =
      current !== null ? (
        <Box flexDirection="row" gap={1}>
          {STEPS.map((step, index) => (
            <Text color={index < current ? 'green' : index === current ? color : 'gray'} bold={index === current}>
              {step.label} {index < current ? '●' : index === current ? '◉' : '○'}
            </Text>
          ))}
        </Box>
      ) : data.phase !== null ? (
        <Text dimColor>fase: {data.phase}</Text>
      ) : null

    // Jerarquía: lo que está abierto arriba y destacado; debajo lo que espera,
    // el recorrido y el proyecto en tono menor; al final, los botones.
    return (
      <Box flexDirection="row" gap={2}>
        {drawFace(false)}
        <Box flexDirection="column">
          <Text color={data.workItemId !== null ? color : undefined} bold={data.workItemId !== null} dimColor={data.workItemId === null}>
            {work}
          </Text>
          {waitingLine}
          {track}
          <Box flexDirection="row" gap={1}>
            <Text dimColor>{title}</Text>
            <Text dimColor>· {version}</Text>
            {state}
          </Box>
          {actions}
          {listBody}
        </Box>
      </Box>
    )
  })
}
