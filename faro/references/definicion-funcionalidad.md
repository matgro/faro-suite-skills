# Funcionalidad, módulo o cambio

Define cómo reconocer que un pedido es una funcionalidad y qué se acuerda antes de formalizarla. No crea rutas, estados ni autorizaciones: la ruta sigue saliendo de la tabla de `faro` y el pedido sigue siendo un RM.

## Cuándo aplicarla

- La persona dice feature, funcionalidad, función nueva, módulo o un equivalente.
- No usa esas palabras, pero el pedido parece agregar algo que el producto todavía no hace.

La palabra abre la clasificación, no la decide: «una feature para corregir el total» puede ser un BUG y «el módulo de pagos falla» es un síntoma. No aplicarla a consultas, incidentes, mantenimiento técnico ni a «módulo» como carpeta de código, paquete o agrupación del gestor de trabajo.

## Clasificar

Antes de preguntar, buscar en DF, catálogo de requerimientos, glosario y código si el producto ya lo hace.

| Clase | Señal | Qué sigue |
| --- | --- | --- |
| Funcionalidad nueva | El producto no hace eso hoy | Definirla con esta referencia y formalizar un RM |
| Cambio | Ya existe y se pide que se comporte distinto | RM con el delta; preguntar sólo lo que el cambio afecta |
| Módulo | Reúne varias funcionalidades que se entienden y entregan por separado | Proponer la lista de funcionalidades, acordar cuál va primero y definir una por vez |
| Existente sin documentar | Ya funciona y se pide describirlo | Con DF habilitada, [Levantamiento desde código existente](../faro-documentacion-funcional/references/levantamiento-desde-codigo.md) |

- **Si la evidencia alcanza**, decir en una línea qué clase es y por qué, y seguir. No preguntar lo que ya se ve.
- **Si hay duda**, preguntar antes de reservar un ID o escribir un artefacto. Una sola pregunta, con lo encontrado y las opciones: «Encontré que hoy se puede inscribir, pero sin adjuntar documentos. ¿Esto es una funcionalidad nueva, un cambio de la inscripción actual o un módulo con varias partes?». La respuesta de la persona decide; el silencio no.

Para un módulo, las funcionalidades no elegidas quedan nombradas como fuera de este alcance. No crear RM, DF ni items remotos para ellas sin pedido.

## Definir una funcionalidad nueva

Acordar, en lenguaje de negocio:

1. **Qué resuelve y para quién.**
2. **Alcance en los dos sentidos:** qué incluye y qué no, con el motivo de cada exclusión.
3. **Reglas de negocio,** cada una con quién o qué la establece.
4. **Qué pasa cuando algo sale mal,** nombrando el caso concreto: vencido, repetido, sin permiso, sin conexión.
5. **Con qué se conecta:** qué otro proceso, persona o sistema tiene que enterarse.
6. **Resultados medibles,** sólo si la persona da el número y su condición.

Preguntar sólo lo que cambia el resultado y no esté ya respondido en las fuentes, agrupado y con opciones cuando ayuden. Lo que falta queda como PD; nunca se completa con una suposición. Lo técnico que aparezca se anota para análisis técnico y no se decide acá.

Antes de pedir la aprobación, resumir en tres bloques: **acordado**, **propuesto por el agente** y **pendiente**. Lo propuesto no cuenta como acordado hasta que la persona lo confirma. Este resumen no reemplaza la aprobación de la versión exacta del RM.

## Dónde queda

- La definición vive en el RM, con el nivel que corresponda a su alcance.
- Con DF habilitada, identificar o crear antes el DF mínimo del dominio. Un DF nuevo queda `DRAFT` y sin baseline; las reglas de la funcionalidad entran al cerrar el RM validado, porque el DF no presenta comportamiento futuro como vigente.
- Con DF deshabilitada, ir directo al RM.
- Sin seguimiento `REQUIRED` verificado, la definición puede conversarse, pero no se crea el RM: aplicar la ruta de seguimiento de `faro`.

## Completo cuando

- La clase está dicha, con evidencia o con la respuesta de la persona.
- Otra persona podría escribir los criterios de aceptación sin volver a preguntar, o lo que falta está en PD.
- Al menos una regla cubre algo que sale mal, o consta por qué no puede pasar.

## Fuente

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, fuentes `nzt-software/method/skills/nzt/discovery/references/analysis.md` y `write-spec.md`. Se adapta al contrato FARO (RM, DF, PD y rutas propias); no se copian `spec.md`, `analysis.md`, rutas `Plan/` ni autorizaciones de NZT. No se requiere instalar NZT.
