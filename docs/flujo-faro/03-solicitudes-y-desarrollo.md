# Solicitudes, definición y desarrollo

[Índice de la guía](README.md) · [Inicio y diagnóstico](01-inicio-y-doctor.md) · [Arquitectura y decisiones](02-arquitectura-y-decisiones.md) · [Incidentes](04-incidentes.md) · [Integraciones y entrega](05-integraciones-y-entrega.md)

Esta rama explica cómo el agente, guiado por FARO, distingue una consulta de una solicitud, conserva su evidencia y entrega el trabajo a la especialidad correcta. **Los diagramas no representan un programa que invoca funciones automáticamente ni una autorización para ejecutar todas las fases.** `faro` selecciona una sola especialista FARO por petición; una especialista puede ordenar el siguiente handoff y el usuario puede cambiar de fase. Cada transición conserva sus propios permisos y gates.

## 1. Entrada: primero estado, después intención y evidencia

Antes del árbol, el router fija el root coordinador, lee contrato, perfil, índice, estado y workflow si existe, comprueba versiones y valida su continuidad antes de seguir `nextRoute`. Contrato inválido, ruta desconocida o suite incoherente se derivan a `faro-doctor`, sin reparación silenciosa. En `disabled` se detiene FARO; en `new` o `initializing` se continúa preparación/arquitectura o integración requerida, **sin intake SOL/RM/BUG/TEC/INC**. Este capítulo parte de `available`.

```mermaid
flowchart TD
    entrada["Pedido en workspace available"] --> consulta{"¿Sólo consulta sin cambiar artefactos?"}
    consulta -->|"Sí"| respuesta["Responder desde contrato y evidencia; sin flujo artificial"]
    consulta -->|"No"| investigar{"¿Registrar o investigar síntoma o causa desconocida?"}
    investigar -->|"Sí"| inc["faro-incidentes: prioridad; no anticipar BUG ni RM"]
    investigar -->|"No"| documental{"¿Investigar o mantener un DF sin cambio solicitado?"}
    documental -->|"Sí"| perfil_doc{"¿DF HABILITADA?"}
    perfil_doc -->|"Sí"| df_solo["faro-documentacion-funcional; no RM por defecto"]
    perfil_doc -->|"No"| ruta_normal["Seguir ruteo normal; no forzar DF"]
    documental -->|"No"| clase{"¿Qué cambia o restaura?"}
    clase -->|"Cambio funcional o mixto"| df_gate{"¿DF HABILITADA?"}
    clase -->|"Restauración de esperado"| esperado{"¿Esperado sustentado y corrección autorizada?"}
    clase -->|"Mantenimiento técnico"| tec_gate{"¿Preserva contrato observable con evidencia?"}
    esperado -->|"Sí, sin plan"| tecnico["faro-req-analisis-tecnico: BUG o TEC documentado"]
    esperado -->|"Falta definición funcional"| df_gate
    esperado -->|"Falta permiso de corrección"| permiso["Pedir autorización exacta; no implementar"]
    tec_gate -->|"Sí, alcance autorizado"| tecnico
    tec_gate -->|"No; hay parte funcional"| df_gate
    df_gate -->|"HABILITADA"| df["Identificar DF e impacto mínimo"]
    df_gate -->|"DESHABILITADA"| ingenieria["faro-req-ingenieria"]
    df -->|"Solicitud de cambio"| ingenieria
```

El orden es significativo: «investiga este error» va primero a incidentes aunque falte esperado y el perfil tenga DF habilitada. La falta de esperado en esa investigación es un pendiente, **no obliga por sí sola a crear RM**. En cambio, una solicitud de formalizar/corregir comportamiento sin definición suficiente vuelve a ingeniería o DF según perfil. No se impone INC a un BUG ya confirmado ni a cada fallo de QA contra CA conocidos.

| Clasificación | Evidencia que la distingue | Ruta y límite |
| --- | --- | --- |
| Consulta | Pregunta explicativa o de estado sin cambio documental/productivo | Respuesta desde el contrato; no reservar IDs ni crear workflow artificial. |
| RM | Alta, modificación o eliminación de comportamiento, datos, permisos, integración o interfaz | DF previo si está habilitada; luego ingeniería. No disfrazar una regla nueva como corrección. |
| BUG | Actual observado contradice esperado documentado con fuente; reproducción, entorno y evidencia identificados | Análisis técnico para registrar/planificar corrección autorizada. Conservar INC como fuente si existe, sin duplicar su investigación. |
| TEC | Objetivo técnico y evidencia de preservación del contrato observable | Registro de mantenimiento y análisis técnico. Si aparece cambio funcional, abrir la ruta de RM; TEC no concede permiso operativo. |
| Mixto | Parte funcional más restauración o mantenimiento | Identificar cada alcance y su trazabilidad; la parte funcional pasa por ingeniería. No omitirla dentro de TEC. El contrato no impone una partición universal en documentos separados. |
| INC | Síntoma reportado, investigación de causa, problema de proveedor o continuidad/cierre de incidente | [Rama de incidentes](04-incidentes.md). Investigar no autoriza corregir; cerrar investigación, recuperar impacto y corregir software son cosas distintas. |

**Fuentes:** [Router](../../faro/SKILL.md), [casos de ruteo](../../faro/references/routing-cases.md), [contrato de requerimientos](../../faro/faro-req-ingenieria/references/process-contract.md), [ingeniería](../../faro/faro-req-ingenieria/SKILL.md), [incidentes](../../faro/faro-incidentes/SKILL.md).

### ¿Funcionalidad nueva, cambio o módulo?

Cuando la persona dice feature, funcionalidad o módulo, o el pedido parece agregar algo que el producto no hace, FARO busca primero si ya existe. Si la evidencia alcanza, dice qué clase es y sigue; si hay duda, pregunta antes de reservar un ID o escribir.

```mermaid
flowchart TD
    pedido["Pedido de feature, funcionalidad o módulo"] --> buscar["Buscar en DF, catálogo, glosario y código"]
    buscar --> clara{"¿La evidencia alcanza para clasificar?"}
    clara -->|"No"| preguntar["Preguntar con lo encontrado y las opciones"]
    preguntar --> clase_f{"¿Qué clase es?"}
    clara -->|"Sí"| clase_f
    clase_f -->|"Funcionalidad nueva"| definir["Definir alcance, reglas, casos que salen mal y conexiones"]
    clase_f -->|"Cambio"| delta["RM con el delta"]
    clase_f -->|"Módulo"| partir["Proponer la lista y definir una por vez"]
    clase_f -->|"Existe sin documentar"| levantar["Levantamiento desde código, con DF habilitada"]
    partir --> definir
    definir --> rm["Resumen acordado, propuesto y pendiente; después RM"]
```

Tanto la funcionalidad nueva como el cambio se formalizan como RM. La definición vive en el RM y llega al DF al cerrarlo validado.

**Fuente:** [funcionalidad, módulo o cambio](../../faro/references/definicion-funcionalidad.md).

