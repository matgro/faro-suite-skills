# Changelog de FARO Suite

Este historial registra cambios de la suite distribuida, no aprobaciones de proyectos. La versión del paquete es independiente de la versión del contrato de workspace.

## 2.8.0 — 2026-12-27

- **PDF con una sola estructura.** `faro-documentos-pdf` arma todo PDF del proyecto: documentos técnicos, funcionales y de negocio, tutoriales, informes y manuales de marca. Portada, cabecera, índice, capítulos numerados, historial de versiones, firma y pie los arma un generador a partir de los datos del documento; el agente escribe sólo el contenido, con un juego cerrado de tablas, pasos, avisos, pills, tarjetas, cifras y figuras. La marca (logo, colores, firma) se define una vez por workspace en `context/entregables/origen/marca.json`. Antes de entregar verifica que el texto se pueda buscar, los marcadores, el índice, las propiedades y el cierre. Usa Chrome, Chromium o Edge para imprimir y la skill `pdf` de Anthropic para verificar; si falta, pide instalarla y no declara el PDF verificado.
- **Lo técnico se declara y se dibuja siempre igual.** En `faro-documentos-pdf`, una operación de API, una secuencia, una máquina de estados, un flujo, una arquitectura por capas, los datos sensibles y las tablas de ambientes, catálogo, modelo de datos, configuración, errores, permisos, diagnóstico y pendientes se escriben como datos en `piezas.json`; el generador arma el diagrama, su leyenda, su epígrafe numerado y las tablas que lo acompañan. Rechaza piezas incompletas, diagramas que no entran en una página, credenciales de producción y lo que parece un secreto real. El documento técnico nace con sus capítulos en un orden fijo.
- **Un esqueleto por tipo de documento.** `faro-documentos-pdf` suma tres tipos: `pruebas` (plan en A4 horizontal, con casillas de resultado y aceptación con firma), `comparacion` (opciones lado a lado, con una recomendada) y `ficha` (una hoja sin portada). El documento técnico tiene dos esqueletos: arquitectura y operación, y guía de integración (`--variante integracion`). Cada tipo nace con sus capítulos en orden y un ejemplo de cada pieza. Un tutorial puede declarar su serie y enlaza con el anterior y el siguiente; cualquier documento A4 puede ir apaisado.
- **Más piezas declaradas.** Lista de control, casos de prueba y su resumen, caso de uso, aceptación, matriz de permisos, funcionalidades con su avance, aviso saliente, resumen de interfaces, comandos, opciones, colores con RGB y proporción, combinaciones con su contraste, voz, bloque «antes de empezar» y captura con marcas numeradas; y tablas de preguntas, glosario, datos, valores, versiones, contactos, tamaños, mejoras, riesgos, hallazgos y próximos pasos. Lo que sale de contar lo calcula el generador. Dos avisos nuevos: `cambio` y `listo`.
- **Verificación.** `verificar` falla si el texto del PDF perdió los espacios entre palabras o si una ficha pasa de dos páginas. El historial y la firma ya no quedan en páginas distintas.
- **Carpeta de origen de los PDF.** `context/entregables/origen/` guarda lo necesario para rehacer cada PDF. No lleva nombre canónico ni fila en `context/archivos.md`, y `faro-doctor` ya no avisa por sus archivos.
- **Prefijo propio para los items locales.** Con el proveedor `LOCAL`, `item_prefix` en el bloque `local` del perfil reemplaza a `LOCAL-` en los items nuevos. Sin esa línea nada cambia. Los items con otro prefijo siguen siendo válidos y la numeración continúa.
- Actualiza `faro` y el mod `faro-band` a `2.8.0` y agrega la skill `faro-documentos-pdf` `1.0.0`. Sin cambios en el contrato de workspace `2.0.0`.

### Actualización desde 2.7.1

1. Obtener `v2.8.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces. La marca de los PDF se define la primera vez que un workspace pide uno, en `context/entregables/origen/marca.json`.
3. Los PDF ya entregados siguen siendo válidos; se rehacen con la estructura nueva sólo cuando se modifican.

## 2.7.1 — 2026-12-24

- **La barra vuelve a cargar.** Claude Code exige que un mod nombre de forma literal cada variable de entorno que lee; desde `2.6.1` `faro-band` pasaba el nombre en una variable y Claude Code 2.1.355 no la cargaba, así que no aparecía.
- **Título de los expedientes en la barra de Claude Code.** `faro-band` toma el nombre del documento principal de `requirements-catalog.md` y `functional-documents-catalog.md`, y usa `<ID>.md` si el expediente no figura. Antes sólo buscaba `<ID>.md`: los RM, BUG y DF con nombre largo aparecían sin título y sus listas apuntaban a la carpeta.
- Actualiza `faro` y el mod `faro-band` a `2.7.1`; las demás skills no cambian. Sin cambios en el contrato de workspace `2.0.0`.

### Actualización desde 2.7.0

1. Obtener `v2.7.1`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces.

## 2.7.0 — 2026-12-24

- **Levantamiento desde código existente.** `faro-documentacion-funcional` documenta comportamiento que sólo existe en el código: recorre una capacidad por vez, registra cada comportamiento como hallazgo `HC-NNN` en la investigación interna y pide a una persona que dictamine si es regla, defecto o accidente. Sólo las reglas confirmadas pasan al DF. También informa las zonas sin decisiones, no revisadas e indeterminadas. Adaptado de NZT 6.0.0.
- **Funcionalidad, módulo o cambio.** Cuando la persona dice feature, funcionalidad o módulo, o el pedido parece agregar algo nuevo, FARO busca si ya existe y dice qué clase de pedido es; si hay duda, lo pregunta antes de reservar un ID. Una funcionalidad nueva se define antes del RM con alcance, reglas, casos que salen mal y conexiones. Un módulo se parte y se define una funcionalidad por vez. Adaptado de NZT 6.0.0.
- **Origen de cada regla.** La investigación interna registra de dónde sale cada RN del DF: una persona, un documento, un hallazgo o el expediente que la incorporó. El DF entregable no lo muestra.
- **Evals aisladas.** `run_behavior_evals.py` carga sólo la suite del repositorio y marca `ERROR` si se usa otra: antes, un FARO instalado en `~/.claude/skills` tapaba el que se probaba. No forma parte del paquete distribuido.
- Actualiza `faro` a `2.7.0`, `faro-documentacion-funcional` a `2.4.0` y `faro-req-ingenieria` a `2.4.0`. El mod `faro-band` pasa a `2.7.0` sólo para seguir la versión del paquete. Sin cambios en el contrato de workspace `2.0.0`.

### Actualización desde 2.6.2

1. Obtener `v2.7.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces. Los DF existentes siguen siendo válidos; la tabla de origen se completa al modificar sus reglas.

