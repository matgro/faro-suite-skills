# 05 — Integraciones, capacidades auxiliares y entrega controlada

[Volver al índice](README.md) · [Incidentes](04-incidentes.md)

## Alcance: gobernanza, capability y efectos son capas distintas

`faro` elige una especialista; el adaptador de seguimiento gobierna permisos y trazabilidad; la capability técnica ejecuta llamadas autorizadas. Una integración, una skill instalada o un tag no aprueban requisitos, QA, implementación ni despliegues.

Esta página describe instrucciones para el agente contenidas en Markdown y catálogos. No hay un daemon de sincronización ni un pipeline de despliegue implementado por estos diagramas. Las herramientas del runtime y las reglas del proyecto deben permitir ejecutar y verificar cada operación real.

**Fuentes:** [router](../../faro/SKILL.md), [adaptador Jira](../../faro/faro-int-jira/SKILL.md), [adaptador Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [adaptador Plane](../../faro/faro-int-plane/SKILL.md), [entrega](../../faro/faro-entrega/SKILL.md).

## 1. Conectar/configurar: decisión humana y perfil antes de operar

| Entrada | Se pide / lee | Se verifica / escribe | Bloqueo o límite |
| --- | --- | --- | --- |
| Inicialización con `REQUIRED` y proveedor confirmado | Decisión ya recogida por inicialización; contrato, perfil, estado y fuentes | Adaptador del proveedor y metadatos no sensibles en `context/requirements/project-profile.md` | No repetir la consulta de bootstrap ni recibir solicitudes antes de `available` |
| Proyecto `available` sin integración o con cambio de política | Petición explícita de agregar/configurar y autorización humana | Registrar modo, proveedor, alcance permitido y fuente de autorización | Una URL recibida no autoriza por sí sola cambiar política |
| Jira `REQUIRED` | URL base y clave del proyecto confirmadas | Acceso, credenciales, tipos, workflows y relaciones reales para RM/BUG/TEC/INC/TASK | URL/clave obligatorias antes de crear/importar solicitudes; no asumir un workflow global |
| Azure DevOps `REQUIRED` | URL de organización, proyecto, área, equipo y configuración aplicable | Lectura autenticada de tipos, workflows por tipo, relaciones, campos, áreas e iteraciones reales | Valores globales son propuestas hasta confirmación y verificación |
| Plane `REQUIRED` | URL del proyecto; autorización para instalar el MCP oficial si falta | Acceso con la key global, workspace, identificador, versión de API, tipos, estados y relaciones reales | La URL define instancia, workspace y UUID; la API key no se pide en el chat ni se guarda en el perfil |
| `OFF` | Perfil y alcance del pedido | Consulta, arquitectura y documentación sin unidad gobernada | No crear RM/BUG/TEC Markdown como gestor local ni convertir `OFF` en `REQUIRED` por inferencia |

`*.visualstudio.com` y `dev.azure.com` se tratan como el mismo proveedor `AZURE_DEVOPS`; se conserva la URL confirmada, no se transforma automáticamente. La URL de proyecto puede descomponerse como propuesta en organización/proyecto, pero esos valores se confirman. No trasladar los valores ilustrativos o predeterminados del repositorio a otro proyecto como hechos.

```mermaid
flowchart TD
    K0["Leer contrato, perfil, estado y autorización"] --> K1{"Configuración dentro de inicialización"}
    K1 -->|"Sí"| K2["Reusar decisión REQUIRED y proveedor ya confirmados"]
    K1 -->|"No"| K3{"Petición explícita de configurar en available"}
    K3 -->|"No"| K4["No cambiar política ni integración"]
    K3 -->|"Sí"| K5["Confirmar metadatos y cambios autorizados"]
    K2 --> K6["Adaptador JIRA, AZURE_DEVOPS o PLANE"]
    K5 --> K6
    K6 --> K7{"Credenciales y capability disponibles para lectura autenticada"}
    K7 -->|"No"| K8["Registrar bloqueo sin llamadas remotas"]
    K7 -->|"Sí"| K9["Descubrir tipos, workflows por clase, campos y relaciones reales"]
    K9 --> K10["Persistir sólo metadatos verificados y permisos en perfil"]
```

**Fuentes:** [ruteo de integración](../../faro/SKILL.md), [política Jira](../../faro/faro-int-jira/SKILL.md), [configuración Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [perfil y sus campos](../../faro/templates/project-profile.md).

### Credenciales: localización segura no equivale a permiso adicional

Los adaptadores permiten usar el entorno ya inyectado o un `.env` **global de un agente**, incluso de otro agente, en sus directorios de configuración fuera del workspace y de repositorios indexados. Prohíben buscar o leer `.env` del workspace, de una aplicación o de un repositorio. No reutilizar credenciales de la aplicación. Usar valores sólo para la llamada autenticada, sin imprimirlos, exportarlos ni persistirlos en perfil, evidencia o comentarios.

- **Jira:** para el readback de cierre, `JIRA_BASE_URL`, `JIRA_EMAIL` y `JIRA_API_TOKEN` permanecen fuera del workspace. La raíz global debe coincidir exactamente con `jira.base_url` y la URL catalogada antes de enviar el token. Si falta alguna, bloquear; una URL, exportación o texto manual no sustituye la fuente remota bajo política `REQUIRED`.
- **Azure DevOps:** `AZDO_PAT` permanece fuera del workspace. La capability requiere `AZDO_ORGANIZATION_URL` y `AZDO_PAT`; contempla valores opcionales de proyecto, área, equipo, iteración, asignado y timeout. Los metadatos globales sólo se aceptan si coinciden con el perfil ya confirmado; si se proponen durante inicialización, exigen confirmación y lectura remota antes de persistirlos. Sin PAT, no consultar ni modificar el servicio.
- **Plane:** `PLANE_API_KEY` permanece en la configuración global del agente. Sin `PLANE_BASE_URL` sólo se autoriza `https://api.plane.so`; una instancia propia la exige y debe coincidir con `plane.project_url`. El workspace cambia por proyecto, por lo que el del MCP se contrasta con esa URL antes de escribir.

**Fuentes:** [fuentes de credenciales Jira](../../faro/faro-int-jira/SKILL.md), [fuentes globales Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [variables y seguridad de la capability](../../faro/azure-devops-rest-v7/SKILL.md).

## 2. Qué lee, verifica y escribe cada integración

| Capa | Lee / verifica | Escribe dentro del alcance autorizado | Lo que no acredita |
| --- | --- | --- | --- |
| `faro-int-jira` → `jira-rest-v3` | Perfil, URL/clave, acceso, mapeo RM/BUG/TEC/INC/TASK, workflow de cada tipo y relaciones padre/hijo y origen/derivado | Items propios, SRC, referencia remota en catálogo/expediente y comentarios, vínculos o transiciones permitidos | Jira no aprueba definición, QA, validación, entrega ni cierre |
| `faro-int-azure-devops` → `azure-devops-rest-v7` | Organización/proyecto, mapeos y estados por tipo, relaciones, campos, áreas, iteraciones y valores configurados | Items propios, SRC, referencia remota en catálogo/expediente y comentarios, vínculos o transiciones permitidos | Azure DevOps no aprueba funcionalidad, implementación, entrega ni cierre |
| `faro-int-plane` → `plane-mcp-server` | Perfil, URL, workspace, acceso, mapeo RM/BUG/TEC/INC/TASK, estados y relaciones; `WORK_ITEM` si el proyecto no tiene tipos | Items propios, SRC, referencia remota en catálogo/expediente y comentarios, vínculos o transiciones permitidos | Plane no aprueba definición, QA, validación, entrega ni cierre |
| `faro-int-local` → `scripts/local_tracker.py` | Perfil con bloque `local` fijo y que el gestor responda; sin URL ni credenciales | Items `LOCAL-NNNN.md` en `context/seguimiento/` con estado e historial, referencia en catálogo y comentarios o transiciones permitidos | El gestor local no aprueba definición, QA, validación, entrega ni cierre |
| Capability `azure-devops-rest-v7` | Conectividad/identidad, tipos, estados por tipo, relaciones e item actual antes de modificarlo; identidades accesibles si hace falta validar asignado | Llamadas reales autenticadas con `curl`, JSON/JSON Patch según operación y readback del recurso afectado | No clasifica trabajo ni modifica el contrato FARO; no es ruta de ciclo de vida |

`azure-devops-rest-v7` está distribuida en el árbol y declarada en el manifest; eso no prueba descubrimiento, credenciales o permisos del runtime de destino. `jira-rest-v3` es una capability **externa**: no se distribuye aquí su implementación ni se puede afirmar su instalación o detallar una API no contenida en estas fuentes. `plane-mcp-server` también es externa: se propone desde su [origen oficial](../../faro/faro-int-plane/references/capability-plane.md) y se instala sólo con autorización. Una capability ausente no se sustituye por una sincronización simulada.

El perfil registra un mapeo por clase local —RM, BUG, TEC, INC y TASK—, nunca un tipo o workflow global supuesto. Cada clase apunta a un tipo remoto confirmado y a sus equivalencias de estado; distintos tipos del mismo proyecto pueden usar workflows diferentes. También se verifican por separado las relaciones padre/hijo para TASK y origen/derivado para INC y su corrección.

La capability Azure DevOps prescribe descubrir conexión, tipos, campos del tipo, relaciones, áreas, iteraciones de proyecto/equipo y estados de cada tipo mapeado antes de registrar valores definitivos o crear items. Antes de responder por estado o decidir una transición se releen item, tipo, estado y relaciones pertinentes. Después de crear, actualizar, comentar, transicionar o vincular, se relee exactamente el recurso afectado; una respuesta HTTP exitosa ni comprobar solamente que el item existe acreditan el efecto solicitado.

Jira, Azure DevOps, Plane o el gestor local conserva la autoridad de estado operativo, prioridad, asignación, área/iteración y cola. Catálogo, expediente y workflow sólo guardan proveedor, key/ID, URL, tipo observado, fecha y relaciones necesarias para localizar el trabajo. Un último readback puede quedar como evidencia fechada no canónica, nunca como segundo estado local.

**Fuentes:** [adaptador Jira](../../faro/faro-int-jira/SKILL.md), [adaptador Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [adaptador Plane](../../faro/faro-int-plane/SKILL.md), [capability técnica y operaciones](../../faro/azure-devops-rest-v7/SKILL.md), [inventario distribuido](../../manifest.json), [verificación de escrituras de INC](../../faro/faro-incidentes/SKILL.md).

### Estados operacionales, estimación y permisos

| Regla | Contrato exigido | Bloqueo / autorización independiente |
| --- | --- | --- |
| Tipo por clase | RM, BUG, TEC, INC y TASK se mapean individualmente a tipos remotos confirmados; un INC nuevo usa tipo neutral y TASK uno compatible con padre/hijo | No reutilizar otro tipo por conveniencia ni tomar el tipo recibido como clasificación funcional |
| Workflow por tipo | Cada tipo usado mapea sus equivalentes reales `PENDING`, `DOING`, `DONE` y, si existe, `CANCELLED`; los workflows pueden diferir dentro del mismo proyecto | Si falta tipo, relación o transición, bloquear sólo la operación afectada y pedir configuración; no asumir nombres de otro proceso o proveedor |
| Inicio y trabajo | Iniciar en equivalente de `PENDING` o `DOING`; mantener trabajo durante definición, análisis, UX, desarrollo, QA, validación y entrega | El estado remoto no reemplaza autorización de fase/versionado FARO |
| Fin o cancelación | `DONE` sólo se solicita mediante la operación explícita de cierre aplicable: `faro-cierre` para RM/BUG/TEC, cierre del incidente para INC y cierre explícito de la unidad para TASK; siempre con lectura previa y readback. `CANCELLED` exige cancelación humana explícita | Una fase o tarea local `COMPLETADA`, commit, push, PR, merge, tag, release o deploy no cierra ningún item; concluir que no hay defecto no cancela INC |
| Alta de `Task` en Azure DevOps | Campo de estimación configurado, editable y compatible; si se omite estimación, usar el valor numérico `1` | No crear si el campo no acepta el valor; no reemplazar estimación explícita ni aplicar `1` a otros tipos sin instrucción |
| Vincular una `Task` recibida | Preservar item y su información | Vincular no autoriza modificar su estimación |
| Actividad, iteración o asignado no validados | Consultar campos/valores, iteraciones del equipo e identidades accesibles según corresponda | No adivinar, sustituir silenciosamente ni aplicar porque existe un default |
| Mutaciones fuera del seguimiento básico | Asignación, prioridad, adjuntos, borrado, tiempos y sprints requieren autorización específica | En Azure DevOps también cambiar área, iteración, actividad o estimación exige autorización independiente, aunque haya defaults |

`REQUIRED` permite crear items RM, BUG, TEC, INC o TASK conforme al mapeo de clase verificado, mantener vínculos configurados, publicar hitos relevantes y transicionar según el mapeo. Cada RM/BUG/TEC/INC tiene item propio; cada TASK remota tiene padre verificado. Un BUG directo, derivado de QA o derivado de INC conserva esa relación tanto en el expediente como en el item y no se crea sin expected/reproducción y autorización aplicables. INC y derivado nunca se convierten entre sí ni comparten cierre. `REQUIRED` no habilita modificar esquemas/procesos remotos ni ampliar campos por conveniencia.

**Fuentes:** [estados y límites Jira](../../faro/faro-int-jira/SKILL.md), [estimación y límites Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [validación de valores y mutaciones](../../faro/azure-devops-rest-v7/SKILL.md), [defaults del perfil](../../faro/templates/project-profile.md).

### Cambiar de gestor

El usuario lo pide con «/faro cambiar gestor a Plane», o al gestor que corresponda. `faro-cambio-seguimiento` solicita los datos del destino, pregunta si migrar los items y reenlaza los expedientes; `faro-migracion-jira-plane` hace la copia de Jira a Plane. No editar `provider` a mano. El árbol, los datos que se piden y los límites están en [06. Cambiar de gestor](06-cambio-de-gestor.md).

## 3. Recepción, trazabilidad, comentarios y fallo de sincronización

Una issue recibida genera fuente `SRC-JIRA-<KEY>`; un work item de Azure DevOps, `SRC-AZDO-<ID>`; uno de Plane, `SRC-PLANE-<PROJECT-N>`. Se entregan a la ruta que corresponda por evidencia —no por el nombre del tipo remoto—; un síntoma o causa desconocida requiere `faro-incidentes`. Para solicitudes externas sin item recibido, el alta acompaña la creación del expediente. Conservar trazabilidad bidireccional y las referencias disponibles a repositorio, plan, rama, PR, QA o entrega; catálogo y expediente guardan proveedor, key/ID, URL, tipo observado y fecha de lectura, nunca una copia canónica de estado, prioridad, asignado, área, iteración o sprint.

La migración de un workspace no crea items remotos. Si un expediente migrado conserva vacíos proveedor, ID y URL, el adaptador crea o importa y relee el mismo item; después `work_item_contract.py link-external` completa ese triple de forma atómica. El comando no sobreescribe referencias parciales o distintas. Hasta reconciliarla, la unidad permanece diagnosticable pero no avanza ni se congela; crear un segundo item para eludir el conflicto está prohibido.

En INC, un item recibido de tipo Bug conserva ID/tipo/contenido y workflow verificado: no prueba defecto y no obliga a crear un neutral adicional. **Sólo las altas nuevas** del INC exigen tipo neutral autorizado; si falta, pedir decisión sin inventar Incident ni usar Bug por defecto. Un neutral separado del recibido necesita decisión explícita y enlace al original. INC y corrección mantienen IDs/vínculos independientes y criterios de cierre distintos; véase [incidentes](04-incidentes.md).

```mermaid
flowchart TD
    S0["Solicitud o INC con política REQUIRED"] --> S1{"Item recibido"}
    S1 -->|"Sí"| S2["Leer, preservar ID y tipo; registrar SRC y decidir ruta"]
    S1 -->|"No"| S3["Confirmar tipo y alta autorizada; neutral si INC"]
    S2 --> S4["Releer item, tipo, estado y relaciones; ejecutar sólo la mutación autorizada"]
    S3 --> S4
    S4 --> S5{"Readback del recurso afectado confirma exactamente el efecto"}
    S5 -->|"Sí"| S6["Registrar evidencia y continuar fase permitida"]
    S5 -->|"No"| S7["Conservar trabajo local y error real en waitingOn"]
    S7 --> S8["No avanzar fase ni declarar cierre remoto"]
```

### Comentarios breves, no transcript

Publicar por inicio/cierre de fase, unidad material completada o bloqueada, decisión/cambio de alcance/autorización/dependencia, resultado de QA que cambie el siguiente paso o referencia durable de una operación externa autorizada. No comentar cada lectura, comando, archivo, intento o prueba. Si una unidad finaliza en la sesión sin decisión, bloqueo ni referencia durable, resumirla al cerrar su tarea inmediata.

La plantilla permite como máximo cuatro líneas, omitiendo opcionales:

```text
<Fase> · <acción o unidad> — <COMPLETADA | BLOQUEADA | EN CURSO>
<resultado verificable, en una oración>
Evidencia: <enlace o referencia durable>.
Siguiente: <acción, fase o bloqueo>.
```

No prefijo `FARO`, autor, fecha, repetición de estado remoto, comandos, hashes, conteos de pruebas, rutas locales o antecedentes ya enlazados. No afirmar aprobación, merge, validación o despliegue no ocurridos. Este formato no es el del mensaje de commit/PR.

### Fallos reales y recuperación del flujo

Si falla una sincronización obligatoria, guardar el error real sin secretos en `waitingOn` y **no pasar a la siguiente fase dependiente**. Una respuesta de escritura exitosa no basta: releer item, comentario o vínculos afectados antes de afirmar éxito. En entrega, reportar por separado la operación Git/deploy y la sincronización; la primera puede haber ocurrido, pero el cierre queda bloqueado sin readback y nunca se inventa una reversión automática.

La capability Azure DevOps distingue `401` (PAT ausente/vencido/inválido), `403` (permisos/scope), `404` (confirmar configuración y referencia), `400` (payload/campo/estado no permitido) y `429` (respetar `Retry-After`, reintento acotado). La respuesta no autoriza ampliar permisos, cambiar el proceso ni omitir el seguimiento.

**Fuentes:** [trazabilidad y fallos Jira](../../faro/faro-int-jira/SKILL.md), [trazabilidad y fallos Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [seguimiento INC](../../faro/faro-incidentes/SKILL.md), [plantilla y frecuencia de comentarios](../../faro/references/comment-format.md), [fallos de la capability](../../faro/azure-devops-rest-v7/SKILL.md), [ciclo de expedientes](../../faro/references/work-item-lifecycle.md).

## 4. Entrega: cada acción necesita su alcance autorizado

| Acción / entrada | Preparación y ejecución permitida | Evidencia de salida / bloqueo |
| --- | --- | --- |
| Crear rama para RM/BUG/TEC | Base autorizada y convención observada del repositorio; si no existe una, usar `feature/<ID>-<descripcion-kebab-case>` | No imponer el fallback sobre una regla real, usar `feat/` por inferencia, pisar cambios ajenos ni confundir creación con publicación |
| Commit | RM/BUG/TEC, versión, validación, reglas del repositorio, Git y diff revisados | Sólo archivos del alcance; sin secretos/configuración local/generados indebidos |
| Push | Rama, remoto y referencias autorizadas; decisión de versión/tag resuelta | Verificar referencia remota; push no crea PR, release ni deploy |
| PR | Título y descripción funcional, tareas verificadas, diff y checks | Registrar referencia real; abrir PR no prueba merge |
| Release/tag | Versión, commit validado, artefacto e integridad coherentes | Un tag no prueba release de plataforma ni despliegue |
| Deploy | Ambiente nombrado, artefacto identificado, migraciones, health checks, observabilidad y rollback conocidos | Producción no se infiere; no reconstruir una versión distinta |
| Rollback | Acción y ambiente autorizados, reglas y riesgos revisados | Rollback de código no autoriza rollback destructivo de datos |

La skill lee reglas de repositorio, CI, despliegue, rollback y estado Git; declara huecos, checks, migraciones, configuración/secretos **por clave**, riesgos y evidencia de validación. Ejecuta sólo la operación solicitada y registra referencia/resultado/evidencia en `<ID>-entrega.md` del expediente estable. Con seguimiento `REQUIRED`, comenta o vincula la operación externa y relee tanto ese recurso como el item. No modifica el estado remoto a `DONE`, no genera `<ID>-cierre.json`, no congela el expediente y no limpia workflow: esas acciones pertenecen a `faro-cierre`.

```mermaid
flowchart TD
    T0["Pedido explícito de entrega"] --> T1["Identificar artefacto, versión, validación, Git y reglas"]
    T1 --> T2{"Acción y ambiente si aplica autorizados"}
    T2 -->|"No"| T3["Bloquear por decisión faltante"]
    T2 -->|"Sí"| T4{"Commit, push, PR o release"}
    T4 -->|"Sí"| T5["Resolver versión y tag antes de modificar o entregar"]
    T4 -->|"No"| T6["Verificar artefacto, ambiente y controles operacionales aplicables"]
    T5 --> T7["Revisar diff, checks y alcance"]
    T6 --> T7
    T7 --> T8["Ejecutar sólo acción autorizada"]
    T8 --> T9["Verificar efecto y registrar resultado real"]
    T9 --> T10["Sincronizar/readback si REQUIRED y actualizar evidencia de entrega"]
    T10 --> T11["Volver a la fase pendiente; cierre sólo por faro-cierre"]
```

**No auto-fix durante deploy:** `faro-entrega` no implementa código. Un fallo de checks o de despliegue se registra con su resultado y límites; corregir vuelve a la fase correspondiente y a su autorización. No modificar aplicación, migraciones o configuración ni lanzar rollback no autorizado para conseguir un indicador verde. Validación no es aceptación productiva; aceptación no es deploy. Si hubo despliegue sin verificación posterior, reportarlo **desplegado, no validado**.

**Entrega no es cierre:** crear rama o commit, hacer push, abrir o fusionar PR, crear tag, publicar release, desplegar o ejecutar rollback puede ser un paso requerido por el alcance, pero su éxito no incorpora por sí solo conocimiento vigente ni completa el item. La validación enumera todas las operaciones externas exigidas; `faro-cierre` exige igualdad exacta con las filas `SATISFIED` y evidencias locales de `<ID>-entrega.md`, junto con CA y promoción documental, antes de solicitar `DONE`. Sólo después genera mediante el CLI central `<ID>-cierre.json`, congela el expediente v2 y limpia su continuidad.

**Fuentes:** [rol, precondiciones, procedimiento e invariantes de entrega](../../faro/faro-entrega/SKILL.md), [cierre explícito](../../faro/faro-cierre/SKILL.md), [ciclo de expedientes v2](../../faro/references/work-item-lifecycle.md), [límites de desarrollo](../../faro/faro-req-desarrollo/SKILL.md), [ruteo de salida](../../faro/SKILL.md).

### Mensajes de commit y PR

Primera línea: título breve; luego línea en blanco y una o dos oraciones que expliquen qué funcionalidad cambió, se agregó o se quitó, sin repetir el título, incluir código, clases o detalles internos. Al final, tras otra línea en blanco, sólo las tareas asociadas verificadas como `#<ID>`, una por línea; si no existen, omitir el bloque. Preservar saltos de línea, no aplanar el mensaje. En PR, primera línea como título y resto como descripción. El push publica el mensaje existente; no lo rehace.

**Fuente:** [mensajes de entrega](../../faro/faro-entrega/SKILL.md).

## 5. Versión, SemVer, tags y publicación verificable

### Decisión antes de tocar versión o entregar

Inspeccionar reglas del repositorio, versión declarada, diff, tags locales/remotos y alcance acumulado desde la última publicación aplicable a la línea, no sólo el último commit. Si el remoto no se puede consultar, informar el bloqueo, no afirmar disponibilidad del tag.

Respetar primero el esquema explícito del proyecto. Si usa SemVer:

| Incremento | Impacto del contrato público | Precaución |
| --- | --- | --- |
| `PATCH` | Corrección compatible de comportamiento incorrecto | Un prefijo `fix` no prueba compatibilidad |
| `MINOR` | Funcionalidad nueva compatible o deprecación pública | Reiniciar PATCH |
| `MAJOR` | Cambio incompatible que exige adaptar consumidores | Reiniciar MINOR y PATCH |

Aplicar el mayor impacto del conjunto y calcular con herramientas, no orden alfabético. `docs`, `test`, `ci` o `chore` no fuerzan incremento; tamaño del diff tampoco lo decide. Para suites también cuentan instrucciones, rutas y formatos públicos. En `0.y.z` o prereleases, seguir la política explícita sin asumir estabilidad ni publicar prerelease como estable.

Aplicar primero la política aprobada por componente: `CONFIRMAR_POR_ENTREGA` pide decisión; `AUTOMATICA` permite decidir el incremento sólo dentro de límites expresos de impacto y de una entrega ya autorizada. Fuera de esos límites, o sin política aprobada, consultar. Proponer versión concreta y justificar; una sola confirmación agrupa pendientes: «Propongo <versión> (<PATCH|MINOR|MAJOR>) por <motivo>. ¿Actualizamos la versión y creamos/publicamos el tag <tag> en <remoto>, junto con la entrega en <rama>?». No repetir decisiones ya autorizadas. Entregar sin incremento o sin tag también requiere decisión explícita; pedir push no autoriza versionar/taguear. Un tag sólo local no se publica; una versión ya preparada no se incrementa otra vez.

**Fuentes:** [precondiciones de entrega](../../faro/faro-entrega/SKILL.md), [decisión humana y SemVer](../../faro/faro-entrega/references/versionado-y-tags.md).

### Versión de aplicación: fuente, artefacto y runtime

La sección **Versionado de aplicaciones** de `context/requirements/project-profile.md` identifica componente/root/repositorio, stack, ruta/clave de fuente, lectores/derivados, esquema y tag, decisión, comandos observados y permisos con evidencia. [Arquitectura](02-arquitectura-y-decisiones.md#versionado-de-aplicaciones-por-componente) descubre/proporciona propuesta; desarrollo autorizado instala un mecanismo faltante; entrega actualiza valores del mecanismo existente. Si falta mecanismo o se exige cambiar lectores, volver a desarrollo: la excepción acotada de actualizar la versión no permite implementar código ni auto-fix durante deploy.

**Una versión por entrega versionada, no por commit, push o retry.** Varios commits pueden formar la misma entrega. Reintento o promoción conserva versión y mismo artefacto; rollback usa el artefacto anterior autorizado. Cambiar contenido no es promover el mismo artefacto. Las versiones de aplicación, RM, contrato y suite no se sincronizan por conveniencia.

1. Resolver versión e impacto acumulado bajo `CONFIRMAR_POR_ENTREGA` o `AUTOMATICA` explícitamente autorizada; confirmar sólo decisiones pendientes. Política automática no autoriza nuevas entregas, deploy, ambientes, tags/remotos ni cambios fuera de scope.
2. Actualizar la fuente única mediante su escritor autorizado y validar valor/lectores/derivados y diff. Si la gobierna CI, verificar su salida sin editar otra fuente en paralelo. No leer ni escribir `.env`; no introducir `VERSION` duplicado ni otro número manual en UI. En Laravel la propuesta nueva es la clave `version` de `config/app.php`, leída como `app.version`; en .NET/Blazor `Version` en `.csproj` o `Directory.Build.props` por conjunto co-versionado, sin cambiar `AssemblyVersion` a ciegas. Mantener mecanismos existentes hasta autorización.
3. Crear commit y tag anotado sólo si están autorizados, sobre el SHA validado; comprobar colisiones y publicación conforme al subproceso siguiente. Un tag local no es publicación remota.
4. Construir desde ese mismo SHA con comandos observados y permisos vigentes; registrar identidad del artefacto y su versión. Caché Laravel sólo se regenera en build/deploy autorizado. No inventar comandos para otros stacks ni ejecutar un build no autorizado.
5. Desplegar sólo al ambiente autorizado y leer de vuelta la versión real mediante el mecanismo runtime observado, comparando versión, SHA/artefacto y ambiente. Si falta acceso o lector, registrar pendiente; no afirmar despliegue por existencia de tag ni validación productiva por un build verde.

```mermaid
flowchart LR
    E0["Política por componente y entrega autorizada"] --> E1["Decidir versión dentro de límites"]
    E1 --> E2["Editar fuente única y validar"]
    E2 --> E3["Commit y tag anotado autorizados; mismo SHA"]
    E3 --> E4["Build autorizado; artefacto identificado"]
    E4 --> E5["Deploy al ambiente autorizado"]
    E5 --> E6["Readback runtime: versión, artefacto y ambiente"]
    E4 --> E7["Retry o promoción: misma versión y artefacto"]
    E7 --> E5
    E5 --> E8["Rollback autorizado: artefacto anterior"]
```

Registrar en la tarea/artefacto de entrega existente identificador de entrega, componente, base, versión anterior/objetivo, tag, acciones autorizadas, SHA final, artefacto/digest, ambiente y evidencia; no crear otro archivo obligatorio ni duplicar el valor actual en el perfil. En retry reconciliar registro con Git/CI/remoto y verificar lo ya preparado, sin incrementar de nuevo. Si CI gobierna la versión, mantener un único escritor; sin reserva/serialización suficiente, detener asignaciones concurrentes y resolver colisiones. Si el mecanismo exige builds por ambiente, declarar esa limitación y obtener política explícita, no afirmar promoción del mismo artefacto.

Las flechas conservan puertas de autorización: una entrega limitada a commit/tag se detiene allí. Registrar qué se ejecutó, verificó o quedó pendiente; el esquema no ejecuta un scheduler ni presupone deploy. El glosario ayuda a interpretar nombres de componentes sin sustituir su identidad técnica ni autorización. Un refactor pendiente de integración/revisión no se vuelve completo por versionarlo.

**Fuentes:** [política de aplicaciones](../../faro/references/application-versioning.md), [glosario](../../faro/references/domain-glossary.md), [cierre de refactor](../../faro/references/refactoring-completion.md).

### Subproceso de publicación

```mermaid
flowchart TD
    V0["Inspeccionar impacto acumulado, versiones y tags"] --> V1["Aplicar política aprobada; confirmar sólo pendientes de versión y publicación"]
    V1 --> V2{"Incremento autorizado"}
    V2 -->|"Sí"| V3["Sincronizar metadatos, changelog e integridad"]
    V2 -->|"No, decisión explícita"| V4["Preservar versión acordada"]
    V3 --> V5["Validar repositorio y commit objetivo"]
    V4 --> V5
    V5 --> V6{"Tag autorizado"}
    V6 -->|"Sí"| V7["Comprobar colisiones y crear o verificar tag anotado sobre SHA validado"]
    V6 -->|"No"| V8["Ejecutar únicamente salida autorizada sin tag"]
    V7 --> V9{"Publicación remota autorizada"}
    V9 -->|"No"| V10["Conservar tag local sin publicarlo"]
    V9 -->|"Sí"| V11["Publicar referencias explícitas; atomic si rama y tag juntos y servidor compatible"]
    V11 --> V12["Leer remoto y comparar rama y tag pelado con SHA validado"]
    V12 --> V13["Verificar contenido e integridad; reportar cualquier publicación parcial"]
```

1. Confirmar versión, tag, commit, rama y remoto; comprobar colisiones locales/remotas. En FARO, convención `v<MAJOR>.<MINOR>.<PATCH>`. No mover, sobrescribir, borrar o reutilizar un tag publicado para contenido diferente.
2. Si se autorizó incremento, sincronizar metadatos y changelog antes de commit. Para la **suite FARO**, la referencia enumera `manifest.json.version`, `faro/references/suite-provenance.json` (`packageVersion/ref`), `faro/references/suite-changelog.json`, `CHANGELOG.md` y `checksums.sha256`. No igualar `contractVersion` ni versiones individuales por conveniencia. Este listado documenta una entrega futura autorizada: no ordena modificar esos archivos al leer esta guía.
3. Ejecutar validaciones y revisar diff. Crear el commit y tag anotado sobre su SHA validado; firmar sólo si la política lo exige y existe capacidad. Si un tag existente coincide, verificarlo, no recrearlo.
4. Publicar sólo referencias explícitas autorizadas; preferir `git push --atomic <remoto> <ref-rama> <ref-tag>` si se publican juntas y el servidor lo admite. No `--tags` ni force push. Si queda una publicación parcial, informar exactamente qué falta.
5. Leer con `git ls-remote` y comparar rama y **commit resuelto** del tag con el SHA validado; para tag anotado usar `refs/tags/<tag>^{}`, no el SHA del objeto tag. Verificar además contenido versionado e integridad del commit etiquetado.
6. Reportar versión, commit, rama, tag local/remoto y checks reales. Una rama publicada no publica automáticamente un tag; un tag no crea PR, release de plataforma ni deploy. El bootstrap FARO exige el tag remoto de procedencia: una versión sin él queda pendiente para instalación verificada.

**Fuentes:** [publicación verificada](../../faro/faro-entrega/references/versionado-y-tags.md), [instalación y tag de procedencia](../../bootstrap/SKILL.md).

## 6. Catálogo Laravel: auxiliares del caller, no rutas nuevas

Todas las capacidades siguientes son opcionales, externas y subordinadas a una especialista FARO ya elegida. Antes de uso deben aparecer instaladas, habilitadas y con escaneo permitido; arquitectura, contrato, artefacto activo y autorización deciden el alcance. Estar catalogada no demuestra instalación ni habilita efectos extra.

| Capacidad / origen del catálogo | Escenario y caller documentados | Límites |
| --- | --- | --- |
| `laravel-development-workflow` — `Junaid-PK/laravel-development-workflow` | `faro-qa-ejecucion`, apoyo para BUG Laravel: reproducción, causa raíz, regresión y verificación proporcional | QA no modifica código; hallazgo y corrección siguen sus rutas FARO |
| `analyze-error` — `edulazaro/laraclaude` | Stacktrace Laravel reproducible → `faro-req-analisis-tecnico` | Diagnóstico no autoriza fix |
| `boost-inspect` — `edulazaro/laraclaude` | Inspección runtime autorizada y Laravel Boost disponible → `faro-req-analisis-tecnico` | Apoyo opcional, no requisito universal; no simular runtime |
| `generate-test` — `edulazaro/laraclaude` | Prueba de regresión autorizada → `faro-req-desarrollo` | Plan, versión, tarea y convenciones del repositorio siguen vigentes |
| `configure-nightwatch` — `laravel/agent-skills` | Nightwatch explícitamente autorizado → especialista FARO de la fase aplicable | El router no fija una única especialista para todos sus usos; no ampliar alcance ni instalar/configurar automáticamente |
| `starter-kit-upgrade` — `laravel/agent-skills` | Actualización selectiva de starter kit explícitamente autorizada → especialista de la fase aplicable | No equivale a crear scaffold ni aprobar una actualización general |
| `deploying-to-cloud` — `laravel/agent-skills` | Laravel Cloud explícitamente autorizado → especialista de fase aplicable; la acción de despliegue pasa por `faro-entrega` | Ambiente, checks, observabilidad y rollback siguen siendo obligatorios; sin auto-fix |

```mermaid
flowchart TD
    L0["Escenario Laravel confirmado"] --> L1["faro elige especialista de fase y alcance autorizado"]
    L1 --> L2{"Auxiliar catalogado, instalado, habilitado y con escaneo permitido"}
    L2 -->|"No"| L3["Informar indisponibilidad o bloqueo sin fingir ejecución"]
    L2 -->|"Sí"| L4["Invocar auxiliar dentro del contrato del caller"]
    L4 --> L5["Devolver evidencia al artefacto de la fase"]
    L5 --> L6["Corrección, QA y entrega conservan sus puertas de autorización"]
```

**Fuentes:** [catálogo, usos y mantenimiento](../../faro/references/laravel-external-skills.json), [filas de ruteo Laravel e invariantes](../../faro/SKILL.md), [límites de QA](../../faro/faro-qa-ejecucion/SKILL.md), [desarrollo y lineamientos](../../faro/faro-req-desarrollo/SKILL.md), [lineamientos Laravel](../../faro/faro-req-desarrollo/references/lineamientos-laravel.md), [entrega](../../faro/faro-entrega/SKILL.md).

### Instalación y actualización: dos contratos distintos

El bootstrap primero instala/verifica **todo** el árbol FARO. Después procesa el catálogo Laravel: en Hermes instala las entradas directas con el instalador oficial, y para `repository_skill_tree` obtiene el repositorio en staging, enumera `<path>/**/<entrypoint>`, inspecciona cada entrada e instala sus URLs directas; no ejecuta scripts del repositorio. Audita cada instalación. El procedimiento de árbol no equivale sólo a un alias para las tres skills destacadas en la tabla: el bootstrap prescribe enumerar las entradas reales bajo `skills/`.

Para refrescar auxiliares Laravel: comprobar estado, exigir autorización explícita de actualización y auditar después. No `--force`: una skill bloqueada se informa sin eludir el scanner. En runtime no Hermes, el bootstrap prescribe reportar indisponibilidad en vez de copiar el repositorio a mano.

El catálogo Laravel usa `branch: main` y fuentes mutables; **no** ofrece el pin inmutable ni hashes de archivos/licencia que exige el [catálogo de incidentes](../../faro/references/incident-external-skills.json). No presentar ambos contratos como equivalentes. En incidentes prevalecen confirmación explícita de instalación/reemplazo, directorio completo, revisión fijada, hashes, licencia y auditoría; una etapa bloqueada no invalida por sí sola una instalación core FARO verificada.

**Fuentes:** [bootstrap: pasos de capacidades externas](../../bootstrap/SKILL.md), [catálogo Laravel](../../faro/references/laravel-external-skills.json), [contrato externo de incidentes](../../faro/faro-incidentes/references/capacidades-externas.md).

## Límites visibles en las fuentes

- `jira-rest-v3` se referencia pero no se distribuye; no hay implementación local que permita documentar o demostrar sus llamadas efectivas.
- `plane-mcp-server` tampoco se distribuye ni fue auditado aquí; el cierre y la migración usan la API REST de Plane directamente.
- La capability Azure DevOps documenta llamadas REST y construcción de autenticación, pero leer la guía no demuestra conectividad, credenciales, permisos ni que un ejemplo haya sido ejecutado contra el proyecto configurado.
- Defaults y payloads ilustrativos Azure DevOps no anulan el requisito expreso de autorización independiente de campos. Se conserva esa puerta, no se presenta el ejemplo como permiso.
- El router fija algunos callers Laravel, pero para Nightwatch/starter kit/Cloud remite a la fase aplicable: no hay una ruta nueva con permisos propios. El catálogo Laravel mutable y el de incidentes pinned tienen deliberadamente garantías distintas.
- Checks del paquete o de contratos Markdown no prueban conexión real, publicación remota, deploy, disponibilidad externa ni ejecución correcta por un agente. Los diagramas no acreditan renderizado Mermaid validado.

**Fuentes:** [inventario](../../manifest.json), [capability Azure DevOps](../../faro/azure-devops-rest-v7/SKILL.md), [adaptador Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md), [router](../../faro/SKILL.md), [bootstrap](../../bootstrap/SKILL.md), [pruebas offline de versionado](../../tests/test_delivery_versioning.py).