## 2. Preguntar decisiones, no lo que ya puede observarse

Antes de redactar o formular preguntas funcionales, leer índice, perfil, catálogo, documentos y fuentes pertinentes; inspeccionar repositorios aplicables, arquitectura, rutas/contratos, pantallas y pruebas indexadas. Buscar términos del dominio en cada repositorio disponible y registrar fuentes inaccesibles. La observación técnica no reemplaza la decisión de negocio.

| Ya observable: inspeccionar y citar | Falta no deducible: preguntar o registrar PD |
| --- | --- |
| Perfil DF y seguimiento, IDs, versiones, catálogo y reservas | Configuración pendiente o contradictoria: no asumir habilitación ni proveedor. |
| Código, pruebas, pantallas y contratos existentes, con ruta/localizador/revisión | Si el comportamiento observado es la regla deseada, sus excepciones y autoridad que lo confirma. |
| Solicitud original y fuente documental/remota aportada | Actor, resultado, permisos, límites o mensajes no definidos por fuentes autorizadas. |
| Git, cambios locales, componentes y comandos en documentación/CI | Base autorizada, propiedad de cambios ajenos o cambio de foco de una unidad activa. |
| Aprobación/versiones, autorización y alcance registrados | Aprobación humana faltante, nueva versión o autorización de efectos/entorno no cubierta. |
| Disponibilidad real de herramientas y acceso a fuentes | Acceso faltante, datos y efectos de pruebas, excepción de TDD o decisión externa necesaria. |

Etiquetas de evidencia: `CONFIRMADA` con fuente localizable; `OBSERVADA` en implementación; `DERIVADA` necesariamente desde un origen explícito; `PROPUESTA` separada de lo normativo. Código, pruebas e interfaces sólo sustentan observación salvo confirmación humana/documental de la regla. Distinguir `NO DEFINIDO`, `NO REVISADO` y `NO APLICA` justificado. Un estado remoto tampoco aprueba FARO.

**Fuentes:** [documentación funcional, procedimiento y evidencia](../../faro/faro-documentacion-funcional/SKILL.md), [contrato de evidencia](../../faro/faro-req-ingenieria/references/process-contract.md), [checklist de fidelidad](../../faro/faro-req-ingenieria/references/quality-checklist.md), [análisis técnico](../../faro/faro-req-analisis-tecnico/SKILL.md).

## 3. DF habilitada: referencia vigente, investigación separada y reserva segura

Con `functional_documentation: HABILITADA`, las solicitudes funcionales pasan primero por `faro-documentacion-funcional`; con `DESHABILITADA`, siguen la ruta estándar sin fabricar un DF. Investigar/documentar un dominio puede terminar en DF sin RM: **sólo una solicitud de cambio justifica formalizar el delta**. Una consulta de estado no activa esta ruta.

| Artefacto | Función y restricciones |
| --- | --- |
| `context/requirements/project-profile.md` | Decide habilitación. No es una autorización de implementación. |
| `context/requirements/functional-documents-catalog.md` | Localiza DF y contiene `## Documentos` / `## Reservas`; no es fuente normativa. |
| `context/requirements/functional/DF-<NNN>/DF-<NNN>.md` | Nombre de un DF nuevo y único por ID, en lenguaje de negocio: propósito, alcance/exclusiones, participantes, proceso, reglas, información, casos especiales, CA y pendientes. Un DF migrado puede conservar otro basename indicado por `Documento principal` en el catálogo. |
| `context/requirements/functional/DF-<NNN>/DF-<NNN>-investigacion-interna.md` | Nombre de la nota interna opcional para un DF nuevo; como máximo una por ID, con fuentes, observaciones, hipótesis, vocabulario técnico y trazabilidad detallada. Una nota migrada conserva su basename; no es otro DF ni entregable al usuario. |

### Reserva e integridad de identificadores

1. Resolver e inventariar con el helper central todas las carpetas `functional/DF-<NNN>/`; comparar sin distinción de mayúsculas/minúsculas sólo para detectar colisiones entre ID de carpeta, archivo, `df_id` y catálogo. Esa comparación nunca acepta ni normaliza casing: todo valor y prefijo identificador debe conservar exactamente `DF` en mayúsculas, incluidas reservas y basenames históricos.
2. Comprobar un solo entregable por ID y como máximo una nota con sufijo exacto `-investigacion-interna.md`, siempre con padre.
3. Ante duplicidad, IDs incoherentes o nota huérfana: **detenerse sin crear, actualizar, consumir ni renumerar automáticamente**. Pedir decisión humana sobre quién conserva ID y quién recibe otro.
4. Tras esa decisión, actualizar conjuntamente nombre, front matter, título, catálogo, referencias cruzadas y nota interna. Sólo entonces reservar mediante entrada serializada en `Reservas`; nunca máximo+1 concurrente.
5. Crear desde las plantillas y conservar identidad estable. Si no hay DF aplicable, hacer el mínimo que identifique el alcance; el resto queda `NO DEFINIDO` o `PD`.

### Levantamiento desde código existente

Cuando el comportamiento sólo existe en el producto, el DF no se escribe leyendo código y dándolo por regla. Se trabaja una capacidad por vez: cada comportamiento queda como hallazgo `HC-NNN` en la nota interna y una persona autorizada dictamina.

```mermaid
flowchart TD
    capacidad["Elegir una capacidad del producto"] --> seguir["Seguir el comportamiento en el código"]
    seguir --> hallazgo["Registrar HC-NNN y zonas sin revisar o indeterminadas"]
    hallazgo --> dictamen{"¿Regla, defecto o accidente?"}
    dictamen -->|"REGLA"| df_rn["RN en el DF; origen HC-NNN en la nota interna"]
    dictamen -->|"DEFECTO"| bug["Registrar esperado y ofrecer formalizar un BUG"]
    dictamen -->|"ACCIDENTE"| registro["Queda registrado; no entra al DF"]
    dictamen -->|"Sin respuesta"| pendiente["Sigue OBSERVADA; nunca pasa a regla"]
```

La nota interna guarda además el origen de cada regla: `PERSONA`, `DOCUMENTO`, `HC-NNN` o el expediente que la incorporó. Documentar una regla ya vigente no exige RM.

**Fuente:** [levantamiento desde código](../../faro/faro-documentacion-funcional/references/levantamiento-desde-codigo.md).

### Baseline y relación con el cambio

- Estados DF: `DRAFT`, `PENDING_DEFINITION`, `READY_FOR_REVIEW`, `BASELINED`, `SUPERSEDED`. La skill no especifica una máquina exhaustiva de transiciones entre ellos.
- El entregable no contiene rutas de archivos, endpoints, clases, tablas, estados internos ni identificadores de fuentes; esa evidencia va a la nota interna.
- RM → DF: matriz `DF-ID#elemento → tipo de impacto → delta`, con `AGREGA`, `MODIFICA`, `ELIMINA` o `SIN_IMPACTO`.
- DF → RM: ID, versión, secciones afectadas y estado de incorporación. No duplicar el delta como comportamiento vigente.
- Un RM aprobado **no altera la baseline DF**. Tras validación funcional/técnica de esa versión, incorporar sólo elementos conformes en una nueva versión DF, actualizar historial y marcar el vínculo `INCORPORADO`.
- El DF no genera por sí solo ticket remoto: seguimiento `REQUIRED` aplica al formalizar RM, no a una investigación documental sin cambio. Al terminar, catálogo y workflow concuerdan; `nextRoute: faro-req-ingenieria` sólo si hay solicitud funcional que formalizar.

