import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { FaroBand } from '../types'

// Barra de FARO encima del prompt: logo, proyecto, código del gestor, versión
// de la suite y el RM/BUG en curso. Sólo lee archivos del workspace; no
// escribe nada ni consulta el gestor externo.

/** Columnas desde las que la barra usa la tira apaisada. */
const WIDE_MIN_COLUMNS = 100

const band = atom({ plugin: 'faro-band', key: 'band' } as const, null)
const isHidden = atom({ plugin: 'faro-band', key: 'isHidden' } as const, false)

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

function pick(obj: unknown, key: string): unknown {
  return obj !== null && typeof obj === 'object' ? (obj as Json)[key] : undefined
}

function str(value: unknown): string | null {
  return typeof value === 'string' && value.trim() !== '' ? value.trim() : null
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

/** Título del expediente: `title:` del front matter o el primer encabezado, sin el ID. */
async function workItemTitle($: EngineInterface, root: string, id: string, path: string): Promise<string | null> {
  const text = await readText($, `${root}/${path}/${id}.md`, 16384)
  if (text === null) return null
  const front = text.match(/^---\n([\s\S]*?)\n---/)?.[1]
  const title = (front && yamlValue(front, 'title', '')) ?? text.match(/^#\s+(.+)$/m)?.[1]?.trim() ?? null
  if (title === null) return null
  return title.replace(new RegExp(`^${id}\\s*[-—:·]?\\s*`), '').trim() || null
}

async function load($: EngineInterface): Promise<FaroBand> {
  const root = await $.session.root()
  const home = (await $.env.get('HOME')) ?? ''
  const configDir = (await $.env.get('CLAUDE_CONFIG_DIR')) ?? `${home}/.claude`
  const folder = root.split('/').filter(Boolean).pop() ?? root

  const projectSuite = await suiteVersion($, `${root}/.claude/skills/faro/SKILL.md`)
  const version = projectSuite ?? (await suiteVersion($, `${configDir}/skills/faro/SKILL.md`))

  const manifest = await readJson($, `${root}/context/faro-workspace.json`)
  if (manifest === null) {
    return {
      suiteVersion: version,
      isProjectSuite: projectSuite !== null,
      hasWorkspace: false,
      projectName: folder,
      projectCode: null,
      workItemId: null,
      workItemTitle: null,
      phase: null,
    }
  }

  const stats = await readJson($, `${root}/context/stats.json`)
  const profile = (await readText($, `${root}/context/requirements/project-profile.md`)) ?? ''
  const workflow = await readJson($, `${root}/context/workflow.json`)
  const ref = pick(workflow, 'workItemRef')
  const id = str(pick(ref, 'id'))
  const path = str(pick(ref, 'path'))
  const profileName = yamlValue(profile.match(/^---\n([\s\S]*?)\n---/)?.[1] ?? '', 'project', '')

  return {
    suiteVersion: version,
    isProjectSuite: projectSuite !== null,
    hasWorkspace: true,
    projectName: str(pick(pick(stats, 'project'), 'name')) ?? profileName ?? folder,
    projectCode: projectCode(profile),
    workItemId: id,
    workItemTitle: id && path ? await workItemTitle($, root, id, path) : null,
    phase: str(pick(workflow, 'phase')),
  }
}

/** Un PNG del mod, en base64; null si falta. */
async function png($: EngineInterface, name: string): Promise<string | null> {
  try {
    return (await $.fs.read(`${$.plugin.root}/assets/${name}`, { as: 'bytes' })).base64
  } catch {
    return null
  }
}

async function refresh($: EngineInterface): Promise<void> {
  const next = await load($)
  await update($, band, () => next)
}

export const register: Register = on => {
  // Logo cuadrado para barras angostas y tira apaisada (4:1) cuando hay ancho.
  let logo: string | null = null
  let wideLogo: string | null = null

  on('session.start', async ($, e, next) => {
    const result = await next(e)
    logo = await png($, 'logo.png')
    wideLogo = await png($, 'logo-ancho.png')
    await refresh($)
    return result
  })

  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    await refresh($)
    return result
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const data = await read($, band)
    if (e.props.hasSurvey || data === null || (await read($, isHidden))) {
      return next(e)
    }

    const { Box, Button, Image, Text } = $.ui.resolve(e)
    const version = data.suiteVersion
      ? `FARO ${data.suiteVersion}${data.isProjectSuite ? ' (del proyecto)' : ''}`
      : 'FARO sin instalar'

    const project = data.projectCode ? `${data.projectCode} · ${data.projectName}` : data.projectName
    let work: string
    if (!data.hasWorkspace) {
      work = 'sin workspace FARO en esta carpeta'
    } else if (data.workItemId) {
      const title = data.workItemTitle ? ` ${data.workItemTitle}` : ''
      const phase = data.phase ? ` (${data.phase})` : ''
      work = `trabajando en ${data.workItemId}${title}${phase}`
    } else {
      work = 'sin RM ni BUG en curso'
    }

    const buttons = [
      <Button key="refresh" label="Actualizar" onPress={() => refresh($)} />,
      <Button key="hide" label="Ocultar" onPress={() => update($, isHidden, () => true)} />,
    ]
    const workText = <Text color={data.workItemId ? undefined : 'gray'}>{work}</Text>

    // Con ancho de sobra: tira apaisada a la izquierda y dos renglones de datos.
    if (wideLogo !== null && e.props.bodyColumns >= WIDE_MIN_COLUMNS && e.props.maxRows >= 3) {
      return (
        <Box flexDirection="row" gap={2}>
          <Image key="logo-ancho" source={{ png: wideLogo }} columns={24} rows={3} alt="FARO" />
          <Box flexDirection="column" justifyContent="center">
            <Box flexDirection="row" gap={1}>
              <Text bold>{project}</Text>
              <Text dimColor>· {version}</Text>
            </Box>
            <Box flexDirection="row" gap={1}>
              {workText}
              {buttons}
            </Box>
          </Box>
        </Box>
      )
    }

    return (
      <Box flexDirection="row" gap={1}>
        {logo !== null && <Image key="logo" source={{ png: logo }} columns={2} rows={1} alt="FARO" />}
        <Text bold>{project}</Text>
        <Text dimColor>· {version} ·</Text>
        {workText}
        {buttons}
      </Box>
    )
  })
}
