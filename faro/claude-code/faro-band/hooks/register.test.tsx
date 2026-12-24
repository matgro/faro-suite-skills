import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'

const ROOT = '/work/proyecto'
const SKILL = '/home/u/.claude/skills/faro/SKILL.md'

const PROFILE = `---
project: Proyecto Demo
profile_version: 2
work_tracking:
  mode: REQUIRED
  provider: JIRA
  jira:
    base_url: https://example.atlassian.net
    project_key: DEMO
  plane:
    project_identifier: null
---

# Perfil
`

function workflow(id: string | null, nextRoute: string | null, waitingOn: unknown = null): string {
  const ref = id === null ? null : { id, path: `context/requirements/work-items/${id}` }
  return JSON.stringify({ phase: 'desarrollo', workItemRef: ref, nextRoute, waitingOn })
}

const FILES: Record<string, string> = {
  [SKILL]: '---\nname: faro\nversion: 2.4.1\n---\n# FARO\n',
  [`${ROOT}/context/faro-workspace.json`]: '{"schemaVersion":2,"contractVersion":"2.0.0"}',
  [`${ROOT}/context/stats.json`]: '{"project":{"name":"Proyecto Demo"},"state":"available"}',
  [`${ROOT}/context/requirements/project-profile.md`]: PROFILE,
  [`${ROOT}/context/workflow.json`]: workflow('RM-0012', 'faro-req-desarrollo'),
  [`${ROOT}/context/requirements/work-items/RM-0012/RM-0012.md`]: '# RM-0012 — Exportar informe mensual\n',
  [`${ROOT}/context/requirements/work-items/BUG-0003/BUG-0003.md`]: '# BUG-0003 — Totales duplicados\n',
  [`${ROOT}/context/requirements/functional/DF-001/DF-001.md`]: '# DF-001 — Alta de clientes\n',
}

/** Carpetas del workspace para las listas, bajo la raíz dada. */
function dirsFor(root: string): Record<string, { name: string; kind: 'file' | 'dir' }[]> {
  return {
    [`${root}/context/requirements/work-items`]: [
      { name: 'RM-0012', kind: 'dir' },
      { name: 'BUG-0003', kind: 'dir' },
      { name: 'TEC-0004', kind: 'dir' },
      { name: 'README.md', kind: 'file' },
    ],
    [`${root}/context/requirements/functional`]: [{ name: 'DF-001', kind: 'dir' }],
    [`${root}/context/entregables`]: [
      { name: '2026-11-02_RM-0012_informe.pdf', kind: 'file' },
      { name: '2026-12-01_DF-001_alta-clientes.pdf', kind: 'file' },
      { name: 'versiones-anteriores', kind: 'dir' },
    ],
  }
}

/** Los mismos archivos bajo otra raíz (p. ej. una ruta de Windows). */
function movedTo(root: string, files: Record<string, string>): Record<string, string> {
  return Object.fromEntries(Object.entries(files).map(([path, text]) => [path.replace(ROOT, root), text]))
}

const PNG_1X1 =
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='

const BAND = { plugin: 'faro-band', component: 'AbovePrompt' } as const
const PROPS = {
  hasSurvey: false,
  isCollapsed: false,
  isWorking: false,
  maxRows: 10,
  bodyColumns: 120,
  scroll: { offset: 0, bodyRows: 10 },
  view: {},
}

type Extra = {
  /** Archivos de .faro-band/ por nombre; un .png se lee como imagen. */
  icons?: Record<string, string>
  /** Si existe .claude/faro-logo.png, la ubicación anterior del logo. */
  legacyLogo?: boolean
  /** Lo que el mod guardó en sesiones anteriores. */
  store?: Record<string, unknown>
  /** Raíz del proyecto; por defecto ROOT. */
  root?: string
  /** Variables de entorno visibles al mod; por defecto sólo HOME=/home/u. */
  env?: Record<string, string>
}

/** Fuera de Windows el motor toma `C:\\…` como relativa y le antepone la carpeta actual: se la quita. */
function asGiven(path: string): string {
  return path.replace(/^.*[\\/](?=[A-Z]:\\)/, '')
}