**Fuentes:** [skill DF](../../faro/faro-documentacion-funcional/SKILL.md), [plantilla entregable](../../faro/faro-documentacion-funcional/assets/functional-document.md), [plantilla de investigación interna](../../faro/faro-documentacion-funcional/assets/functional-investigation.md), [perfil](../../faro/templates/project-profile.md).

## 4. Ingeniería: del SOL a una versión aprobable, sin inventar alcance

Preservar solicitud y clasificarla. Antes de reservar, confirmar seguimiento `REQUIRED`, proveedor verificado y permiso para crear o enlazar el item remoto. Prefijos documentales: `RM-0001`, `BUG-0001`, `TEC-0001`; tareas `TASK-001`. Reservar y resolver sólo mediante el helper central, que crea una carpeta estable `context/requirements/work-items/<ID>/`; no reutilizar IDs ni asignar por máximo+1. Usar referencias completas como `RM-0001#RN-001`.

### Elegir profundidad, no burocracia

| Plantilla | Contenido disponible y criterio proporcional |
| --- | --- |
| RM-lite (`LITE`) | Solicitud/objetivo, fuentes, alcance/comportamiento, RF, CA, PD, trazabilidad y control. Útil cuando ese contenido basta para delimitar el cambio; no rebaja aprobación ni evidencia. |
| RM-standard (`STANDARD`) | Añade estructura para actores, RF/RN, RNF/restricciones, validaciones, datos, integraciones, flujo, impacto, propuestas y aprobación. |
| RM-extended | **Complemento de Standard**, no documento autónomo: añadir sólo contratos externos, estados/cálculos/compatibilidad, permisos y cortes pertinentes. No inventar payloads, estados, reglas, roles ni migraciones para completar tablas. |

Las fuentes no fijan umbrales numéricos de tamaño/riesgo para elegir nivel: elegir proporcionalmente al alcance y evidencias, sin presentar una heurística de esta guía como gate obligatorio.

| Elemento | Qué se registra | Qué no debe ocurrir |
| --- | --- | --- |
| `SOL` | Representación fiel del pedido, objetivo y alcance | Reescribirlo como solución técnica ya autorizada. |
| `SRC` | Tipo/autoridad, autor si aplica, localizador, versión/consulta y hecho sustentado | Usar memoria conversacional sin evidencia durable o tratar ticket como aprobación. |
| `OBJ`, `RF`, `RN`, `RNF`, `RES`, `ACT`, `DAT`, `INT`, `VAL` | Sólo elementos sustentados o derivados necesariamente; relacionarlos con fuente y CA | Completar por intuición reglas, actores, estados, límites, cálculos, mensajes o contratos. |
| `CA` | Resultado verificable, origen, dado/cuando/entonces y método | Agregar comportamiento nuevo dentro de un criterio. |
| `PD` | Pregunta, impacto/elementos afectados, fase, carácter bloqueante y motivo, estado, respuesta/evidencia | Bajar gravedad para avanzar o confundir propuesta con resolución. |

Un PD bloquea cuando puede cambiar resultado, datos, permisos, contratos, criterios o compatibilidad del alcance. Sus estados son `OPEN`, `RESOLVED`, `DEFERRED`; un aplazamiento no autoriza a ignorar un bloqueo vigente.

```mermaid
flowchart TD
    sol["SOL y SRC preservadas; ID reservado; plantilla proporcional"] --> calidad["Aplicar checklist real; RF y CA trazables; PD explícitos"]
    calidad --> bloqueo{"¿Hay PD bloqueantes?"}
    bloqueo -->|"Sí"| pendiente["DRAFT o PENDING_DEFINITION; resolver definición"]
    pendiente --> calidad
    bloqueo -->|"No; apto para revisión"| revision["READY_FOR_REVIEW; no es aprobación"]
    revision --> humana{"¿Evidencia humana válida de versión y alcance exactos?"}
    humana -->|"No"| espera["Esperar revisión/aprobación; no atribuirla al agente"]
    humana -->|"Sí"| aprobado["APPROVED; preservar baseline y catálogo"]
    aprobado --> tracking{"¿Seguimiento REQUIRED sincronizado?"}
    tracking -->|"Falla"| bloqueo_remoto["Bloquear flujo y registrar impedimento"]
    tracking -->|"Sí"| plan["Handoff a análisis técnico con versión y fuentes"]
    tracking -->|"OFF o no verificado"| bloqueo_remoto
```

### Gate de aprobación exacta

El checklist produce `APTO_PARA_REVISION` o `REQUIERE_DEFINICION`: **no aprueba ni valida código**. Estados RM: `DRAFT`, `PENDING_DEFINITION`, `READY_FOR_REVIEW`, `APPROVED`, `SUPERSEDED`. `READY_FOR_REVIEW` no admite PD bloqueantes. Registrar `APPROVED` exige evidencia humana de **persona autorizada, versión exacta, alcance, fecha con zona y localizador**. El agente no se atribuye esa aprobación; una nueva versión no hereda la anterior.

Actualizar catálogo y artefactos estables in-place: versión/baseline/historial dentro del documento, no nombres paralelos `vN` salvo archivado solicitado. El catálogo conserva ruta, documento principal, proveedor, key/URL y relaciones, nunca estado, prioridad, asignación o sprint. El item remoto se importa como `SRC` o se crea al materializar el expediente; cada cambio operativo se verifica mediante readback. Si falla, bloquear. Ingeniería no escribe código.

**Fuentes:** [ingeniería](../../faro/faro-req-ingenieria/SKILL.md), [contrato](../../faro/faro-req-ingenieria/references/process-contract.md), [checklist](../../faro/faro-req-ingenieria/references/quality-checklist.md), [Lite](../../faro/faro-req-ingenieria/assets/rm-lite.md), [Standard](../../faro/faro-req-ingenieria/assets/rm-standard.md), [Extended](../../faro/faro-req-ingenieria/assets/rm-extended.md).

## 5. Análisis técnico: plan verificable y decisiones separadas

Leer perfil, contrato, instrucciones, entrada/versión, autorización y Git. Inspeccionar arquitectura, entradas, modelos, contratos, dependencias y pruebas; registrar revisión y cambios locales sin pisar trabajo ajeno. Mapear RF/RN/RNF/RES a componentes reales, separando observado y propuesto; no adaptar la regla al código.