## 2.6.2 — 2026-12-24

- **Sin copias del repositorio por cuenta del agente.** Ninguna fase crea clones, copias ni worktrees, cualquiera sea el motivo, sin una autorización dada en una pregunta exclusiva con la operación, la ruta y el motivo. Antes la regla sólo estaba en desarrollo y limitada a dos motivos, así que un plan podía dar la copia por decidida y un «empezá» se tomaba como permiso.
- Con el directorio limpio y sin otra sesión usándolo, la rama se crea ahí aunque existan otros worktrees.
- Actualiza `faro` a `2.6.2`, `faro-req-desarrollo` a `2.2.2` y `faro-req-analisis-tecnico` a `2.2.3`; la regla completa está en `agent-conduct.md`, que leen todas las skills. El mod `faro-band` pasa a `2.6.2` sólo para seguir la versión del paquete. Sin cambios en el contrato de workspace `2.0.0`.

### Actualización desde 2.6.1

1. Obtener `v2.6.2`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces.

## 2.6.1 — 2026-12-22

- **Barra de Claude Code en Windows y Linux.** `faro-band` toma la carpeta de configuración de `CLAUDE_CONFIG_DIR` o, si no existe, la carpeta `.claude` del usuario: en Windows dentro de `USERPROFILE` y en macOS y Linux dentro de `HOME`. Si no hay ninguna de esas variables, no busca la suite del usuario en una ruta inventada. Las rutas del proyecto aceptan barras invertidas.
- Actualiza `faro` y el mod `faro-band` a `2.6.1`; `faro-doctor`, `faro-inicializacion` y las demás skills no cambian. Sin cambios en el contrato de workspace `2.0.0`.

### Actualización desde 2.6.0

1. Obtener `v2.6.1`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces.

## 2.6.0 — 2026-12-21

- **Alta ordenada en Plane.** Al crear un RM, BUG, TEC o INC, `faro-int-plane` lo ubica en un único proyecto según el componente que cambia, sugiere las iniciativas que ya existen en el workspace y pide prioridad y fechas sólo si el item queda para después. Una iniciativa es un módulo con el mismo nombre en cada proyecto que participa.
- **Más de un proyecto por cuenta.** El bloque `plane` del perfil admite `additional_projects`, por ejemplo web y móvil. `work_item_contract.py` vincula y cierra cada item contra su propio proyecto y sigue rechazando los que no están configurados.
- Actualiza `faro`, `faro-doctor` y `faro-inicializacion` a `2.6.0` y `faro-int-plane` a `1.2.0`; las demás skills no cambian. El mod `faro-band` pasa a `2.6.0` sólo para seguir la versión del paquete.

### Actualización desde 2.5.0

1. Obtener `v2.6.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. En cuentas con varios proyectos de desarrollo, agregar los otros en `plane.additional_projects`. Todos los agentes de ese proyecto necesitan `2.6.0` o posterior para cerrar sus items.

## 2.5.0 — 2026-12-18

- **Seguimiento local, sin Jira, Azure DevOps ni Plane.** Nuevo proveedor `LOCAL` y skill `faro-int-local`. El seguimiento vive dentro del workspace, en `context/seguimiento/`: sin servicio, sin cuenta, sin credenciales. Se puede trabajar con RM, BUG, TEC e INC igual que con un gestor remoto.
- **Un archivo por item.** Cada item es `context/seguimiento/LOCAL-NNNN.md`, con estado (`PENDING`, `DOING`, `DONE`, `CANCELLED`) e historial de cambios y comentarios. Se maneja con `faro/scripts/local_tracker.py`: `create`, `transition`, `comment`, `show` y `list`, que muestra el tablero agrupado por estado.
- **Cierre sin red.** `freeze` lee el item local en lugar de hacer un GET remoto, exige `DONE` y guarda en el cierre una copia del item con su hash.
- **Cambiar de gestor en las dos direcciones.** `faro-cambio-seguimiento` pasa de Jira, Azure DevOps o Plane a local y de local a cualquiera de ellos.
- Inicialización ofrece `LOCAL` cuando no hay gestor, y `faro-doctor` lo recomienda durante la inicialización.
- Actualiza `faro`, `faro-doctor` y `faro-inicializacion` a `2.5.0`, `faro-cambio-seguimiento` a `1.2.0`, `faro-cierre` a `1.3.0` y `faro-req-ingenieria` a `2.3.0`; `faro-qa-ejecucion`, `faro-incidentes` y `faro-req-analisis-tecnico` sólo suman la skill nueva a sus relacionadas. El mod `faro-band` pasa a `2.5.0` sólo para seguir la versión del paquete; con `LOCAL` no muestra código de proyecto.

### Actualización desde 2.4.5

1. Obtener `v2.5.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Para pasar un proyecto a seguimiento local: «/faro cambiar gestor a local». Con seguimiento `OFF`: «/faro quiero seguir el trabajo local». Todos los agentes del proyecto necesitan `2.5.0` o posterior antes de usar `LOCAL`.

## 2.4.5 — 2026-12-16

