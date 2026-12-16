/** Luz del faro mascota: RM, BUG, esperando algo, sin trabajo o sin FARO. */
export type Mood = 'rm' | 'bug' | 'espera' | 'libre' | 'niebla'

/** Un archivo o expediente de una lista; tocarlo lo cita en el prompt. */
export type ListItem = { label: string; path: string }

/** Listas que despliega la barra. */
export type ListName = 'workItems' | 'df' | 'entregables' | 'media'

export type FaroBand = {
  mood: Mood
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
  /** stats.json → state: new, initializing, available o disabled. */
  projectState: string | null
  /** .claude/faro-logo.png del proyecto, en base64; null si no tiene. */
  projectLogo: string | null
  /** RM, BUG, TEC o INC de workflow.workItemRef; null si no hay uno en curso. */
  workItemId: string | null
  workItemTitle: string | null
  phase: string | null
  /** Tramo del ciclo según workflow.nextRoute (0 ingeniería … 5 cierre). */
  step: number | null
  /** workflow.waitingOn resumido; null si FARO no espera nada. */
  waitingOn: string | null
  /** Expedientes y archivos del workspace, por lista. */
  lists: Record<ListName, ListItem[]>
}

declare module 'claude-code' {
  interface PluginState {
    'faro-band': { band: Shaped<FaroBand | null>; isHidden: boolean; blink: boolean; openList: ListName | null }
  }
}