| Estado del plan | Condición y efecto |
| --- | --- |
| `PRELIMINAR` | Análisis previo a aprobación; permite documentar impacto, no implementar. |
| `BLOQUEADO` | Contrato, decisión, autorización o evidencia impiden continuar; describir hallazgo, alcance, siguiente acción y evidencia. No esconder el bloqueo cambiando la regla. |
| `LISTO_PARA_DESARROLLO` | Entrada autorizada, repositorio inspeccionado, sin negocio implícito, tareas/verificación coherentes con la misma versión, sin RFC abierto dependiente; versión y autorización coinciden para entregar a desarrollo. |

No hay una tabla de transición automática más detallada en la fuente. Una decisión funcional faltante vuelve a ingeniería, no se resuelve como decisión técnica.

### Decisiones y UX que interceptan el camino

```mermaid
flowchart TD
    analisis["Análisis de entrada y código real"] --> negocio{"¿Falta decisión funcional?"}
    negocio -->|"Sí"| req["faro-req-ingenieria; no decidir desde código"]
    negocio -->|"No"| externa{"¿Decisión costosa o precedente, acuerdo externo y dos alternativas?"}
    externa -->|"Sí"| rfc["faro-arq-rfc: open; waitingOn; pausa sólo dependencias"]
    rfc --> cierre{"¿Resultado del RFC?"}
    cierre -->|"accepted"| adr["faro-arq-adr: registrar decisión humana y enlazar RFC"]
    cierre -->|"rejected o withdrawn"| revisar["Conservar historia; revisar plan según resultado"]
    externa -->|"No"| significativa{"¿Decisión tomada costosa, restrictiva o controvertida?"}
    significativa -->|"Sí"| adr
    significativa -->|"No"| plan["Plan y tareas coherentes con entrada autorizada"]
    adr --> plan
    revisar --> analisis
    plan --> visible{"¿RF o CA afectan interfaz visible?"}
    visible -->|"Sí"| ux["faro-ux antes de modificar pantallas; no agrega reglas"]
    visible -->|"No"| listo["Comprobar gates de desarrollo"]
    ux --> listo
```

- **ADR:** decisión humana ya tomada y significativa; no exige RFC si el usuario puede decidirla aquí. No sustituye RM, aprobación, QA o autorización. Si contradice un ADR aceptado, regresar al análisis para justificar sucesor/supersesión explícita antes de editar.
- **RFC:** requiere simultáneamente costo de reversión o precedente estructural, acuerdo de personas fuera de la conversación y alternativas defendibles. Ventana fechada y posiciones con fuente; silencio no es aceptación. `open` bloquea implementación, QA como entregable y validación **dependientes**, no el trabajo independiente. Al aceptar, handoff a ADR; rechazar/retirar conserva el historial.
- **UX:** conoce RM/BUG, versión y RF/CA visibles; revisa arquitectura, catálogo y pantallas análogas. En Laravel/Blade inspecciona `/template`, `/template/components`, `resources/views/template/components` y mismo dominio, y nombra por cada elemento visible el componente de catálogo que lo resuelve o `SIN PATRÓN` con excepción justificada. Mapea navegación, jerarquía, contenido y estados de carga/vacío/error/permiso/éxito/extremos, aplicados o descartados con motivo. Lo no definido es PD hacia ingeniería. Diseño proporcional en artefacto existente; mockup sólo si se pidió. No implementa ni autoriza producto; vuelve a desarrollo cuando esté listo.

**Fuentes:** [análisis](../../faro/faro-req-analisis-tecnico/SKILL.md), [plan técnico](../../faro/faro-req-analisis-tecnico/assets/technical-plan.md), [ADR](../../faro/faro-arq-adr/SKILL.md), [RFC](../../faro/faro-arq-rfc/SKILL.md), [UX](../../faro/faro-ux/SKILL.md). Véase también [arquitectura y decisiones](02-arquitectura-y-decisiones.md).

## 6. Desarrollo: autorización por unidad, rama y selección de reglas

### Gates antes de editar

| Gate | Evidencia requerida | Si falla |
| --- | --- | --- |
| Workspace y unidad | `available`; ID, versión, alcance y autorización humana vigente; unidad identificada | No editar; registrar `waitingOn` y volver a router, ingeniería o análisis según causa. |
| Coherencia de plan/tareas | Plan `LISTO_PARA_DESARROLLO`; plan y tareas de la misma versión | Volver a análisis; no usar un plan anterior como autorización de una versión nueva. |
| Contexto técnico | `AGENTS.md`, arquitectura, instrucciones locales, Git, tarea activa, código vecino, consumidores y pruebas leídos | Obtener evidencia faltante antes de cambiar código. |
| Memoria de decisiones | Índice ADR si existe y ADR relevantes; registrar IDs revisados o ausencia del catálogo; sin RFC abierto dependiente | Contradicción con ADR aceptado → análisis/ADR sucesor. RFC dependiente → `waitingOn`. |
| Rama/base y trabajo ajeno | Inspeccionar y atribuir cambios antes de cambiar de rama; una vez resuelto el control, respetar la convención observada del repositorio o, si no existe, usar `feature/<ID>-<descripcion-kebab-case>` desde base autorizada en el mismo repositorio | Cambios ajenos o de atribución incierta → mostrar archivos y acción propuesta, registrar `waitingOn` y esperar validación humana explícita antes de continuar. |
| Reglas aplicables | Leer archivos seleccionados **antes de cada unidad**, registrar cuáles y excepciones en evidencia existente | Si falta o está vacío uno seleccionado, bloquear con su ruta, no inventar reglas. |
| Seguimiento `REQUIRED` | Inicio/unidad y estado remoto de trabajo sincronizados; actualización al permanecer abierta entre sesiones | Bloquear antes de editar si falla. |
| Interfaz | Handoff a UX antes de modificar pantallas (leer `faro-ux`, no recordarla) | Resolver catálogo/diseño o PD sin inventar comportamiento. |

Trabajar en el repositorio y directorio de código actuales. No crear clones, copias ni worktrees, cualquiera sea el motivo, tampoco porque haya otra copia activa: requieren autorización humana previa, dada en una pregunta exclusiva que nombre la operación, su destino y el motivo. Un «empezá» o la aprobación del plan no alcanzan. Si el directorio está limpio y ninguna otra sesión lo usa, la rama se crea ahí. El silencio, una autorización general de implementar o una aprobación que no contemple los cambios detectados no permiten continuar. Registrar la decisión y volver a comprobar Git antes de reanudar; nuevos cambios no contemplados requieren nueva validación. Stash, descarte, traslado o inclusión de cambios ajenos en commits también requieren permiso específico.

La convención efectiva del repositorio tiene precedencia. Sólo cuando no existe una regla observada, el fallback `feature/<ID>-<descripcion-kebab-case>` conserva el prefijo real RM, BUG o TEC; no se cambia a `feat/` ni se fuerza un patrón ajeno al proyecto.

### Selector de lineamientos, no copia de todas las reglas

