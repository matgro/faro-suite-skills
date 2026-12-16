# Barra FARO para Claude Code

`faro/claude-code/faro-band/` es un mod de Claude Code que muestra, encima del cuadro de mensaje, el estado FARO de la carpeta de la sesión. Es opcional, sólo aplica cuando el agente que ejecuta FARO es Claude Code y nunca es requisito del contrato de workspace: su ausencia no invalida nada ni hace fallar `--strict`.

## Qué muestra

| Dato | Fuente |
| --- | --- |
| Logo | `faro/claude-code/faro-band/assets/logo-ancho.png`, una tira 4:1 con el faro y su haz, cuando la barra tiene 100 columnas o más; si no, `assets/logo.png`, cuadrado |
| Código del proyecto | `project-profile.md`: `jira.project_key`, `plane.project_identifier` o `azure_devops.project`, según `work_tracking.provider` |
| Nombre del proyecto | `context/stats.json` → `project.name`; si falta, `project` del perfil; si falta, la carpeta |
| Versión de FARO | `version` del frontmatter de `faro/SKILL.md`: la copia del proyecto (`.claude/skills/faro/`) si existe, si no la del usuario |
| RM o BUG en curso | `context/workflow.json` → `workItemRef.id`, con el título del documento principal y `phase` |

Sin `workflow.json` o con `workItemRef: null`, la barra dice que no hay RM ni BUG en curso. Fuera de un workspace FARO lo dice y muestra sólo la versión.

La barra sólo lee. No escribe en el workspace, no consulta el gestor externo, no usa credenciales y no muestra estado, prioridad, asignación ni conteos: esos datos pertenecen al gestor configurado. Se actualiza al iniciar la sesión, al terminar cada turno y con su botón **Actualizar**; **Ocultar** la esconde hasta la próxima sesión.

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

- Sólo si el agente es Claude Code y `claude plugin list --json` responde. En otro agente no se menciona.
- Instalada significa una entrada con `id` `faro-band@faro` en esa lista. Si está instalada y `enabled` es `false`, informar que está desactivada; no activarla.
- Se ofrece con una pregunta cerrada y se instala sólo con un sí explícito en esa misma interacción. Ejecutar los dos comandos de arriba e informar su resultado. Un no se respeta: no volver a ofrecerla en la misma sesión.
- Si la versión instalada difiere de la de `faro/claude-code/faro-band/.claude-plugin/plugin.json`, informar la diferencia y ofrecer actualizar con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`, con la misma regla de autorización.
- Instalar o actualizar la barra cambia la configuración de Claude Code del usuario, no el workspace ni la suite.