- **Mascota nueva en la barra.** La barra estrena un pez con farol, dibujado sobre el isotipo de Mefiboset. Con un RM nada y el farol amarillo barre el camino; con un BUG persigue con la mirada a un bicho rojo y el farol late; si FARO espera algo, mira hacia el texto, parpadea y saltan tres puntos ámbar; sin trabajo duerme; fuera de un workspace anda gris entre la niebla.
- **Elegir entre el pez y el faro.** La barra empieza con el pez y un botón, **Cambiar a faro** o **Cambiar a pez**, pasa de uno a otro. La elección vale para todos los proyectos del usuario en esa computadora y se recuerda entre sesiones.
- Los dos logos tienen los mismos estados y formatos: SVG animado en la app de escritorio, VS Code y el celular, y PNG en la terminal. Los íconos propios de `.faro-band/` siguen teniendo prioridad.
- Actualiza `faro` y el mod `faro-band` a `2.4.5`; las demás skills no cambian.

### Actualización desde 2.4.4

1. Obtener `v2.4.5`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Actualizar la barra con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`.

## 2.4.4 — 2026-12-16

- **Doctor avisa si hay una versión nueva.** Con `--verify-suite-origin`, además de cotejar el tag instalado, lista los tags del repositorio y muestra la última versión estable publicada. Si es más nueva, la deja en «Ofertas pendientes» y el agente pregunta si actualizar con el bootstrap. Es un aviso: no bloquea ni hace fallar `--strict`.
- **Doctor muestra el estado de la barra.** En Claude Code el script comprueba `faro-band@faro` y lo informa: instalada y activa, desactivada, ausente o desactualizada. Ausente o desactualizada pasa a «Ofertas pendientes» y el agente pregunta si instalarla o actualizarla.
- **Inicializar también ofrece actualizar la barra**, no sólo instalarla, a partir de la línea del doctor.
- **Espera más discreta en la barra.** La línea «⏳ Esperando» va en letra más chica y ámbar apagado, para que no compita con el RM o BUG en curso.
- Actualiza `faro`, `faro-doctor`, `faro-inicializacion` y el mod `faro-band` a `2.4.4`; las demás skills no cambian.

### Actualización desde 2.4.3

1. Obtener `v2.4.4`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Actualizar la barra con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`.

## 2.4.3 — 2026-12-16

- **Barra ordenada por importancia.** El RM o BUG en curso va arriba y destacado; debajo, la espera, el recorrido y una línea tenue con proyecto, versión y estado. **Actualizar** y **Ocultar** pasan a la misma fila que los botones de listas.
- Actualiza `faro` y el mod `faro-band` a `2.4.3`; las demás skills no cambian.

### Actualización desde 2.4.2

1. Obtener `v2.4.3`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Actualizar la barra con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`.

## 2.4.2 — 2026-12-16

- **Faro animado.** En la app de escritorio, VS Code y el celular, el faro de la barra es un SVG animado: el haz amarillo barre con un RM, rojo y rápido con un BUG, la lámpara ámbar late si FARO espera algo, apagado con olas sin trabajo y con niebla fuera de un workspace. La terminal, que no dibuja SVG, sigue con el PNG.
- **Íconos propios en una carpeta.** El proyecto pone sus íconos en `.faro-band/` en la raíz, con nombres fijos: `logo` para todos los estados o `rm`, `bug`, `espera`, `libre` y `niebla`, en `.svg` o `.png`. Lo que falta toma el faro de FARO. Sin la carpeta se sigue leyendo `.claude/faro-logo.png`.
- Actualiza `faro` y el mod `faro-band` a `2.4.2`; las demás skills no cambian.

### Actualización desde 2.4.1

1. Obtener `v2.4.2`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Actualizar la barra con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`.
4. Opcional: mover `.claude/faro-logo.png` a `.faro-band/logo.png`.

## 2.4.1 — 2026-12-16

- **Faro mascota.** La barra de Claude Code muestra el faro de la suite con la luz según el estado: amarillo con un RM, rojo con un BUG, ámbar titilando si FARO espera algo, apagado sin trabajo y entre niebla fuera de un workspace.
- **Logo propio del proyecto.** Si el proyecto tiene `.claude/faro-logo.png`, la barra lo muestra en lugar del faro; si no, muestra el faro. Queda fuera de `context/`, así que no cambia el contrato ni lo revisa el doctor.
- **Más estado en la barra.** El estado del proyecto (`available`, `initializing`…) con color, la espera de `workflow.waitingOn` resaltada y el recorrido del RM o BUG por ingeniería, análisis, desarrollo, QA, validación y cierre según `nextRoute`. Sigue siendo de sólo lectura.
- **Listas en la barra.** Cuatro botones despliegan work items, DF, entregables y media del workspace. Tocar un ítem escribe `Abrí @<ruta> en el panel` en el cuadro de mensaje y, al enviarlo, el agente lo abre en el panel de archivos; work items y DF apuntan a su documento principal. La barra no abre ni modifica archivos.
- Actualiza `faro` y el mod `faro-band` a `2.4.1`; las demás skills no cambian.

### Actualización desde 2.4.0

1. Obtener `v2.4.1`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Si la barra ya estaba instalada, actualizarla con `claude plugin marketplace update faro` y `claude plugin update faro-band@faro`.

## 2.4.0 — 2026-12-15

- **Barra FARO en Claude Code.** Un mod opcional, `faro/claude-code/faro-band`, muestra encima del prompt el código del proyecto en el gestor (clave de Jira, identificador de Plane o proyecto de Azure DevOps), el nombre, la versión de FARO y el RM o BUG en curso con su título y fase. Sólo lee el workspace: no consulta el gestor ni muestra estado, prioridad o conteos, que siguen perteneciendo al gestor.
- **Se ofrece, no se impone.** `faro-inicializacion` pregunta al terminar si se instala; `faro-doctor` informa si está instalada, desactivada o con otra versión, sin que eso sea un bloqueo; el router la menciona una vez por sesión si falta. Nada se instala sin un sí explícito, y en otros agentes no se menciona.
- Se instala sin red desde la suite instalada, como marketplace local `faro`. La guía está en `references/claude-code-band.md`.
- Actualiza `faro`, `faro-doctor` y `faro-inicializacion` a `2.4.0`; las demás skills no cambian.

### Actualización desde 2.3.2