| Componente evidenciado | Leer |
| --- | --- |
| Cualquier tecnología | [Comunes](../../faro/faro-req-desarrollo/references/lineamientos-comunes.md) siempre e instrucciones locales. |
| .NET/C# por arquitectura, `.csproj` y configuración SDK | Comunes + [\.NET](../../faro/faro-req-desarrollo/references/lineamientos-dotnet.md). |
| Cualquier interfaz de usuario (web, vistas del servidor, mobile) | Además, [Frontend](../../faro/faro-req-desarrollo/references/lineamientos-frontend.md), que la guía tecnológica especializa. |
| Blazor por `.razor`, arranque, servicios y renderizado real | Comunes + .NET + Frontend + [Blazor](../../faro/faro-req-desarrollo/references/lineamientos-blazor.md), sólo secciones del modo y tarea evidenciados. MVC/Razor Pages/backend .NET no lo activan por sí solos. |
| Laravel por `composer.json`, `composer.lock` y código | Comunes + [Laravel](../../faro/faro-req-desarrollo/references/lineamientos-laravel.md); con Blade o Livewire, también Frontend. No cualquier PHP. |
| Mobile por `architecture-mobile.md`, `package.json`, `app.json`/`app.config.*`, `eas.json` o carpetas `android/`/`ios/` | Comunes + Frontend + [Mobile](../../faro/faro-req-desarrollo/references/lineamientos-mobile.md), con la sección de React Native o Expo que corresponda. |
| Workspace mixto u otra tecnología | Selección por componente; para otra tecnología, comunes + instrucciones locales, indicando ausencia de guía específica. |

No seleccionar por nombre del repo ni extensión aislada. Instrucciones explícitas del repositorio y arquitectura aprobada prevalecen sobre defaults; la guía tecnológica especializa comunes. Una contradicción no resoluble regresa a análisis/definición antes de editar. El agente no modifica las guías para eludirlas ni copia sus reglas como nuevo contrato del workspace.

### Evidencia de catálogo en Blade

Revisar `/template` no alcanza si no deja rastro. Toda tarea que cree o modifique un `*.blade.php` registra en `<ID>-tareas.md` la tabla «Catálogo UI», con una fila por elemento visible:

| Elemento visible | Archivo de `/template/components` usado | Clases aplicadas |
| --- | --- | --- |
| Botón «Guardar» del formulario | `/template/components/buttons.html` | `btn btn-primary` |

- Sin esa tabla, o con filas vacías o genéricas, la tarea no puede quedar `COMPLETADO`: queda `PENDIENTE` con el motivo.
- Si ningún componente sirve, la fila dice `SIN PATRÓN` y nombra la pantalla análoga y la excepción justificada en `faro-ux`. Un proyecto sin catálogo lo registra una vez con las rutas buscadas.
- La revisión del diff comprueba que cada elemento visible tiene su fila y que las clases coinciden con el markup.

La regla vive en [lineamientos Laravel](../../faro/faro-req-desarrollo/references/lineamientos-laravel.md#evidencia-de-catálogo-en-blade), un archivo editable: si se personaliza, la actualización de la suite lo muestra como cambio local y hay que conservarlo o reaplicarlo.

#### Recordatorio opcional en Claude Code

Un hook `PreToolUse` de Claude Code puede recordar la regla en el momento de editar una vista. No forma parte del paquete ni lo instala el bootstrap: se agrega a `~/.claude/settings.json` (o a `.claude/settings.json` del proyecto) por decisión de cada persona.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r 'if (.tool_input.file_path // \"\" | endswith(\".blade.php\")) then {hookSpecificOutput:{hookEventName:\"PreToolUse\",additionalContext:\"FARO: ¿qué componente de /template estás usando? Registrá elemento visible → archivo de /template/components → clases en la tabla «Catálogo UI» de <ID>-tareas.md; sin ella la tarea no queda COMPLETADO.\"}} else empty end'"
          }
        ]
      }
    ]
  }
}
```

El hook sólo agrega contexto: no bloquea la edición ni reemplaza la tabla como evidencia.

### Ejecución y cierre de la unidad

1. Resolver el expediente por catálogo/helper, confirmar la unidad en el plan y verificar mediante readback que el item remoto permite continuar; autorización y seguimiento deben coincidir. Workflow guarda sólo ID/ruta/fase/checkpoint, no `doing` ni otro estado operativo.
2. Reutilizar implementaciones, consumidores y decisiones existentes; hacer sólo el alcance autorizado, sin renombres, dependencias o limpiezas incidentales.
3. Aplicar disciplina común de pruebas para comportamiento nuevo/corrección: **RED ejecutado por el fallo real → GREEN mínimo → REFACTOR con suite relevante en verde**. Si falta entorno o una prueba automatizada útil, registrar motivo y acordar explícitamente excepción/verificación alternativa. No omitirlo en silencio.
4. Ejecutar pruebas relevantes y checks existentes, revisar diff contra lineamientos; compilación, inspección y prueba son resultados distintos.
5. Actualizar tareas, evidencia, fuentes técnicas y workflow con resultado y `nextRoute`; una tarea con Blade sin tabla «Catálogo UI» queda `PENDIENTE`. En seguimiento requerido, publicar hitos por unidad material completada/bloqueada, no cada comando, archivo o intento.
6. Reportar cambio, comprobaciones, límites y siguiente ruta; QA de aplicación va a `faro-qa-ejecucion`. Un fallo derivado del cambio se corrige dentro de la unidad; ambigüedad funcional vuelve a ingeniería.

Desarrollo no declara conformidad funcional ni realiza commit/PR/despliegue implícitos; no usa producción sin autorización ni expone secretos.

**Fuentes:** [desarrollo](../../faro/faro-req-desarrollo/SKILL.md), [lineamientos comunes](../../faro/faro-req-desarrollo/references/lineamientos-comunes.md), [lineamientos Laravel](../../faro/faro-req-desarrollo/references/lineamientos-laravel.md), [UX](../../faro/faro-ux/SKILL.md), [tareas](../../faro/faro-req-analisis-tecnico/assets/tasks.md), [comentarios de seguimiento](../../faro/references/comment-format.md).

### Refactor completo: integración antes de marcar DONE

Análisis registra origen → destino, responsabilidad, consumidores reales y retiro previsto en plan/tareas existentes. Revisar llamadas directas y dinámicas (contenedor, eventos, jobs, rutas, reflexión y consumidores externos); una búsqueda textual vacía no prueba ausencia de uso. Obtener baseline ejecutable y pruebas de caracterización: en un refactor puro se preserva verde, sin exigir un RED artificial; para BUG o cambio funcional sigue aplicando RED/GREEN.

Desarrollo conecta todos los consumidores del alcance y retira lógica sustituida, imports y dependencias que dejó sin uso esta tarea. Una firma compatible puede delegar a la única lógica nueva; dos implementaciones temporales requieren autorización, alcance y condición de retiro explícitos. No ampliar a limpieza global ni aceptar stubs/TODO como cierre.

| Evidencia por extracción en tareas existentes | Criterio de cierre |
| --- | --- |
| Origen → destino y consumidor real actualizado | Incluye registro/inyección y llamadas indirectas verificadas. |
| Retiro o delegación justificada | No queda copia activa de la regla sustituida. |
| Entrada pública ejercitada | Ruta, acción, job o servicio real llega al destino; tests directos al método nuevo no bastan. |
| Diff final y pruebas posteriores al último cambio | Clasificar código sin uso/duplicación como confirmado, falso positivo sustentado o pendiente. |
| Revisor independiente e identificación de revisión | Otro agente o persona inspecciona fuentes y consumidores, base y dirty diff completo, incluidos archivos nuevos; resolver hallazgos y revisar el delta corregido. |

```mermaid
flowchart TD
    R0["Plan: origen, destino, consumidores y baseline"] --> R1["Extraer y conectar consumidores reales"]
    R1 --> R2["Retirar origen o delegar con compatibilidad probada"]
    R2 --> R3["Ejercitar entradas públicas y revisar diff final"]
    R3 --> R4{"Integración, equivalencia y revisión independiente acreditadas"}
    R4 -->|"No"| R5["Cierre pendiente; NO_VERIFICADO si falta evidencia"]
    R4 -->|"Fallo demostrado"| R6["NO_CONFORME; corregir dentro del alcance"]
    R4 -->|"Sí"| R7["Handoff a QA y validación según alcance autorizado"]
