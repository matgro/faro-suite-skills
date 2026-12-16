/** Estado de la mascota: RM, BUG, esperando algo, sin trabajo o sin FARO. */
export type Mood = 'rm' | 'bug' | 'espera' | 'libre' | 'niebla'

/** Logo de FARO en la barra: el pez con farol o el faro. */
export type Look = 'pez' | 'faro'

/** Un ícono propio en SVG o PNG (base64); null el formato que falte. */
export type Icon = { svg: string | null; png: string | null }

/** Íconos de .faro-band/: `logo` para todos los estados o uno por estado. */
export type ProjectIcons = Partial<Record<'logo' | Mood, Icon>>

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
  /** Íconos propios del proyecto, de .faro-band/ (o .claude/faro-logo.png). */
  icons: ProjectIcons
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
    'faro-band': { band: Shaped<FaroBand | null>; isHidden: boolean; blink: boolean; openList: ListName | null; look: Look }
  }
}