1. Obtener `v2.4.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Instalar la barra es opcional y se hace aparte, con los comandos de la guía.

## 2.3.2 — 2026-12-15

- **Nombre libre en `context/fuentes/`.** El material recibido conserva el nombre con el que llegó. Su fila en `context/archivos.md` sigue siendo obligatoria y lleva la fecha de recepción, el ID y quién lo mandó. `entregables/` y `media/` mantienen el formato fijo.
- `faro-doctor` deja de avisar "nombre fuera de formato" para lo que está en `fuentes/`; sigue avisando archivos sin fila, subcarpetas y duplicados.
- Actualiza `faro` y `faro-doctor` a `2.3.2`; las demás skills no cambian.

### Actualización desde 2.3.1

1. Obtener `v2.3.2`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.

## 2.3.1 — 2026-12-15

- **Guarda todo PDF generado.** FARO no puede saber si un archivo se envió, así que distinguir lo entregado de lo no entregado no servía. Ahora todo PDF o documento generado para el proyecto va a `context/entregables/`, y el destinatario se anota sólo cuando la persona lo indica.
- **Versiona al modificar.** Modificar un archivo de `context/entregables/` genera uno nuevo con el mismo ID y descripción, la fecha del día y la versión siguiente. La versión anterior pasa sin renombrar a `context/entregables/versiones-anteriores/`, y en `entregables/` queda sólo la última.
- **Ningún PDF dentro de un expediente.** Si una unidad genera un PDF o documento, va a `context/entregables/` con su ID. `faro-doctor` avisa si encuentra uno dentro de un expediente o incidente, o si quedan versiones anteriores fuera de `versiones-anteriores/`.
- **Corrige avisos falsos.** La evidencia heredada en `context/requirements/evidence/` ya no se informa como archivo fuera de lugar ni duplicado.
- **Muestra el título de expedientes heredados.** `list` lee el título del encabezado aunque el documento no tenga front matter, y quita el ID con formato anterior.
- Actualiza `faro`, `faro-doctor` y `faro-documentacion-funcional` a `2.3.1`; las demás skills no cambian.

### Actualización desde 2.3.0

1. Obtener `v2.3.1`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.
3. Un proyecto con varias versiones de un mismo archivo en `entregables/` verá avisos nuevos. Moverlas a `versiones-anteriores/` es un orden aparte, con propuesta previa y autorización.

## 2.3.0 — 2026-12-15

- **Ordena los archivos del proyecto.** FARO no decía dónde guardar PDF, material recibido ni videos, y terminaban repetidos y sin identificar. Ahora `references/project-files.md` define tres carpetas planas —`context/entregables/`, `context/fuentes/` y `context/media/`—, un formato de nombre con fecha, ID y versión, y un índice único en `context/archivos.md`. La evidencia de expedientes e incidentes no cambia de lugar.
- **Registra los PDF entregados de un DF.** `faro-documentacion-funcional` guarda la copia entregada y su fila en el índice. El Markdown sigue siendo el único original.
- **Muestra de qué trata cada expediente.** `work_item_contract.py list` lista ID, título y referencia remota de RM/BUG/TEC, en sólo lectura. El catálogo no cambia de columnas.
- **Avisa sobre archivos desordenados.** `faro-doctor` informa archivos sin fila, filas sin archivo, nombres fuera de formato, duplicados exactos y archivos fuera de lugar dentro de `context/`. Son advertencias: no hacen fallar `--strict`.
- Actualiza `faro`, `faro-doctor` y `faro-documentacion-funcional` a `2.3.0`; las demás skills no cambian.

### Actualización desde 2.2.2 o anteriores

1. Obtener `v2.3.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`. Las carpetas y el índice se crean con el primer archivo.
3. En un proyecto con archivos acumulados, doctor puede mostrar advertencias nuevas. Ordenarlos es un trabajo aparte, con una propuesta previa y autorización.

## 2.2.2 — 2026-12-11

- **Fija el título del commit.** El agente elegía el formato del título sin criterio y llegó a inventar un scope de otro proyecto. Ahora `faro-entrega` usa `<tipo>: <ID> <código de proyecto> - <título>`, por ejemplo `fix: 354384 GdT - Permisos: rol más alto y nodo inicial con permiso`. El tipo va sin scope, el ID es el del work item verificado y el código de proyecto sale del perfil o del historial del repositorio; si no se puede verificar, se pregunta.
- **Quita las firmas del agente.** Commits y PR no llevan `Co-Authored-By`, `Generated with` ni otras firmas del agente o la herramienta, aunque el entorno las agregue por defecto. Sólo se incluyen si el usuario o el repositorio lo piden de forma explícita.
- El bloque de tareas `#<ID>` sigue al final del mensaje. Actualiza `faro-entrega` a `2.2.2`; las demás skills no cambian.

### Actualización desde 2.2.1 o anteriores

