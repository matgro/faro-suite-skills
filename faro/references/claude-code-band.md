# Barra FARO para Claude Code

`faro/claude-code/faro-band/` es un mod de Claude Code que muestra, encima del cuadro de mensaje, el estado FARO de la carpeta de la sesión. Es opcional, sólo aplica cuando el agente que ejecuta FARO es Claude Code y nunca es requisito del contrato de workspace: su ausencia no invalida nada ni hace fallar `--strict`.

## Qué muestra

| Dato | Fuente |
| --- | --- |
| Faro mascota | `faro/claude-code/faro-band/assets/faro-<estado>.svg`, el faro de la suite animado según el estado (tabla siguiente), en la app de escritorio, VS Code y el celular; en la terminal, que no dibuja SVG, `faro-<estado>.png` |
| Íconos del proyecto | `.faro-band/` en la raíz del proyecto, con nombres fijos (sección siguiente); reemplazan al faro |
| Código del proyecto | `project-profile.md`: `jira.project_key`, `plane.project_identifier` o `azure_devops.project`, según `work_tracking.provider` |
| Nombre del proyecto | `context/stats.json` → `project.name`; si falta, `project` del perfil; si falta, la carpeta |
| Versión de FARO | `version` del frontmatter de `faro/SKILL.md`: la copia del proyecto (`.claude/skills/faro/`) si existe, si no la del usuario |
| Estado del proyecto | `context/stats.json` → `state`, con color: `available` verde, `new` e `initializing` ámbar, `disabled` gris |
| RM o BUG en curso | `context/workflow.json` → `workItemRef.id`, con el título del documento principal |
| Recorrido | `context/workflow.json` → `nextRoute`, ubicado en ingeniería, análisis, desarrollo, QA, validación y cierre; si la ruta no es de ese ciclo, se muestra `phase` |
| Espera | `context/workflow.json` → `waitingOn`, en ámbar apagado y letra más chica, para no competir con el título |

| Estado | Faro animado | Faro en la terminal |
| --- | --- | --- |
| RM o TEC en curso | El haz amarillo barre despacio | Haz amarillo |
| BUG o INC en curso | El haz rojo barre rápido y la lámpara late | Haz rojo |
| `waitingOn` con valor | La lámpara y el haz ámbar laten | Haz ámbar que titila |
| Workspace sin trabajo en curso | Apagado, con las olas en movimiento | Apagado |
| Carpeta sin workspace FARO | En gris, con la niebla pasando | Entre niebla, en gris |

### Íconos propios del proyecto

Un proyecto cambia el faro por sus propios íconos en una sola carpeta, `.faro-band/` en su raíz, con estos nombres fijos. Cada uno puede ser `.svg` o `.png`; si están los dos, el SVG se usa donde se dibuja y el PNG en la terminal.

| Archivo | Reemplaza |
| --- | --- |
| `logo.svg` o `logo.png` | El faro en todos los estados sin ícono propio |
| `rm`, `bug`, `espera`, `libre`, `niebla` | El faro de ese estado |

Para cada estado la barra usa el ícono del estado, si no `logo`, y si no el faro de FARO. Un SVG propio puede animarse; no puede usar scripts, y no debe pasar de 128 KB. Archivos con otros nombres se ignoran. Sin la carpeta, la barra toma el logo de `.claude/faro-logo.png`, la ubicación de la versión 2.4.1. La carpeta está fuera de `context/`: no forma parte del contrato ni la revisa el doctor.

En una ventana ancha la barra ordena por importancia, de arriba hacia abajo: el RM o BUG en curso destacado en su color, la espera de `waitingOn` en letra más chica y ámbar apagado, el recorrido, una línea tenue con proyecto, versión y estado, y una fila con todos los botones.

En esa fila, cuatro botones despliegan una lista por vez, seguidos de **Actualizar** y **Ocultar**:

| Botón | Lista |
| --- | --- |
| Work items | Carpetas `RM-`, `BUG-`, `TEC-` e `INC-` de `context/requirements/work-items/`, con el título del documento principal |
| DF | Carpetas `DF-` de `context/requirements/functional/`, con su título |
| Entregables | Archivos de `context/entregables/`, sin `versiones-anteriores/` |
| Media | Archivos de `context/media/` |

Cada lista va del más nuevo al más viejo y muestra hasta 30 ítems. Un work item o un DF apunta a su documento principal `<ID>.md`, o a su carpeta si no lo tiene. Tocar un ítem escribe en el cuadro de mensaje `Abrí @<ruta> en el panel`: al enviarlo, el agente abre ese archivo en el panel de archivos de la app de escritorio; se puede editar antes para pedir otra cosa sobre el archivo. La barra no abre archivos ni los modifica.

Con menos de 70 columnas la barra usa un solo renglón y sin listas: faro chico, nombre, RM o BUG y la espera si la hay. Fuera de un workspace FARO lo dice y muestra sólo la versión.

La barra sólo lee. No escribe en el workspace, no consulta el gestor externo, no usa credenciales y no muestra estado operativo, prioridad, asignación ni conteos: esos datos pertenecen al gestor configurado. Se actualiza al iniciar la sesión, al terminar cada turno y con su botón **Actualizar**; **Ocultar** la esconde hasta la próxima sesión.

## Instalación

Se instala desde la copia instalada de la suite, sin red, como marketplace local `faro`:

```bash
claude plugin marketplace add <skills-root>/faro/claude-code
```

```bash
claude plugin install faro-band@faro
```

El mod carga en la sesión siguiente. Para quitarlo: `claude plugin uninstall faro-band@faro`.

## Cuándo ofrecerla

- Sólo si el agente es Claude Code y `claude plugin list --json` responde. En otro agente no se menciona. `faro-doctor` lo comprueba solo y lo informa en la línea «Barra FARO (Claude Code)»; doctor e inicialización preguntan a partir de esa línea.
- Instalada significa una entrada con `id` `faro-band@faro` en esa lista. Si está instalada y `enabled` es `false`, informar que está desactivada; no activarla.
- Se ofrece con una pregunta cerrada y se instala sólo con un sí explícito en esa misma interacción. Ejecutar los dos comandos de arriba e informar su resultado. Un no se respeta: no volver a ofrecerla en la misma sesión.
- Si la versión instalada difiere de la de `faro/claude-code/faro-band/.claude-plugin/plugin.json`, informar la diferencia y ofrecer actualizar con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`, con la misma regla de autorización.
- Instalar o actualizar la barra cambia la configuración de Claude Code del usuario, no el workspace ni la suite.