```

Sin revisor independiente, registrar limitación y mantener pendiente; una segunda lectura del autor no lo sustituye. Una excepción humana explícita conserva la limitación y no permite `VERIFIED` si falta integración/equivalencia. No marcar `done`/`DONE` ni presentar handoff a QA como refactor completo con código nuevo sin uso o lógica antigua activa sin justificación. Una transición autorizada sólo acredita su alcance, no retiro total.

Las capabilities externas de revisión, evidencia o código sin uso requieren verificar procedencia, nombre instalado, referencias, herramientas y auditoría. No instalar ni usar limpieza masiva por iniciativa propia. Su ausencia no elimina el control FARO; la falta de revisión independiente deja pendiente ese requisito.

**Fuente:** [cierre verificable de refactorizaciones](../../faro/references/refactoring-completion.md).

### Visuales Mermaid en los artefactos existentes

Consultar `context/glossary.md` antes de interpretar RF/RN/CA y evaluar al cierre conocimiento nuevo sustentado; definiciones no aprueban reglas ni cambian baselines. Si falta significado o hay conflicto, preguntar sólo lo dependiente. [Política transversal del glosario](../../faro/references/domain-glossary.md).

DF, RM o plan pueden incorporar visuales proporcionales cuando aclaran proceso, estados, decisiones, integración o navegación. Usar `flowchart`, `stateDiagram-v2` o `sequenceDiagram` según lo que realmente se necesita explicar. Mantenerlos dentro del artefacto existente, sin imágenes opacas ni archivos paralelos; conservar explicación textual/tablas legibles sin renderizado y trazabilidad a RF/RN/CA/PD existentes. No inventar actores, transiciones, estados o reglas para completar un dibujo. El DF mantiene lenguaje de negocio y la evidencia técnica permanece en investigación interna.

UX completa flujos de navegación o estados visibles en el mismo DF/RM, no crea mockups por defecto. Validar coherencia con texto, IDs y pendientes; comprobar cercos, sintaxis y, cuando haya visor disponible, legibilidad visual, informando qué se verificó realmente. Si no aporta claridad, declarar `No aplica`, sin diagramar por decoración. `sequenceDiagram` se reserva para interacciones necesarias al contrato funcional; el detalle técnico queda en el plan. Un parser no prueba layout ni ejecución de la aplicación. Estas reglas describen instrucciones que interpreta el agente, no generación o ejecución automática de diagramas.

**Fuentes:** [visuales funcionales](../../faro/faro-documentacion-funcional/SKILL.md), [ingeniería](../../faro/faro-req-ingenieria/SKILL.md), [UX](../../faro/faro-ux/SKILL.md).

### Desarrollo del mecanismo de versión, no entrega implícita

Si la [política por componente](02-arquitectura-y-decisiones.md#versionado-de-aplicaciones-por-componente) aprobada requiere instalar o cambiar el mecanismo, hacerlo en desarrollo con plan, tareas y autorización específica. Probar fuente única, lectores/derivados y comportamiento sin introducir otro número manual en UI. No leer ni escribir `.env`; preservar mecanismo existente hasta autorización de cambio. La actualización del valor en un mecanismo existente corresponde a una entrega autorizada, no a cada tarea, commit o push. `AUTOMATICA` no amplía alcance ni autoriza publicar o desplegar. [Referencia de aplicaciones](../../faro/references/application-versioning.md).

## 7. QA: ejecutar casos por CA, separar fallo de síntoma no clasificado

QA recibe RM/BUG/TEC y versión, incremento y tareas implementadas, más autorización de **entorno, datos y efectos materiales** (mensajes, pagos, borrados, integraciones). Lee CA/plan/tareas/arquitectura/evidencia/workflow y conoce las limitaciones de terminal, HTTP y navegador. No modifica código, aprueba RM ni sustituye pruebas de implementación.

Antes de ejecutar, definir cada caso API, UI o ambos: origen, precondiciones, datos, pasos, esperado, efectos y limpieza. El esperado no se deduce del actual. Si seguimiento es `REQUIRED`, sincronizar inicio y resultado/bloqueo; fallo de sincronización inicial bloquea antes de ejecutar.

| Estado del caso | Qué acredita o falta | Handoff |
| --- | --- | --- |
| `PENDING` | Caso pendiente; no es ejecución exitosa | Completar preparación autorizada y ejecutar. |
| `PASSED` | Ejecución real contra esperado, con evidencia por CA | Éxito del alcance → validación. API no acredita UI. |
| `FAILED` | Fallo reproducible contra CA/esperado sustentado | Crear/actualizar BUG con reproducción, impacto y evidencia; análisis técnico o desarrollo según plan/autorización. No corregir durante corrida. |
| `BLOCKED` | Causa externa concreta o autorización faltante de datos/efectos | Registrar causa y condición para reanudar. No usarlo para preparación autorizada que se omitió. |

Si aparece **un síntoma fuera de esos CA sin esperado o causa confirmados**, conservar evidencia y derivar a `faro-incidentes`; no clasificar automáticamente como BUG. Un fallo conocido contra CA no necesita INC artificial. Distinguir causa sospechada de hecho; limpiar datos aislados o registrar deuda, sanitizar evidencia y dejar cada CA con caso/estado/evidencia o limitación.

**Fuentes:** [QA](../../faro/faro-qa-ejecucion/SKILL.md), [incidentes](../../faro/faro-incidentes/SKILL.md), [contrato de requerimientos](../../faro/faro-req-ingenieria/references/process-contract.md).

### Otras modalidades de QA, de sólo lectura

A pedido explícito, QA también hace [revisión de código](../../faro/faro-qa-ejecucion/references/revision-codigo.md) buscando defectos de comportamiento, [auditoría documental](../../faro/faro-qa-ejecucion/references/auditoria-documental.md) de DF, arquitectura, glosario y ADR contra el producto, [sesiones exploratorias](../../faro/faro-qa-ejecucion/references/sesion-exploratoria.md) y [mediciones de performance](../../faro/faro-qa-ejecucion/references/performance.md). Ninguna cambia código ni acredita un CA por sí sola: cada hallazgo va como BUG, PD o INC por su ruta.

### Trayecto abreviado

Un cambio chico elegible —BUG con esperado documentado, TEC sin cambio observable o RM `LITE` con un RF, en una tarea y un componente, sin contratos, esquema, permisos ni dependencias— puede recorrer análisis, desarrollo, QA y validación con **una sola autorización** y sin detenerse entre fases. Deja los mismos artefactos y veredictos, se detiene ante cualquier fallo, PD o pérdida de elegibilidad, y entrega y cierre siguen siendo pedidos separados.

```mermaid
flowchart LR
    req["Cambio chico"] --> check{"¿Elegible?"}
    check -->|"no o duda"| full["Circuito completo"]
    check -->|"sí + autorización de la cadena"| plan["Análisis: 1 tarea"]
    plan --> dev["Desarrollo"] --> qa["QA reutiliza evidencia"] --> val["Validación por CA"]
    plan -.->|"fallo, PD o deja de ser elegible"| stop["Detener con checkpoint"]
    dev -.-> stop
    qa -.-> stop
    val --> next["Entrega y cierre: pedidos aparte"]