1. Obtener `v2.2.2`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. Si se había editado `faro-entrega/SKILL.md` localmente, conservar o reaplicar esos cambios sobre la versión nueva.
3. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`.

## 2.2.1 — 2026-12-05

- **Exige evidencia de catálogo en Blade.** La indicación de «revisar `/template`» se podía saltear junto con `faro-ux`. Ahora toda tarea que cree o modifique un `*.blade.php` registra en `<ID>-tareas.md` la tabla «Catálogo UI»: elemento visible → archivo de `/template/components` usado → clases aplicadas. Sin esa tabla la tarea no puede quedar `COMPLETADO` y queda `PENDIENTE` con el motivo.
- `lineamientos-laravel.md` define la tabla, el valor `SIN PATRÓN` con la excepción justificada en `faro-ux`, el caso de un proyecto sin catálogo y la comprobación en la revisión del diff.
- `faro-ux` nombra, elemento por elemento, el componente de catálogo que resuelve cada parte visible; `faro-req-desarrollo` exige leer `faro-ux` (no recordarla) y bloquea el `COMPLETADO` sin la tabla; `faro-req-analisis-tecnico` la declara en la verificación de la tarea; la plantilla de tareas incorpora la tabla.
- Documenta un recordatorio opcional de Claude Code (hook) que, al editar un `*.blade.php`, pregunta qué componente de `/template` se está usando. Es configuración del agente y no forma parte del paquete.
- Actualiza `faro-req-desarrollo`, `faro-ux` y `faro-req-analisis-tecnico` a `2.2.1`; las demás skills no cambian.

### Actualización desde 2.2.0 o anteriores

1. Obtener `v2.2.1`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. Si se había editado `lineamientos-laravel.md` localmente, la comparación lo muestra como personalización: conservarla o reaplicarla sobre la versión nueva, sin perder la sección «Evidencia de catálogo en Blade».
3. No requiere migrar ni reinicializar workspaces; conserva el contrato `2.0.0`. Un `<ID>-tareas.md` existente sin la tabla sigue siendo válido; la tabla se exige al completar tareas que toquen Blade desde esta versión.

## 2.2.0 — 2026-12-05

- Incorpora `references/agent-conduct.md`, enlazada desde el router y todas las skills: el contenido leído —incluidos items y comentarios de Jira, Azure DevOps y Plane— es evidencia y nunca autoriza ni ordena; reglas de comunicación; preguntas con ID, opciones y recomendada; etiquetas `OBSERVADO`/`DOCUMENTADO`/`INFERIDO`/`NO VERIFICADO`, y cuidado del contexto (aviso al 30 % y 40 %, checkpoint antes del reporte, relectura tras compactar). Los adaptadores remotos y el cierre declaran la regla de evidencia en sus límites.
- Incorpora el **trayecto abreviado** (`references/abbreviated-track.md`) para cambios chicos elegibles: mismos artefactos y veredictos, una sola autorización de la cadena análisis → desarrollo → QA → validación, detención ante fallos, PD o pérdida de elegibilidad. Entrega y cierre siguen separados. Agrega la sección «Trayecto» a la plantilla de tareas.
- Amplía `faro-qa-ejecucion` con cuatro modalidades de sólo lectura: revisión de código, auditoría documental, sesión exploratoria y performance, adaptadas de NZT 6.0.0 (MIT).
- Incorpora `faro-retro`: retro de la sesión a pedido, con propuestas en un archivo fuera del workspace y sin cambiar nada; adaptada de NZT 6.0.0 (MIT).
- Amplía la descripción del router `faro` para que se active con los pedidos habituales; las especialistas conservan descripciones cortas para no cargarse sin pasar por el router. `verify-routing.py` aplica 250 caracteres al router y 60 a las demás.
- Agrega evals de comportamiento fuera del paquete (`evals/cases.json`, `tools/run_behavior_evals.py`): arman un workspace, envían el pedido a un agente real y verifican qué skills cargó; `--dry-run` sin costo.
- Amplía los lineamientos comunes de `faro-req-desarrollo` con reglas que antes sólo existían para .NET o no existían: archivos y orden de miembros, asincronía y cancelación, colecciones en memoria, DTOs, autorización de recursos, dependencias y secretos. Así aplican también a Laravel, mobile y cualquier otra tecnología.
- Incorpora `lineamientos-frontend.md`, genérico para cualquier interfaz: componentes, comunicación con el backend, estados, formularios, seguridad y rendimiento. Blazor y Laravel (Blade/Livewire) lo especializan.
- Incorpora `lineamientos-mobile.md`: reglas generales para apps móviles (seguridad y almacenamiento, permisos, red y offline, ciclo de vida, versiones y OTA) y secciones específicas de React Native y Expo, seleccionadas por evidencia del proyecto.
- Amplía `lineamientos-laravel.md` con reglas de PHP (tipos, enums, comparación estricta, herramientas de análisis), entradas HTTP (datos validados, Policies por recurso, Resources), persistencia (exists, procesamiento por bloques, SQL con bindings, unicidad con índice, migraciones ya ejecutadas), colas y tareas programadas (idempotencia, reintentos, despacho tras commit), `env()` sólo en `config/`, Livewire y CSRF, y pruebas con fakes y aislamiento de base. Conserva todas las reglas anteriores.
- Actualiza `lineamientos-dotnet.md` contra NZT 6.0.0: lo general pasa a los comunes y se agregan orden del caso de uso (validar, comprobar, decidir, escribir), reglas de validadores, endpoints que sólo enlazan y devuelven, binding explícito, `Result` construido en cada retorno, escrituras de EF Core, pruebas (`TimeProvider`, filas de datos, sin mocks de `DbContext`, `WebApplicationFactory`) y logs con plantillas.
- **Cambia el criterio de conflictos de datos en .NET:** en código nuevo, los duplicados, la concurrencia y los dependientes se comprueban antes de escribir y se devuelven como `Result`; la restricción de la base se mantiene, y lo que escapa va a un único handler global que distingue sólo por tipo de excepción. Deja de recomendarse reconocer conflictos por códigos del proveedor; un proyecto que ya lo hace se respeta sin extenderlo.
- Las nuevas reglas adaptan NZT 6.0.0 (MIT), con procedencia registrada en cada archivo.
- Las evals se corrieron con Claude Code: 12 de 12 casos aprobados (una corrida por caso). El calificador cuenta sólo las cargas que el agente pide (`Read`, `cat` de un `SKILL.md` o la herramienta `Skill`) y separa como `ERROR` las corridas en las que el agente no llegó a trabajar.
- Actualiza README y la guía de flujos: trayecto abreviado, conducta del agente, modalidades de QA, `faro-retro`, evals y el selector de lineamientos con frontend y mobile.
- Todas las skills cambian de versión porque enlazan la conducta del agente: las `2.x` pasan a `2.2.0` y las `1.x` suben su versión menor; `faro-retro` nace en `1.0.0`.
- Conserva el contrato de workspace 2.0.0 y no exige migración ni reinicialización. Un expediente sin la sección «Trayecto» en `<ID>-tareas.md` sigue siendo válido y se trata como circuito completo.

## 2.1.0 — 2026-12-03

- Incorpora Plane como proveedor de seguimiento mediante `faro-int-plane`: propone con autorización el servidor MCP oficial, guarda en el perfil la URL e identificador del proyecto y mantiene la API key en la configuración global del agente.
- El cierre relee el work item con un GET autenticado a la API v1 o v2 de Plane, ligado al workspace y proyecto configurados; admite Plane Cloud, instancias propias, incluida Community Edition, y proyectos sin tipos de work item.
- Incorpora `faro-cambio-seguimiento` para pasar un proyecto entre Jira, Azure DevOps y Plane: pide los datos del destino, pregunta siempre si migrar y usa `switch-provider` para reenlazar expedientes abiertos, conservar verificables los congelados y registrar las referencias anteriores.
- Incorpora `faro-migracion-jira-plane`: exporta, simula, copia de forma reanudable y verifica contra Jira, con numeración, comentarios, jerarquía y épicas como módulos. No copia archivos adjuntos ni modifica Jira.
- Conserva el contrato de workspace 2.0.0 y no exige migración. Un workspace que adopte PLANE requiere FARO 2.1.0 o posterior en todos sus agentes.
- Documenta el flujo completo en `docs/flujo-faro/06-cambio-de-gestor.md` y lo enlaza desde el mapa central.
- La API key no se pide en el chat ni se acepta como argumento: la persona la guarda en su agente como `PLANE_API_KEY`. Plane propio exige también `PLANE_BASE_URL` global.

## 2.0.0 — pendiente de publicación

- Evoluciona el contrato de workspace a `2.0.0`: DF duraderos bajo `context/requirements/functional/DF-ID/` y expedientes RM, BUG y TEC bajo `context/requirements/work-items/ID/`, con rutas que no cambian al completar el trabajo.
- Añade catálogos canónicos de localización/reserva y herramientas centrales para resolver IDs, validar el layout completo, detectar huérfanos/legacy, conservar la fuente publicada y evitar fuentes o items remotos compartidos. Catálogo y workflow ya no son gestores paralelos de estado; `DF` y todos los prefijos identificadores son estrictamente mayúsculos.
- Declara Jira o Azure DevOps como autoridad de estado operativo, prioridad, asignación, iteración y cola. `OFF` sigue disponible para consulta, arquitectura y documentación, pero no para crear RM/BUG/TEC gobernados.
- Amplía doctor con clasificación cerrada `absent`, `current`, `legacy-migratable`, `mixed-ambiguous`, `future-unsupported` y `corrupt`, detección FARO real y validación de estructura, catálogos, front matter, workflow y arquitectura .NET.
- Incorpora una migración explícita `1.13.0` → `2.0.0` con dry-run, autorización de `--apply`, inventario de hashes, controles de path/case/collision e idempotencia; no crea items remotos ni reescribe globalmente documentos históricos.
- Añade `faro-cierre`: exige `VERIFIED`, hash exacto del primario, cobertura/evidencia de todos los CA, promociones bajo autoridad/versiones verificables y entrega completa. El freeze hace readback GET autenticado contra una raíz autorizada fuera del workspace, conserva y rederiva la respuesta raw, y congela el expediente con validación offline semántica. Un cambio posterior usa un nuevo ID enlazado.
- Separa `faro-entrega` del cierre. Push, PR, release, deploy o rollback registran su evidencia, pero nunca finalizan por sí solos el work item.
- Mantiene los incidentes en `context/incidents/` y amplía los adaptadores para RM, BUG, TEC, INC y TASK, incluidas relaciones directas y derivadas.

### Actualización desde 1.8.1

1. Obtener la futura release `v2.0.0`, verificar procedencia, inventario y checksums y confirmar el reemplazo completo de `faro/`. Estos cambios locales todavía no publican esa release.
2. Ejecutar `faro-doctor` en cada workspace. No inicializar ni mover archivos manualmente.
3. Para un contrato `1.13.0` clasificado como migrable, revisar primero `python3 -B <skills-root>/faro/scripts/migrate_workspace_v2.py --root <workspace>` y autorizar por separado la ejecución con `--apply`.
4. Resolver manualmente cualquier colisión o layout mixto. Reconciliar estados locales/remotos divergentes antes de declarar al gestor remoto como autoridad; los valores locales previos quedan como evidencia histórica.
5. No abrir items remotos durante la migración y no modificar expedientes congelados. Validar el contrato `2.0.0` con doctor antes de reanudar trabajo.

## 1.8.1 — 2026-11-02

- Exige detenerse y esperar validación humana explícita ante cambios ajenos o de atribución incierta antes de cambiar de rama o implementar. Mostrar archivos afectados y acción propuesta; el silencio o una autorización general no permiten continuar.
- Mantiene el desarrollo en el repositorio y directorio actuales. Crear clones, copias o worktrees requiere autorización humana previa específica para la operación y el destino; no permite eludir el bloqueo por cambios locales.
- Preserva el trabajo existente: stash, descarte, traslado o inclusión de cambios ajenos en commits requieren permiso explícito. Vuelve a comprobar Git antes de reanudar.
- Incorpora pruebas de contrato para estas restricciones y actualiza `faro-req-desarrollo` a `1.3.1`.

### Actualización desde 1.8.0

1. Obtener `v1.8.1`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere migrar ni reinicializar workspaces; conserva el contrato `1.13.0`. La publicación no actualiza instalaciones existentes automáticamente.

## 1.8.0 — 2026-11-02

- Incorpora versionado de aplicaciones por componente: arquitectura descubre fuente/lectores, desarrollo prepara mecanismos autorizados y entrega actualiza valores existentes con evidencia del artefacto y de la versión efectiva.
- Propone para Laravel una versión literal en `config/app.php`, consumida mediante `config('app.version')`, sin usar `.env`. En .NET/Blazor respeta propiedades de build y assemblies; en otros stacks requiere evidencia del mecanismo nativo.
- Añade política opcional al perfil, confirmación por entrega o automatización explícita con límites, un único escritor e idempotencia: reintentos/promociones no incrementan y rollback recupera el artefacto anterior.
- Actualiza la guía completa de FARO con versionado de aplicaciones y los cambios de 1.7.0: glosario transversal, cierre de refactorizaciones y visuales Markdown/Mermaid. La publicación no instala ni modifica aplicaciones.

### Actualización desde 1.7.0

1. Obtener `v1.8.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere reinicializar workspaces ni cambiar el contrato `1.13.0`. Completar la política por componente antes de su primera entrega versionada.
3. Los mecanismos faltantes requieren desarrollo autorizado; publicar FARO no modifica las aplicaciones ni autoriza sus despliegues.

