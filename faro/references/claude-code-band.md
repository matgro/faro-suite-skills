# Barra FARO para Claude Code

`faro/claude-code/faro-band/` es un mod de Claude Code que muestra, encima del cuadro de mensaje, el estado FARO de la carpeta de la sesión. Es opcional, sólo aplica cuando el agente que ejecuta FARO es Claude Code y nunca es requisito del contrato de workspace: su ausencia no invalida nada ni hace fallar `--strict`.

## Qué muestra

| Dato | Fuente |
| --- | --- |
| Mascota | `faro/claude-code/faro-band/assets/<logo>-<estado>.svg`, donde `<logo>` es `pez` o `faro`: un pez con farol dibujado sobre el isotipo de Mefiboset y animado según el estado (tabla siguiente), o el faro original, según el logo elegido; en la app de escritorio, VS Code y el celular; en la terminal, que no dibuja SVG, `<logo>-<estado>.png` |
| Íconos del proyecto | `.faro-band/` en la raíz del proyecto, con nombres fijos (sección siguiente); reemplazan a la mascota |
| Código del proyecto | `project-profile.md`: `jira.project_key`, `plane.project_identifier` o `azure_devops.project`, según `work_tracking.provider` |
| Nombre del proyecto | `context/stats.json` → `project.name`; si falta, `project` del perfil; si falta, la carpeta |
| Versión de FARO | `version` del frontmatter de `faro/SKILL.md`: la copia del proyecto (`.claude/skills/faro/`) si existe, si no la del usuario |
| Estado del proyecto | `context/stats.json` → `state`, con color: `available` verde, `new` e `initializing` ámbar, `disabled` gris |
| RM o BUG en curso | `context/workflow.json` → `workItemRef.id`, con el título del documento principal que indica `requirements-catalog.md` |
| Recorrido | `context/workflow.json` → `nextRoute`, ubicado en ingeniería, análisis, desarrollo, QA, validación y cierre; si la ruta no es de ese ciclo, se muestra `phase` |
| Espera | `context/workflow.json` → `waitingOn`, en ámbar apagado y letra más chica, para no competir con el título |

| Estado | Mascota animada | Mascota en la terminal |
| --- | --- | --- |
| RM o TEC en curso | Nada entre burbujas y el farol amarillo barre el camino | Farol amarillo encendido |
| BUG o INC en curso | Persigue con la mirada a un bicho rojo que le da vueltas; el farol rojo late rápido | Farol rojo y el bicho |
| `waitingOn` con valor | Mira hacia el texto, parpadea y saltan tres puntos ámbar; el farol late | Farol y puntos ámbar que titilan |
| Workspace sin trabajo en curso | Duerme con el farol apagado y suben las zetas | Dormido |
| Carpeta sin workspace FARO | En gris, mira a los costados mientras pasa la niebla | Entre niebla, en gris |

### Elegir entre el pez y el faro

La barra trae dos logos y empieza con el pez. El botón **Cambiar a faro** (o **Cambiar a pez**) pasa de uno a otro. La elección vale para todos los proyectos de ese usuario en esa computadora y se recuerda entre sesiones; otra sesión abierta la toma al terminar su próximo turno o con **Actualizar**. El faro usa los mismos estados: haz amarillo con un RM, rojo con un BUG, ámbar si FARO espera algo, apagado sin trabajo y entre niebla fuera de un workspace. El botón aparece en la barra ancha y no se muestra cuando el estado usa un ícono propio del proyecto.

### Íconos propios del proyecto

Un proyecto cambia la mascota por sus propios íconos en una sola carpeta, `.faro-band/` en su raíz, con estos nombres fijos. Cada uno puede ser `.svg` o `.png`; si están los dos, el SVG se usa donde se dibuja y el PNG en la terminal.

| Archivo | Reemplaza |
| --- | --- |
| `logo.svg` o `logo.png` | La mascota en todos los estados sin ícono propio |
| `rm`, `bug`, `espera`, `libre`, `niebla` | La mascota de ese estado |

Para cada estado la barra usa el ícono del estado, si no `logo`, y si no la mascota de FARO. Un SVG propio puede animarse; no puede usar scripts, y no debe pasar de 128 KB. Archivos con otros nombres se ignoran. Sin la carpeta, la barra toma el logo de `.claude/faro-logo.png`, la ubicación de la versión 2.4.1. La carpeta está fuera de `context/`: no forma parte del contrato ni la revisa el doctor.

En una ventana ancha la barra ordena por importancia, de arriba hacia abajo: el RM o BUG en curso destacado en su color, la espera de `waitingOn` en letra más chica y ámbar apagado, el recorrido, una línea tenue con proyecto, versión y estado, y una fila con todos los botones.

En esa fila, cuatro botones despliegan una lista por vez, seguidos del cambio de logo, **Actualizar** y **Ocultar**:

| Botón | Lista |
| --- | --- |
| Work items | Carpetas `RM-`, `BUG-`, `TEC-` e `INC-` de `context/requirements/work-items/`, con el título del documento principal |
| DF | Carpetas `DF-` de `context/requirements/functional/`, con su título |
| Entregables | Archivos de `context/entregables/`, sin `versiones-anteriores/` |
| Media | Archivos de `context/media/` |

Cada lista va del más nuevo al más viejo y muestra hasta 30 ítems. Un work item o un DF apunta al documento principal que indica su catálogo (`requirements-catalog.md` o `functional-documents-catalog.md`), a `<ID>.md` si no figura ahí, o a su carpeta si no existe ese archivo. Tocar un ítem escribe en el cuadro de mensaje `Abrí @<ruta> en el panel`: al enviarlo, el agente abre ese archivo en el panel de archivos de la app de escritorio; se puede editar antes para pedir otra cosa sobre el archivo. La barra no abre archivos ni los modifica.

Con menos de 70 columnas la barra usa un solo renglón y sin listas: mascota chica, nombre, RM o BUG y la espera si la hay. Fuera de un workspace FARO lo dice y muestra sólo la versión.

La barra sólo lee el workspace y no escribe en él. Lo único que guarda es el logo elegido, en el almacén propio del mod en Claude Code. Además, no consulta el gestor externo, no usa credenciales y no muestra estado operativo, prioridad, asignación ni conteos: esos datos pertenecen al gestor configurado. Se actualiza al iniciar la sesión, al terminar cada turno y con su botón **Actualizar**; **Ocultar** la esconde hasta la próxima sesión.

## Plataformas

La barra es la misma en macOS, Linux y Windows. Lee la carpeta de configuración así:

- `CLAUDE_CONFIG_DIR`, si está definida.
- Si no, la carpeta `.claude` del usuario: en Windows, dentro de `USERPROFILE`; en macOS y Linux, dentro de `HOME`. Es la misma regla que usa Claude Code.
- Si no hay ninguna de esas variables, no busca la suite del usuario y muestra «FARO sin instalar» cuando el proyecto tampoco la tiene.

Las rutas del proyecto se aceptan con barras normales o invertidas, y el nombre de la carpeta se toma de la última parte de cualquiera de las dos. Las pruebas cubren Windows y Linux en `hooks/register.test.tsx`.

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