/** El motor de prueba: archivos del workspace, los del mod y los íconos propios. */
function engine(on: On, files: Record<string, string>, extra: Extra = {}) {
  const icons = extra.icons ?? {}
  const root = extra.root ?? ROOT
  const env = extra.env ?? { HOME: '/home/u' }
  const dirs = dirsFor(root)
  mock.store(on, extra.store ?? {})
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('session.root', () => ({ value: root }))
  on('env.get', (_, e) => ({ value: env[e.name] }))
  on('fs.list', (_, e) => {
    const path = asGiven(e.path ?? '')
    const iconDir = Object.keys(icons).map(name => ({ name, kind: 'file' as const }))
    const list = path === `${root}/.faro-band` && iconDir.length > 0 ? iconDir : dirs[path]
    if (list === undefined) throw Object.assign(new Error('ENOENT'), { code: 'ENOENT' })
    return { value: list.map(entry => ({ ...entry, size: 0, mtimeMs: 0, isLink: false })) }
  })
  on('fs.read', (_, e) => {
    const path = asGiven(e.path)
    if (/\/assets\/(pez|faro)-[a-z-]+\.png$/.test(path)) return { value: { base64: PNG_1X1 } }
    if (/\/assets\/pez-[a-z-]+\.svg$/.test(path)) return { value: '<svg>pez de FARO</svg>' }
    if (/\/assets\/faro-[a-z-]+\.svg$/.test(path)) return { value: '<svg>faro de FARO</svg>' }
    if (extra.legacyLogo && path === `${root}/.claude/faro-logo.png`) return { value: { base64: PNG_1X1 } }
    const icon = icons[path.replace(`${root}/.faro-band/`, '')]
    if (icon !== undefined) return { value: path.endsWith('.png') ? { base64: PNG_1X1 } : icon }
    const text = files[path]
    if (text === undefined) throw Object.assign(new Error('ENOENT'), { code: 'ENOENT' })
    return { value: text }
  })
}

type Ui = { find: (q: { type: 'Text'; text: RegExp }) => Promise<{ text: string } | undefined> }

/** El SVG que dibuja la barra (un Svg no conserva su key). */
async function svgSource(ui: { find: (q: { type: 'Svg' }) => Promise<{ props?: { source?: string } } | undefined> }) {
  return (await ui.find({ type: 'Svg' }))?.props?.source
}

async function text(ui: Ui, pattern: RegExp) {
  return (await ui.find({ type: 'Text', text: pattern }))?.text
}

test('con un RM muestra proyecto, estado, el RM y su recorrido', async ($, on) => {
  engine(on, FILES)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface, props: PROPS })
    expect(await text(ui, /DEMO/)).toBe('DEMO · Proyecto Demo')
    expect(await text(ui, /FARO/)).toBe('· FARO 2.4.1')
    expect(await text(ui, /available/)).toBe('● available')
    expect(await text(ui, /RM-0012/)).toBe('RM-0012 Exportar informe mensual')
    expect(await text(ui, /análisis/)).toBe('análisis ●')
    expect(await text(ui, /desarrollo/)).toBe('desarrollo ◉')
    expect(await text(ui, /^QA/)).toBe('QA ○')
    await ui.unmount()
  }
})

test('con un BUG muestra el BUG', async ($, on) => {
  engine(on, { ...FILES, [`${ROOT}/context/workflow.json`]: workflow('BUG-0003', 'faro-qa-ejecucion') })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /BUG-0003/)).toBe('BUG-0003 Totales duplicados')
  expect(await text(ui, /^QA/)).toBe('QA ◉')
  await ui.unmount()
})

test('si FARO espera algo lo resalta', async ($, on) => {
  const waiting = workflow('RM-0012', 'faro-req-desarrollo', { reason: 'autorización del plan' })
  engine(on, { ...FILES, [`${ROOT}/context/workflow.json`]: waiting })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /Esperando/)).toBe('⏳ Esperando: autorización del plan')
  await ui.unmount()
})

test('sin workflow dice que no hay RM ni BUG en curso', async ($, on) => {
  const files = { ...FILES }
  delete files[`${ROOT}/context/workflow.json`]
  engine(on, files)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /en curso/)).toBe('sin RM ni BUG en curso')
  expect(await text(ui, /análisis/)).toBeUndefined()
  await ui.unmount()
})

test('fuera de un workspace FARO lo dice', async ($, on) => {
  engine(on, { [SKILL]: FILES[SKILL]! })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /workspace/)).toBe('sin workspace FARO en esta carpeta')
  expect(await text(ui, /^proyecto$/)).toBe('proyecto')
  await ui.unmount()
})

test('en una barra angosta usa un solo renglón', async ($, on) => {
  engine(on, FILES)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: { ...PROPS, bodyColumns: 60 } })
  expect(await text(ui, /^RM-0012$/)).toBe('RM-0012')
  expect(await text(ui, /FARO/)).toBeUndefined()
  await ui.unmount()
})