## 1.7.0 — 2026-11-02

### Cambios

- Exige cierre verificable de refactorizaciones: consumidores conectados, retiro/delegación de lógica sustituida, pruebas desde entradas reales y revisión independiente. Integra apoyos externos condicionados sin instalación automática ni nuevas rutas; Laravel incorpora análisis `lc:dead-code` de sólo lectura. Un método nuevo sin uso no acredita una extracción terminada.

- Añade un glosario de dominio opcional por workspace en `context/glossary.md`, consultado en cada interacción y mantenido sólo con evidencia y permiso documental. Distingue definiciones confirmadas, observaciones, pendientes y conflictos; conserva fuentes, ámbito, alias e historial sin generar RM ni seguimiento remoto artificial.
- Integra la política transversal en router y especialistas, incluidos incidentes, la plantilla genérica, el diagnóstico de presencia y pruebas de compatibilidad con espacios existentes.
- Añade diagramas opcionales Markdown/Mermaid dentro de DF, RM y planes técnicos: flujos, estados, secuencias y navegación trazables, sin documentos visuales paralelos.
- Integra todas las capacidades publicadas hasta 1.6.1, incluidos incidentes, lineamientos .NET/Blazor, estructura RFC y guía de flujos.

### Actualización desde 1.6.1

1. Obtener `v1.7.0`, verificar procedencia, inventario y checksums; comparar y confirmar el reemplazo completo de `faro/`.
2. No requiere reinicializar workspaces ni cambiar el contrato `1.13.0`. El glosario se crea bajo demanda con evidencia.
3. La publicación no instala capabilities externas ni modifica instalaciones del agente; su uso exige disponibilidad, procedencia y auditoría.

