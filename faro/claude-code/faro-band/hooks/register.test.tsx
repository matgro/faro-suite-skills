import type { On } from 'claude-code'
import { expect, test } from 'claude-code/testing'

const ROOT = '/work/proyecto'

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

const FILES: Record<string, string> = {
  '/home/u/.claude/skills/faro/SKILL.md': '---\nname: faro\nversion: 2.4.0\n---\n# FARO\n',
  [`${ROOT}/context/faro-workspace.json`]: '{"schemaVersion":2,"contractVersion":"2.0.0"}',
  [`${ROOT}/context/stats.json`]: '{"project":{"name":"Proyecto Demo"}}',
  [`${ROOT}/context/requirements/project-profile.md`]: PROFILE,
  [`${ROOT}/context/workflow.json`]:
    '{"phase":"desarrollo","workItemRef":{"id":"RM-0012","path":"context/requirements/work-items/RM-0012"}}',
  [`${ROOT}/context/requirements/work-items/RM-0012/RM-0012.md`]: '# RM-0012 — Exportar informe mensual\n',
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

function engine(on: On, files: Record<string, string>) {
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('session.root', () => ({ value: ROOT }))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? '/home/u' : undefined }))
  on('fs.read', (_, e) => {
    if (e.path.endsWith('/assets/logo.png') || e.path.endsWith('/assets/logo-ancho.png')) {
      return { value: { base64: PNG_1X1 } }
    }
    const text = files[e.path]
    if (text === undefined) throw Object.assign(new Error('ENOENT'), { code: 'ENOENT' })
    return { value: text }
  })
}

test('muestra código, proyecto, versión y el RM en curso', async ($, on) => {
  engine(on, FILES)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface, props: PROPS })
    expect((await ui.find({ type: 'Text', text: /DEMO/ }))?.text).toBe('DEMO · Proyecto Demo')
    expect((await ui.find({ type: 'Text', text: /FARO/ }))?.text).toBe('· FARO 2.4.0')
    expect((await ui.find({ type: 'Text', text: /RM-0012/ }))?.text).toBe(
      'trabajando en RM-0012 Exportar informe mensual (desarrollo)',
    )
    await ui.unmount()
  }
})

test('sin workflow dice que no hay RM ni BUG en curso', async ($, on) => {
  const files = { ...FILES }
  delete files[`${ROOT}/context/workflow.json`]
  engine(on, files)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect((await ui.find({ type: 'Text', text: /en curso/ }))?.text).toBe('sin RM ni BUG en curso')
  await ui.unmount()
})

test('fuera de un workspace FARO lo dice', async ($, on) => {
  engine(on, { '/home/u/.claude/skills/faro/SKILL.md': FILES['/home/u/.claude/skills/faro/SKILL.md']! })
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: PROPS })
  expect((await ui.find({ type: 'Text', text: /workspace/ }))?.text).toBe('sin workspace FARO en esta carpeta')
  expect((await ui.find({ type: 'Text', text: /^proyecto$/ }))?.text).toBe('proyecto')
  await ui.unmount()
})

test('en una barra angosta usa un solo renglón', async ($, on) => {
  engine(on, FILES)
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: { ...PROPS, bodyColumns: 80 } })
  expect((await ui.find({ type: 'Text', text: /FARO/ }))?.text).toBe('· FARO 2.4.0 ·')
  expect((await ui.find({ type: 'Text', text: /RM-0012/ }))?.text).toBe(
    'trabajando en RM-0012 Exportar informe mensual (desarrollo)',
  )
  await ui.unmount()
})