test('en la app de escritorio la mascota es un SVG animado y en la terminal un PNG', async ($, on) => {
  engine(on, FILES)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const desktop = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await svgSource(desktop)).toBe('<svg>pez de FARO</svg>')
  expect(await desktop.find({ type: 'Image', key: 'pez' })).toBeUndefined()
  await desktop.unmount()

  // La terminal no dibuja SVG: ahí va el PNG.
  const terminal = await $.ui.mount({ ...BAND, surface: 'terminal', props: PROPS })
  expect(await svgSource(terminal)).toBeUndefined()
  await terminal.unmount()
})

test('un ícono de .faro-band/ para el estado reemplaza a la mascota y saca el selector', async ($, on) => {
  engine(on, FILES, { icons: { 'rm.svg': '<svg>rm propio</svg>' } })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const desktop = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await svgSource(desktop)).toBe('<svg>rm propio</svg>')
  expect(await desktop.find({ type: 'Button', key: 'look' })).toBeUndefined()
  await desktop.unmount()

  // La terminal no dibuja SVG: sin rm.png, vuelve al PNG de la mascota.
  const terminal = await $.ui.mount({ ...BAND, surface: 'terminal', props: PROPS })
  expect(await svgSource(terminal)).toBeUndefined()
  await terminal.unmount()
})

test('logo de .faro-band/ sirve para los estados sin ícono propio', async ($, on) => {
  const bug = workflow('BUG-0003', 'faro-qa-ejecucion')
  engine(on, { ...FILES, [`${ROOT}/context/workflow.json`]: bug }, { icons: { 'rm.svg': '<svg/>', 'logo.png': 'png' } })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await ui.find({ type: 'Image', key: 'icono-proyecto' })).toBeDefined()
  expect(await svgSource(ui)).toBeUndefined()
  await ui.unmount()
})

test('sin .faro-band/ toma el logo de .claude/faro-logo.png', async ($, on) => {
  engine(on, FILES, { legacyLogo: true })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await ui.find({ type: 'Image', key: 'icono-proyecto' })).toBeDefined()
  await ui.unmount()
})

test('con .faro-band/ se ignora .claude/faro-logo.png', async ($, on) => {
  const bug = workflow('BUG-0003', 'faro-qa-ejecucion')
  engine(on, { ...FILES, [`${ROOT}/context/workflow.json`]: bug }, { icons: { 'rm.svg': '<svg/>' }, legacyLogo: true })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await svgSource(ui)).toBe('<svg>pez de FARO</svg>')
  expect(await ui.find({ type: 'Image', key: 'icono-proyecto' })).toBeUndefined()
  await ui.unmount()
})

test('el botón cambia entre el pez y el faro', async ($, on) => {
  engine(on, FILES)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await svgSource(ui)).toBe('<svg>pez de FARO</svg>')
  await ui.press({ key: 'look' })
  expect(await svgSource(ui)).toBe('<svg>faro de FARO</svg>')
  // Actualizar relee lo guardado: si la elección no quedó, volvería el pez.
  await ui.press({ key: 'refresh' })
  expect(await svgSource(ui)).toBe('<svg>faro de FARO</svg>')
  await ui.press({ key: 'look' })
  expect(await svgSource(ui)).toBe('<svg>pez de FARO</svg>')
  await ui.unmount()
})

test('el logo elegido se recuerda en la sesión siguiente', async ($, on) => {
  engine(on, FILES, { store: { look: 'faro' } })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await svgSource(ui)).toBe('<svg>faro de FARO</svg>')
  await ui.unmount()
})

test('los botones despliegan las listas y un ítem pide abrirse en el panel', async ($, on) => {
  engine(on, FILES)
  const filled: string[] = []
  on('prompt.fill', (_, e) => {
    filled.push(e.text)
    return { isFilled: true, text: e.text, cursor: e.text.length }
  })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  await ui.press({ key: 'lista-workItems' })
  expect(await ui.find({ type: 'Button', key: 'item-context/requirements/work-items/RM-0012/RM-0012.md' })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'item-context/requirements/work-items/BUG-0003/BUG-0003.md' })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'item-context/requirements/work-items/TEC-0004/' })).toBeDefined()

  await ui.press({ key: 'lista-entregables' })
  expect(await ui.find({ type: 'Button', key: 'item-context/requirements/work-items/RM-0012/RM-0012.md' })).toBeUndefined()
  await ui.press({ key: 'item-context/entregables/2026-12-01_DF-001_alta-clientes.pdf' })
  expect(filled).toEqual(['Abrí @context/entregables/2026-12-01_DF-001_alta-clientes.pdf en el panel'])

  await ui.press({ key: 'lista-media' })
  expect(await text(ui, /sin media/)).toBe('sin media en este workspace')

  await ui.press({ key: 'lista-media' })
  expect(await text(ui, /sin media/)).toBeUndefined()
  await ui.unmount()
})