## 1.6.1

### Cambios

- Publica `docs/flujo-faro/README.md` como mapa central del router y cinco capítulos con árboles de decisión para instalación/inicio/doctor, arquitectura/ADR/RFC, solicitudes/desarrollo/QA/validación, incidentes e integraciones/entrega.
- Explica qué observa, qué pregunta, a quién deriva, qué produce y qué bloquea cada ruta, con fuentes y límites de los scripts reales. Incluye 23 diagramas Mermaid y comprobaciones de cobertura del inventario, enlaces y secciones.
- La guía conserva la revisión fuente de FARO 1.6.0 que describe; esta publicación sólo añade documentación, pruebas y metadatos de release. No cambia el comportamiento, las versiones individuales de skills ni el contrato de workspace.

### Actualización desde 1.6.0

1. Consultar la guía en el repositorio bajo el tag `v1.6.1`; `docs/` no se copia al instalar el árbol runtime `faro/`.
2. Si se actualiza la instalación, verificar procedencia, inventario y checksums, comparar el destino y confirmar el reemplazo completo como siempre.
3. No requiere migrar ni reinicializar workspaces, instalar nuevas dependencias externas ni modificar su `contractVersion`.

## 1.6.0

### Cambios

- Añade `faro-incidentes` como orquestador de registro INC, evidencia, investigación y conclusión independiente de una corrección BUG/RM/TEC. Admite cierre sin BUG sustentado y resultado no concluyente sin fingir recuperación.
- Delega investigación y post-mortem en capacidades externas revisadas de `obra/superpowers` y `github/awesome-copilot`, fijadas por commit e integridad; no las instala ni reemplaza skills locales implícitamente.
- Integra ruteo, plantillas bajo demanda, trazabilidad Jira/Azure DevOps y controles de disponibilidad externa. No exige migración de contratos ni crea incidentes artificiales para cada fallo de QA conocido.
- Conserva el item recibido aunque su tipo sea Bug sin confirmar el defecto ni duplicarlo; exige un tipo neutral sólo para altas nuevas de incidentes.
- Establece confirmación previa de versión y tag al entregar, criterio SemVer por impacto, creación de tags anotados y verificación de las referencias remotas autorizadas.

### Actualización desde 1.5.3 o 1.5.4

1. Obtener el tag `v1.6.0` publicado y verificar versión, procedencia, inventario y checksums. Incluye el formato de mensajes documentado en 1.5.4.
2. Comparar la instalación existente y solicitar confirmación antes de reemplazar el árbol completo `faro/`.
3. Confirmar por separado la instalación/reemplazo de las capacidades externas de incidentes y auditar revisión, archivos auxiliares y licencia. Un nombre coincidente no autoriza reemplazar una skill local.
4. No requiere migrar workspaces ni modificar su `contractVersion`; los registros INC se crean bajo demanda. La instalación de dependencias externas no se acredita con la sola publicación del tag de FARO.

## 1.5.4 — pendiente de publicación

### Cambios

- Define mensajes de commit con título en la primera línea, descripción funcional de una o dos oraciones y tareas asociadas al final, separadas por líneas en blanco.
- La descripción explica qué funcionalidad cambió, se agregó o se quitó, sin repetir el título ni incluir código, nombres de clases o detalles internos.
- Las tareas verificadas se indican como `#<ID>`, una por línea y fuera del título; si no hay tareas asociadas, se omite el bloque.
- Aplica la misma separación al título y la descripción de PR e incorpora pruebas de contrato del formato.

### Actualización desde 1.5.3

1. Obtener la release publicada y verificar versión, procedencia, inventario y checksums.
2. Comparar la instalación existente y solicitar confirmación antes de reemplazar el árbol completo `faro/`.
3. No requiere migrar workspaces, modificar su `contractVersion` ni reescribir commits o PR existentes.

## 1.5.3 — pendiente de publicación

### Cambios

- Extiende los lineamientos generales .NET/C# para incorporar operaciones en las clases y archivos existentes, reutilizando métodos y dependencias antes de agregar otros.
- No permite fragmentar clases en archivos como `Repository.Queries.cs`, `Repository.Resend.cs` o `Service.Commands.cs` por preferencia de organización o longitud del archivo: exige convención explícita del componente o autorización humana.
- Mantiene las excepciones de código generado y parciales exigidos por el framework. No autoriza consolidar archivos preexistentes ni crear repositorios paralelos o auxiliares sólo para ubicar el código nuevo fuera de su responsable.

### Actualización desde 1.5.2