```

**Fuente:** [Trayecto abreviado](../../faro/references/abbreviated-track.md).

### Retro de la sesión, fuera del ciclo

[`faro-retro`](../../faro/faro-retro/SKILL.md) se ejecuta sólo cuando la persona la pide. Revisa la sesión, encuentra los momentos en que el trabajo se trabó y escribe propuestas para el proyecto y para FARO en un archivo cuya ruta elige la persona, fuera del workspace. No cambia skills, expedientes, documentos ni el gestor remoto.

### Documentos PDF, fuera del ciclo

[`faro-documentos-pdf`](../../faro/faro-documentos-pdf/SKILL.md) arma cualquier PDF que el proyecto entrega: documento técnico, funcional o de negocio, tutorial, informe o manual de marca. La persona pide el documento; el agente escribe el contenido y un generador arma siempre la misma estructura, con portada, cabecera, índice, capítulos numerados, historial de versiones, firma y pie. La marca se define una vez por workspace. Antes de guardarlo en `context/entregables/` se verifica el archivo y se mira cada página. No abre un RM ni un workflow, y generar no autoriza enviar.

**Fuente:** [Estructura y piezas](../../faro/faro-documentos-pdf/references/estructura-y-piezas.md) · [Archivos del proyecto](../../faro/references/project-files.md).

## 8. Validación: conformidad de la versión, no aceptación productiva

Validación compara entrega con entrada aprobada/autorizada, baseline, plan, tareas, código, revisión y entorno de **la misma versión**. Recorre RF/RN/RNF/RES/CA, no sólo la pantalla principal; registra cobertura incompleta y comportamientos agregados sin origen. Si el alcance cita ADR/RFC, verifica ADR aceptado enlazado y ausencia de dependencia abierta. Ejecuta sólo verificaciones pertinentes con comandos comprobados y permisos de entorno.

| Resultado por CA | Evidencia y consecuencia |
| --- | --- |
| `CONFORME` | Esperado y evidencia específica sostienen cumplimiento del criterio. |
| `NO_CONFORME` | Divergencia comprobada frente a la entrada autorizada; documentar hallazgo/acción/bloqueo y devolver a la fase adecuada. |
| `NO_VERIFICADO` | Falta de ejecución, acceso, cobertura u otra limitación explícita; no equivale a conforme ni a fallo demostrado. |

El reporte contiene control de evidencia, resultado por criterio (origen, esperado, método, observado/evidencia, estado), cobertura/implementación localizada, ejecuciones reales con entorno/salida/fecha, hallazgos, límites, totales y siguientes acciones. Usa evidencia QA si existe y distingue explícitamente su ausencia; no inventa una corrida para llenar el informe.

```mermaid
flowchart TD
    incremento["Incremento construido y versión identificada"] --> qa["QA: casos por CA y evidencia real"]
    qa --> fallo{"¿Resultado material?"}
    fallo -->|"Fallo contra esperado conocido"| bug["BUG trazable; análisis o desarrollo autorizado"]
    fallo -->|"Síntoma no clasificado fuera de CA"| inc["Incidentes; no fix implícito"]
    fallo -->|"Bloqueo externo"| espera["Causa y condición de reanudación"]
    fallo -->|"Éxito"| validar["Validación: CONFORME, NO_CONFORME o NO_VERIFICADO por CA"]
    validar --> todos{"¿Todos los CA del alcance CONFORME y sin divergencias materiales?"}
    todos -->|"No; falta definición"| definicion["Ingeniería; no redefinir esperado en validación"]
    todos -->|"No; falta plan o corrección"| corregir["Análisis o desarrollo con gates vigentes"]
    todos -->|"No; falta evidencia"| evidencia["NO_VERIFICADO; completar verificación autorizada o QA"]
    todos -->|"Sí"| verified["VERIFIED; completar matriz de impacto duradero"]
    verified --> close["faro-cierre: consolidar o justificar NO_APLICA"]
    close --> delivery{"¿Operación externa requerida y aún pendiente?"}
    delivery -->|"Sí"| ruta_entrega["faro-entrega; volver a cierre con evidencia"]
    delivery -->|"No"| done["Transición DONE + readback + manifiesto de hashes"]