const WIN_ROOT = 'C:\\Proyectos\\demo-faro'
const WINDOWS = { OS: 'Windows_NT', USERPROFILE: 'C:\\Users\\u' }
const WIN_SKILL = 'C:\\Users\\u/.claude/skills/faro/SKILL.md'

test('en Windows lee la suite de USERPROFILE y el proyecto con barras invertidas', async ($, on) => {
  const files = { ...movedTo(WIN_ROOT, FILES), [WIN_SKILL]: FILES[SKILL]! }
  engine(on, files, { root: WIN_ROOT, env: WINDOWS })
  await $.session.start({ cwd: WIN_ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /FARO/)).toBe('· FARO 2.4.1')
  expect(await text(ui, /RM-0012/)).toBe('RM-0012 Exportar informe mensual')
  await ui.unmount()
})

test('en Windows sin stats.json ni nombre en el perfil, el nombre sale de la carpeta con barras invertidas', async ($, on) => {
  const files = movedTo(WIN_ROOT, FILES)
  delete files[`${WIN_ROOT}/context/stats.json`]
  files[`${WIN_ROOT}/context/requirements/project-profile.md`] = PROFILE.replace('project: Proyecto Demo\n', '')
  engine(on, files, { root: WIN_ROOT, env: WINDOWS })
  await $.session.start({ cwd: WIN_ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /demo-faro/)).toBe('DEMO · demo-faro')
  await ui.unmount()
})

test('CLAUDE_CONFIG_DIR manda en Windows, aunque USERPROFILE tenga otra suite', async ($, on) => {
  const custom = 'D:\\Config\\claude'
  const files = {
    ...movedTo(WIN_ROOT, FILES),
    [WIN_SKILL]: FILES[SKILL]!,
    [`${custom}/skills/faro/SKILL.md`]: '---\nname: faro\nversion: 2.5.0\n---\n# FARO\n',
  }
  engine(on, files, { root: WIN_ROOT, env: { ...WINDOWS, CLAUDE_CONFIG_DIR: custom } })
  await $.session.start({ cwd: WIN_ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /FARO/)).toBe('· FARO 2.5.0')
  await ui.unmount()
})

test('en Linux CLAUDE_CONFIG_DIR manda sobre HOME/.claude', async ($, on) => {
  const files = { ...FILES, '/opt/claude/skills/faro/SKILL.md': '---\nname: faro\nversion: 2.5.0\n---\n# FARO\n' }
  engine(on, files, { env: { HOME: '/home/u', CLAUDE_CONFIG_DIR: '/opt/claude' } })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /FARO/)).toBe('· FARO 2.5.0')
  await ui.unmount()
})

test('sin HOME ni USERPROFILE no busca la suite en una ruta inventada', async ($, on) => {
  const files = { ...FILES }
  delete files[SKILL]
  engine(on, files, { env: {} })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /FARO/)).toBe('· FARO sin instalar')
  await ui.unmount()
})

const CATALOG = `# Catálogo

## Reservas

| ID | Tipo | Fuente |
| --- | --- | --- |
| RM-0012 | RM | conversacion |

## Expedientes

| ID | Tipo | Ruta canónica | Documento principal | Proveedor |
| --- | --- | --- | --- | --- |
| RM-0012 | RM | context/requirements/work-items/RM-0012 | RM-0012-informe-mensual.md | JIRA |
`
const WORK_ITEM = `${ROOT}/context/requirements/work-items/RM-0012`

/** El workspace con el documento principal de RM-0012 en un nombre largo. */
function longNamed(catalog: string): Record<string, string> {
  const files: Record<string, string> = { ...FILES, [`${WORK_ITEM}/RM-0012-informe-mensual.md`]: FILES[`${WORK_ITEM}/RM-0012.md`]! }
  delete files[`${WORK_ITEM}/RM-0012.md`]
  return { ...files, [`${ROOT}/context/requirements/requirements-catalog.md`]: catalog }
}

test('toma el nombre del documento principal del catálogo', async ($, on) => {
  engine(on, longNamed(CATALOG))
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /RM-0012/)).toBe('RM-0012 Exportar informe mensual')
  await ui.unmount()
})

test('un nombre del catálogo con ruta se ignora', async ($, on) => {
  engine(on, longNamed(CATALOG.replace('RM-0012-informe-mensual.md', '../RM-0012/RM-0012-informe-mensual.md')))
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect(await text(ui, /RM-0012/)).toBe('RM-0012')
  await ui.unmount()
})
