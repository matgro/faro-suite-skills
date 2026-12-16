export type FaroBand = {
  /** Versión del paquete FARO instalado; null si no se encontró. */
  suiteVersion: string | null
  /** true si la suite sale de .claude/skills del proyecto. */
  isProjectSuite: boolean
  /** true si la carpeta de la sesión tiene context/faro-workspace.json. */
  hasWorkspace: boolean
  /** Nombre del proyecto (stats.json o perfil); la carpeta si no hay. */
  projectName: string
  /** Prefijo o proyecto del gestor: Jira project_key, Plane project_identifier o Azure project. */
  projectCode: string | null
  /** RM o BUG (o TEC/INC) que apunta workflow.workItemRef; null si no hay uno en curso. */
  workItemId: string | null
  workItemTitle: string | null
  phase: string | null
}

declare module 'claude-code' {
  interface PluginState {
    'faro-band': { band: FaroBand | null; isHidden: boolean }
  }
}