1. Obtener la release publicada y verificar versión, procedencia, inventario y checksums.
2. Comparar la instalación existente y solicitar confirmación antes de reemplazar el árbol completo `faro/`.
3. No requiere migrar workspaces, modificar su `contractVersion` ni reorganizar código existente.

## 1.5.2 — pendiente de publicación

### Cambios

- Actualiza el template RFC con tabla de metadatos y secciones de resumen, problema, contexto, alcance, fuera de alcance, opciones evaluadas, decisión/estado actual, consecuencias, plan de acción, riesgos y mitigaciones, preguntas abiertas y referencias.
- Cada alternativa tiene descripción, pros y contras; el plan de acción y los riesgos usan tablas.
- Conserva los estados `open|accepted|rejected|withdrawn`, la trazabilidad y el hecho, restricción y evidencia del problema. Mantiene la ventana de comentarios y las posiciones atribuibles dentro de «Decisión / Estado actual».
- Añade pruebas de contrato para la estructura y la ausencia de contenido específico del ejemplo.
- Incorpora lineamientos Blazor adaptados de NZT como referencia editable de `faro-req-desarrollo`, complementaria a los comunes y .NET: componentes, formularios, modos de renderizado, prerenderizado, seguridad y rendimiento. No agrega rutas, dependencias ni migraciones; conserva procedencia y licencia MIT de la fuente.

### Actualización desde 1.5.1

1. Obtener la release publicada y verificar versión, procedencia, inventario y checksums.
2. Comparar la instalación existente y solicitar confirmación antes de reemplazar el árbol completo `faro/`.
3. No requiere migrar workspaces, modificar su `contractVersion` ni reescribir RFC existentes.


## 1.5.1 — pendiente de publicación

### Cambios

- Estandariza las actualizaciones remotas de Jira y Azure DevOps como bitácoras breves y útiles: sólo inicio/cierre de fase, unidades materiales, decisiones, bloqueos y referencias externas durables.
- Añade `faro/references/comment-format.md` con una plantilla común para desarrollo, QA, validación y entrega, sin transcripciones de comandos, archivos o pruebas intermedias.


### Actualización desde 1.5.0

1. Obtener la release publicada y verificar versión, procedencia, inventario y checksums.
2. Comparar la instalación existente y solicitar confirmación antes de reemplazar el árbol completo `faro/`.
3. Reiniciar la sesión o refrescar el índice de skills según el agente. No requiere migrar workspaces ni modificar su `contractVersion`.

## 1.3.0 — pendiente de publicación

### Cambios

- `faro-req-implementacion` pasa a llamarse `faro-req-desarrollo`: carpeta, nombre interno, catálogo, referencias y handoffs. Conserva el comportamiento y las precondiciones de desarrollo.
- Bootstrap compara también skills agregadas, retiradas y renombradas, y consulta el historial antes de reemplazar una instalación completa.
- Inicialización comprueba la coherencia de la suite antes de escribir el contrato de proyecto.
- Doctor valida las referencias locales y detecta `nextRoute` retiradas o desconocidas; no modifica el workspace.
- El validador del paquete comprueba referencias y changelog además de hashes e inventario.
- Los archivos distribuidos usan LF para que sus checksums no dependan de la conversión CRLF de Git en Windows.
- Desarrollo lee lineamientos comunes y por tecnología desde Markdown editables dentro de la skill. Incluye guías para .NET/C# (adaptadas de NZT) y Laravel, además de reglas de legibilidad, errores, configuración, cambios mínimos, refactorización y TDD.
- La validación local detecta referencias Markdown ausentes o vacías. Las personalizaciones de lineamientos no requieren editar `SKILL.md`; siguen siendo modificaciones locales que deben compararse y acordarse antes de actualizar la suite.

### Actualización desde 1.2.0

1. Obtener la release publicada y verificar versión, procedencia, inventario y checksums. No reutilizar el tag `v1.2.0` para este contenido.
2. Comparar la instalación existente y mostrar modificaciones locales, archivos eliminados y el renombre. Solicitar confirmación indicando el destino exacto.
3. Reemplazar todo el árbol `faro/`, conservando una copia recuperable hasta verificar el resultado. No superponer archivos: eso dejaría la carpeta retirada.
4. Actualizar el índice de skills o iniciar una sesión nueva según el agente.
5. Ejecutar doctor en cada workspace que se vaya a reanudar. Si `context/workflow.json.nextRoute` contiene el nombre anterior, solicitar autorización para sustituir únicamente ese valor por `faro-req-desarrollo`, preservando ID, versión, alcance, aprobaciones y tareas. Volver a ejecutar doctor antes de continuar.
6. No reinicializar proyectos, no reescribir documentos históricos ni cambiar `contractVersion`: el contrato sigue siendo `1.13.0`.

Una instalación nueva no requiere migrar workflows. La correspondencia consumida por herramientas está en `faro/references/suite-changelog.json`, que viaja con la suite y es la fuente de los renombres. No hay un alias ejecutable del nombre anterior.

Esta versión no está publicada por el solo hecho de modificar estos archivos. La instalación remota con procedencia verificada requiere publicar el commit y el nuevo tag `v1.3.0`.

## Mantenimiento de futuras releases

- Agregar una entrada al inicio de `suite-changelog.json` y una sección aquí; no reescribir entradas de releases publicadas.
- Sincronizar `manifest.json.version` y `suite-provenance.json.packageVersion/ref`. Registrar cada renombre en `renamedSkills`; los destinos deben existir o conducir por renombres posteriores a una skill vigente.
- Conservar la separación entre versión de paquete y contrato. Sólo cambiar el contrato si su estructura o política cambia realmente.
- Generar checksums con `python tools/update_checksums.py`. Usar `--normalize-line-endings` sólo al preparar una nueva release desde un checkout CRLF, nunca para ocultar una discrepancia de una release publicada o instalada.
- Ejecutar `python -B -m unittest discover -s tests -p 'test_*.py'`, `python tests/validate_package.py` y `python faro/scripts/verify-routing.py` antes de publicar. Verificar también una copia instalada con `--installed-at`.
- Publicar el nuevo tag únicamente después de las verificaciones. No mover ni reutilizar tags publicados.
