# Levantamiento desde código existente

Convierte comportamiento que sólo existe en el producto —código, configuración, contenido o datos— en hallazgos que una persona autorizada dictamina. Sólo lo dictaminado como regla llega al DF.

## Cuándo aplicarlo

- El pedido es documentar cómo funciona hoy un módulo o proceso existente, o reconstruir sus reglas.
- Una solicitud de cambio toca comportamiento vigente que ningún DF describe. Levantar sólo la capacidad afectada, no el módulo completo.

No aplicarlo a un producto nuevo, a comportamiento que un DF vigente ya describe ni a un síntoma con causa desconocida, que corresponde a `faro-incidentes`. Leer código para levantar comportamiento no autoriza a modificarlo.

## Regla central

Escribir «el sistema hace X», nunca «la regla es X». El código hace lo mismo si fue una decisión, un defecto o un accidente. Un comentario, un nombre o una prueba que explica el motivo es evidencia, no autoridad. No escribir un hallazgo sobre algo que no se leyó.

## Procedimiento

1. **Cortar por capacidad del producto**, no por carpeta ni por capa: «aplicar un cupón al pagar», no «la carpeta Services». Una capacidad por unidad; al terminarla, presentar los hallazgos y esperar el dictamen antes de seguir con otra, salvo autorización expresa para encadenarlas.
2. **Seguir el comportamiento completo**: entrada, validación, persistencia, integraciones, procesos y tareas programadas. Registrar dónde se dejó de seguir.
3. **Escribir un hallazgo por comportamiento** en la sección «Hallazgos desde código» de la investigación interna, con ID `HC-NNN` estable dentro del DF y no reutilizable:
   - **Comportamiento:** qué hace el sistema, en lenguaje de negocio.
   - **Dónde se ve:** archivo, símbolo y revisión, con precisión suficiente para comprobarlo.
   - **Cuándo ocurre:** condición o momento.
   - **Qué lo declara:** documento, comentario o prueba que lo menciona y si coincide con el código; si nada lo declara, decir qué se buscó.
   - **Dictamen:** `PENDIENTE`.
   Un número, límite o plazo sin explicación es un hallazgo. No copiar secretos ni datos personales: indicar sólo su ubicación.
4. **Cerrar la unidad informando también el silencio:** zonas leídas sin decisiones encontradas, zonas no revisadas y lo que no se pudo determinar, con qué lo resolvería.
5. **Pedir el dictamen** con el ID y las opciones: ¿regla, defecto o accidente? Registrar persona, fecha y evidencia de la respuesta. El silencio no dictamina.

## Efecto del dictamen

| Dictamen | Efecto |
| --- | --- |
| `REGLA` | Entra al DF como RN, redactada en lenguaje de negocio, y pasa a `CONFIRMADA` con el dictamen como fuente. Su origen en la investigación interna es `HC-NNN`. |
| `DEFECTO` | No entra al DF como regla. Registrar el comportamiento esperado que indicó la persona y ofrecer `faro-req-ingenieria` para formalizar un BUG; el dictamen no autoriza crearlo ni corregirlo. |
| `ACCIDENTE` | No entra al DF. Queda registrado para que nadie lo vuelva a levantar como regla. |
| `PENDIENTE` | Sigue `OBSERVADA`. Nunca pasa a regla por defecto. Si afecta el alcance del DF, abrir un PD. |

Documentar una regla que ya está vigente no es un cambio de producto y no exige RM. Si la persona quiere que el sistema se comporte de otra manera, es una solicitud de cambio y sigue su ruta.

## Origen de cada regla

Cada RN del DF tiene una fila en la tabla «Origen de las reglas» de la investigación interna. Orígenes válidos: `PERSONA` (alguien autorizado la indicó), `DOCUMENTO` (una fuente con autoridad la establece), `HC-NNN` (levantada del producto y dictaminada `REGLA`) o el expediente que la incorporó (`RM-NNNN`, `BUG-NNNN`). El DF entregable no muestra el origen. Un DF anterior sin esta tabla sigue siendo válido: completarla al modificar sus reglas, sin reconstruir orígenes que no consten.

## Completo cuando

- La persona puede dictaminar cada comportamiento sólo con lo escrito.
- Cada hallazgo tiene sus campos y una ubicación comprobable.
- Zonas sin decisiones, no revisadas e indeterminadas están enumeradas.
- Ninguna RN del DF proviene de un hallazgo sin dictamen `REGLA`.

## Fuente

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, fuentes `nzt-software/method/skills/nzt/discovery/references/reverse.md` y `write-spec.md`. Se adapta al contrato FARO (DF, investigación interna, RN, PD y rutas propias); no se copian `spec.md`, routers, rutas `Plan/` ni autorizaciones de NZT. No se requiere instalar NZT.