```

`VERIFIED` sólo procede con **todos** los CA del alcance `CONFORME` y sin divergencias materiales. No basta `TASK DONE`, build correcto o QA parcialmente verde. Validación no modifica código de producto, no aprueba RM, no autoriza merge/despliegue y no transiciona a `DONE`. Registra la matriz de impacto duradero —producto/DF, arquitectura/ADR, operación/runbook y referencia/API/glosario— con destino o `NO_APLICA` justificado y entrega el expediente a `faro-cierre`.

**Fuentes:** [validación](../../faro/faro-req-validacion/SKILL.md), [plantilla de reporte](../../faro/faro-req-validacion/assets/validation-report.md), [contrato de estados](../../faro/faro-req-ingenieria/references/process-contract.md), [incorporación DF](../../faro/faro-documentacion-funcional/SKILL.md). Acciones de salida: [integraciones y entrega](05-integraciones-y-entrega.md).

## 9. Cierre: consolidar, comprobar y congelar

`faro-cierre` recibe un expediente no congelado con `validation_outcome: VERIFIED` para los mismos bytes del primario: `validated_primary_version` y `validated_primary_sha256` deben coincidir. Reconstruye la cobertura exacta de CA, hashea sus evidencias locales, contrasta cada promoción con la autoridad durable del perfil y una versión/baseline acreditada, y exige que las operaciones de entrega declaradas por el alcance coincidan exactamente con `<ID>-entrega.md`. Campos planos sin tablas, archivos o hashes no acreditan estos gates.

Sólo después de validar localmente solicita `DONE` al proveedor configurado. `freeze --apply` vuelve a validar antes de enviar credenciales, exige una raíz autorizada fuera del workspace (`JIRA_BASE_URL`, `AZDO_ORGANIZATION_URL` o `PLANE_BASE_URL`, que por defecto es Plane Cloud), ejecuta su propio GET HTTPS y deriva ID, tipo y estado de la respuesta raw. No acepta strings manuales de estado/readback.

Con esos gates completos genera `<ID>-cierre.json` schema 3 con fuente de reserva, referencia remota, respuesta raw codificada y su SHA-256, snapshot semántico de CA/promociones/entrega, fecha e inventario de hashes. El validador offline vuelve a derivar el readback del body conservado y reconstruye los gates desde los documentos congelados. La continuidad se limpia únicamente si `workItemRef` apunta al mismo ID. Si después el proyecto [cambia de gestor](06-cambio-de-gestor.md), el cierre sigue validándose contra el proveedor con el que se congeló. El expediente no se mueve ni se reabre; un pedido posterior crea otro RM/BUG/TEC y declara `successor_of`.

Si el cierre falla antes de la transición, conserva el estado remoto observado y el workflow con el bloqueo concreto. Si el proveedor ya confirmó `DONE` pero falla el congelado, no intenta ocultarlo ni revertirlo: conserva la continuidad, reporta la divergencia remota/local y exige reconciliación explícita. Un commit, PR, release o deploy exitoso es evidencia de entrega, no sustituto de esta ruta.

**Fuentes:** [cierre](../../faro/faro-cierre/SKILL.md), [ciclo de expedientes](../../faro/references/work-item-lifecycle.md), [entrega](../../faro/faro-entrega/SKILL.md).

## 10. Artefactos, continuidad y límites compartidos

| Artefacto/fuente de verdad | Se conserva | No sustituye |
| --- | --- | --- |
| Expediente estable en `context/requirements/work-items/<ID>/` | Definición/diagnóstico, plan, tareas, QA, validación, entrega y cierre de una RM/BUG/TEC | Estado, prioridad, asignación o cola del gestor remoto. |
| Registro BUG/TEC desde mantenimiento | Clasificación, alcance, autorización, revisión, esperado/reproducción o preservación observable; INC de origen si existe | Investigación INC ni RM cuando aparece cambio funcional. |
| `<ID>-plan-tecnico.md` | Entrada/versión/baseline/autorización, revisión, diseño observado/propuesto, compatibilidad, verificación y bloqueos | Aprobación funcional. |
| `<ID>-tareas.md` | Objetivo por TASK, origen RF/RN/CA o justificación, archivos/dependencias, inicio/terminado, verificación/evidencia/bloqueo e historial | Estado de validación de la entrega. |
| `<ID>-qa.md` | Por CA, entorno/datos/efectos, ejecución, resultado y limpieza | Conformidad de validación ni aceptación productiva. |
| Reporte de validación | Resultado por CA, cobertura, ejecuciones, hallazgos, límites y conclusión | Merge, despliegue ni cierre de impacto de un INC. |
| `<ID>-cierre.json` | Readback remoto, resolución de impacto duradero y hashes que congelan el expediente | Un nuevo cambio ni cierre automático de un INC. |
| `context/workflow.json` condicional | ID/ruta activa, fase/checkpoint, autorización, `waitingOn`, `nextRoute`, notas y fecha/esquema | Backlog, unidades terminadas, estado remoto ni contenido del expediente. |

No mezclar vocabularios: el proveedor conserva el estado operativo; definición y plan expresan madurez documental; tareas, QA y validación conservan resultados/evidencia locales. `DONE` remoto no equivale a `VERIFIED`, y `VERIFIED` no cierra sin promoción y congelamiento.

La plantilla workflow comienza sin `workItemRef`, con `phase` y `checkpoint` nulos y `authorization.status: none`. No tratar `nextRoute` como permiso de ejecución ni usar notas/checkpoint para copiar un backlog: se valida contra la suite y se comprueban gates de la fase receptora. Preservar una unidad activa ajena; un cambio de foco necesita decisión humana.

En seguimiento `REQUIRED`, usar proveedor configurado y workflow remoto verificado; el estado remoto es avance operativo, no aprobación. Cada fase sincroniza sus hitos materiales y bloquea ante fallos donde lo prescribe su skill. Comentarios concisos según formato central, no transcript ni secretos. Una aprobación RM nunca permite por sí sola operaciones externas, merge o despliegue; éstos requieren la ruta y autorización específicas de entrega.

**Fuentes:** [router e invariantes](../../faro/SKILL.md), [plantilla workflow](../../faro/templates/workflow.json), [plan](../../faro/faro-req-analisis-tecnico/assets/technical-plan.md), [tareas](../../faro/faro-req-analisis-tecnico/assets/tasks.md), [mantenimiento BUG/TEC](../../faro/faro-req-analisis-tecnico/assets/maintenance-record.md), [contrato](../../faro/faro-req-ingenieria/references/process-contract.md), [formato de seguimiento](../../faro/references/comment-format.md), [incidentes y foco activo](../../faro/faro-incidentes/SKILL.md).

## 11. Límites de granularidad

Estos puntos describen los límites de la documentación fuente; **no agregan reglas al runtime**:

- Las plantillas RM no definen umbrales cerrados para Lite/Standard/Extended. Extended es expresamente complemento a Standard.
- La skill DF exige fuentes, glosario, actores/permisos, RF/RN/RNF, restricciones, integraciones y trazabilidad/historial de baselines; su plantilla entregable es más breve y no presenta todas esas secciones ni la matriz RM explícitamente. Usar la plantilla no basta para acreditar todo el procedimiento; mantener evidencia técnica fuera del DF.
- La plantilla de mantenimiento dice volver a ingeniería si falta esperado; router/contrato/skills actuales dan prioridad a incidentes **cuando el pedido es investigar un síntoma**. Son contextos distintos: no usar aquella frase para crear RM por anticipado ni para saltar el intake de investigación.
- Los validadores comprueban estructura, identidad, referencias y hashes, pero no demuestran que la promoción documental sea semánticamente correcta ni que una persona haya aprobado el alcance.

**Fuentes:** [plantillas RM](../../faro/faro-req-ingenieria/assets/rm-extended.md), [skill DF](../../faro/faro-documentacion-funcional/SKILL.md), [asset DF](../../faro/faro-documentacion-funcional/assets/functional-document.md), [verificador DF](../../faro/faro-documentacion-funcional/scripts/verify-functional-documentation.py), [perfil](../../faro/templates/project-profile.md), [mantenimiento](../../faro/faro-req-analisis-tecnico/assets/maintenance-record.md), [router](../../faro/SKILL.md), [desarrollo](../../faro/faro-req-desarrollo/SKILL.md), [QA](../../faro/faro-qa-ejecucion/SKILL.md), [workflow](../../faro/templates/workflow.json).
