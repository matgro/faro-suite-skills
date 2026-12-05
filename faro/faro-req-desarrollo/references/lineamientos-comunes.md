# Lineamientos comunes de desarrollo

## Cómo editar este archivo

Estas son las reglas de código por defecto de FARO. El usuario puede agregar, cambiar o quitar reglas aquí sin editar `SKILL.md`. El agente puede hacerlo cuando el usuario lo pida; no debe cambiar las reglas para justificar una implementación que no las cumple.

Escribir una regla concreta por viñeta, agrupada por tema. Si una regla depende de una tecnología, ubicarla en su archivo de lineamientos. No agregar secretos, rutas personales ni reglas de negocio de un proyecto particular.

Las instrucciones explícitas del repositorio y su arquitectura prevalecen sobre estos valores por defecto. Los lineamientos no autorizan cambios de alcance, contratos, aprobaciones ni acciones de entrega. Una contradicción sin resolución clara se informa antes de modificar código.

## Legibilidad y nombres

- Priorizar legibilidad y mantenibilidad sobre concisión o cantidad de líneas.
- Usar nombres que expresen la intención y el vocabulario del dominio. Respetar el idioma y las convenciones del repositorio.
- Separar condiciones de negocio, conversiones y asignaciones. Preferir bloques claros a expresiones anidadas o ternarios difíciles de seguir.
- Reutilizar constantes y enumeraciones existentes; no introducir números mágicos para estados, tipos o reglas del dominio.
- Comentar el motivo de una decisión no evidente, no repetir lo que el código ya dice.

## Archivos y orden de miembros

- Mantener un tipo principal por archivo y nombrar el archivo como el tipo, cuando el lenguaje lo permita y el repositorio no tenga otra convención.
- No nombrar una carpeta igual que un tipo que contiene (`Orders/Order`) donde las carpetas sean namespaces o módulos.
- Agrupar miembros en este orden, con cada grupo contiguo: tipos anidados, constantes y campos estáticos, campos de instancia, constructores, propiedades y métodos. Respetar el orden propio de DTOs, modelos y archivos existentes; no reordenar archivos ajenos a la tarea.

## Responsabilidades y reutilización

- Leer el código vecino y sus consumidores antes de proponer una estructura nueva. Reutilizar las abstracciones y dependencias existentes.
- Centralizar una regla de negocio repetida en un lugar que sus consumidores puedan utilizar sin romper los límites de la arquitectura.
- No extraer métodos que sólo esconden una operación simple. Extraer cuando aclara una intención, separa una responsabilidad o elimina duplicación real.
- No crear interfaces, capas, fábricas ni soluciones genéricas para un único uso sin una necesidad concreta. No imponer una arquitectura distinta a la aprobada.
- Mantener límites claros entre entrada, operación de negocio y acceso a infraestructura, según la estructura real del proyecto.

## Datos, conversiones y errores

- Validar y convertir el dato una sola vez en el lugar apropiado. Usar la conversión directa al tipo de destino y tratar los datos inválidos de forma explícita.
- No reinterpretar identificadores ni quitar ceros iniciales de cuentas, códigos o documentos que el contrato define como texto.
- Distinguir errores de entrada, rechazos de negocio y fallos técnicos. No transformar un fallo en un resultado exitoso ni ocultarlo con un valor por defecto.
- Usar el manejo de errores existente. Cuando corresponda lanzar o traducir una excepción, expresar la operación que falló y conservar la causa original.
- No capturar todo un flujo para adivinar qué conversión falló ni volver a procesar datos para inferir el origen de una excepción.
- No exponer detalles internos, credenciales ni datos personales en respuestas, logs o mensajes de error.

## Asincronía y cancelación

- Mantener la asincronía de extremo a extremo: cada llamada asíncrona se espera o la observa un responsable de sus errores. No bloquear una operación asíncrona para obtener su resultado de forma síncrona.
- Recibir y propagar la señal de cancelación cuando el llamador y la API lo permitan, incluidos acceso a datos y clientes externos. No perderla en una capa intermedia ni convertir una cancelación en un rechazo de negocio.
- No lanzar trabajo en segundo plano sin dueño: una tarea, job o promesa que sobrevive a la operación necesita un mecanismo del proyecto que registre su fallo.

## Colecciones en memoria

Aplica a colecciones ya cargadas; las consultas que ejecuta la base siguen las reglas de persistencia de cada tecnología. Usar el estilo de operaciones de colección que el repositorio ya utiliza.

- Para saber si hay algún elemento, usar la operación de existencia; contar sólo cuando se necesita el número.
- Pasar el criterio a la operación (existe alguno que cumpla, contar los que cumplen) en lugar de filtrar primero.
- Recorrer una secuencia diferida una sola vez. Si el resultado se usa más de una vez, materializarlo una vez, al final de la cadena.
- Filtrar antes de ordenar, pero nunca mover un filtro a través de una paginación o agrupación: cambia los elementos elegidos.
- No buscar dentro de un bucle: construir antes un conjunto o un mapa por clave y consultarlo.
- Elegir la operación por su intención: máximo o mínimo por clave en lugar de ordenar y tomar el primero; elemento único cuando dos serían un error; primero cuando varios son válidos.
- Usar operaciones que fallan con colecciones vacías sólo donde el vacío sea imposible; en otro caso, tratar la ausencia.
- Devolver una colección vacía en lugar de null, salvo que el contrato existente distinga ambos estados.

## Datos que cruzan un límite (DTOs)

Para DTOs nuevos sin convención previa en el repositorio; los existentes y sus contratos se respetan.

- Un DTO por operación, sin compartirlo entre operaciones: dos operaciones parecidas hoy divergen mañana. Única excepción: el envoltorio genérico de páginas (página y total, sin campos del caso).
- El nombre expresa el propósito, no la forma: `CreateOrderRequestDto`, `OrderSummaryResponseDto`, nunca `OrderDto` o `DataDto`. Respetar los sufijos que el repositorio ya use.
- Un DTO hijo se declara dentro de su padre, o en su mismo archivo cuando el lenguaje no anida tipos; no en una carpeta `Dtos` o `Shared` común.
- Un DTO contiene datos, no comportamiento. Nunca exponer una entidad o un modelo de persistencia como DTO.
- Un mapper sólo transforma datos: no consulta persistencia, no decide éxito o fallo, validaciones, errores de negocio, códigos HTTP ni qué devolver ante una ausencia. Agrupar los mappers por entidad, según la convención del repositorio.

## Autorización de recursos

- Buscar la regla del proyecto para quién, sobre qué recurso y con qué acción (propiedad, tenant, rol o permiso acordado) y el mecanismo de acceso existente. No inventar reglas de propiedad ni asumir que leer implica modificar o borrar; un permiso no definido es una pregunta para la definición funcional.
- Obtener identidad y alcance sólo del contexto confiable del servidor. Un ID en el cuerpo, la URL o un header es un dato de entrada, nunca una autorización. Estar autenticado, conocer un ID o no ver un botón no acredita permiso.
- Autorizar después de validar la entrada y antes de exponer datos o producir efectos. Cubrir también listados, conteos, exportaciones y relaciones padre-hijo; los jobs usan su identidad acordada y no constituyen un bypass.
- Rechazar según el contrato del proyecto (prohibido u ocultar existencia). Un rechazo no modifica datos ni dispara efectos.
- Probar con datos aislados un caso permitido y uno fuera de alcance (otro usuario, otro tenant) para cada acción que difiera, comprobando que el rechazo no dejó cambios.

## Dependencias

- Antes de agregar una dependencia, comprobar si el proyecto ya resuelve esa necesidad: dos librerías para lo mismo son dos convenciones.
- Evaluar si vale la pena: un problema pequeño suele ser más barato escrito que adoptado. Verificar en una fuente nombrada, no de memoria, licencia, mantenimiento, peso transitivo y compatibilidad con la versión que fija el proyecto.
- Cada dependencia nueva requiere confirmación humana explícita, presentando al menos una alternativa (otra librería o implementarlo) y el costo de cada opción. Pausar sólo el trabajo que depende de ella.
- Instalar la versión que indique la evidencia del proyecto (lockfile, manifiesto, versiones centralizadas, SDK fijado), nunca «la última» ni la de esta máquina.
- Para actualizar, leer los cambios entre versiones y ejecutar las pruebas del código que la usa; una versión mayor es su propia unidad. Reportar una vulnerabilidad conocida aunque no haya corrección.
- Para quitar, retirar primero los usos, después la dependencia y su registro. Copiar el código de una librería para no declararla requiere una decisión escrita.
- Registrar en la evidencia de la tarea qué se agregó, para qué, con qué versión y quién lo confirmó; reportar cambios del manifiesto no relacionados.

## Secretos

- Un secreto se referencia, nunca se reproduce: el valor vive en el mecanismo del proyecto (almacén de secretos, variables de ambiente, vault o CI) y todo lo demás nombra la clave.
- Nunca pedir que se pegue un secreto en el chat: indicar la clave exacta y dónde la guarda el proyecto. Si igual se entrega, usarlo sólo para ese paso y no escribirlo en ningún lugar.
- Nunca mostrar un valor en salidas, reportes, commits, evidencia de pruebas, capturas ni logs. Comprobar presencia, no contenido: «`Billing__ApiKey` está definido».
- El repositorio contiene nombres y forma, con un archivo de ejemplo de valores vacíos o ficticios. Una cadena de conexión con credenciales es un secreto.
- Leer los secretos mediante la capa de configuración en el punto de uso; no copiarlos a variables, DTOs ni contexto de logs.
- Un secreto faltante bloquea el paso con causa nombrada; nunca reemplazarlo con un valor «temporal» hardcodeado.
- Si un secreto quedó expuesto, informarlo de inmediato (clave y ubicación, nunca el valor), indicar que la rotación es lo primero porque borrar la línea no limpia el historial, y declarar lo que no se puede limpiar: historial publicado, logs enviados o capturas compartidas.

## Configuración

- Obtener valores operativos de la configuración existente: destinatarios, direcciones de servicios, límites y parámetros que deban variar por ambiente.
- No agregar un fallback hardcodeado oculto. Si una configuración obligatoria falta o es inválida, informarlo mediante el mecanismo de validación del proyecto.
- Documentar las claves nuevas y reutilizar su mecanismo de carga. No crear otro sistema de configuración ni copiar secretos a archivos de FARO.
- No confundir una constante del dominio con un parámetro operativo configurable; conservar el contrato aprobado.

## Cambios mínimos y refactorización

- Cambiar únicamente lo necesario para la tarea. No mezclar renombres, formato masivo, actualizaciones de dependencias ni limpieza ajena al alcance.
- Mantener los contratos públicos salvo cambio autorizado. Revisar consumidores antes de modificar firmas, datos serializados o comportamiento observable.
- Refactorizar en pasos pequeños, conservando comportamiento y pruebas en verde. Si el código no tiene cobertura suficiente, agregar pruebas de caracterización antes de reorganizarlo.
- Si una mejora exige ampliar el diseño o el alcance aprobado, volver al análisis técnico o a la definición funcional; no aprovechar la tarea para incorporarla.
- Una extracción termina al conectar los consumidores reales y retirar la lógica sustituida, no al crear un método en otra clase. Si se conserva una firma por compatibilidad, debe delegar a la nueva implementación; otra coexistencia requiere autorización y condición de retiro explícitas.
- Comprobar referencias directas, registros y llamadas dinámicas antes de declarar código sin uso. No eliminar sólo porque una búsqueda textual no encuentre llamadas.
- Verificar integración desde entradas reales, no sólo invocar el método nuevo en un test: las pruebas pueden pasar porque todavía se ejecuta la ruta vieja. Aplicar el control compartido de cierre de refactorizaciones y su revisión independiente antes de dar la tarea por terminada.

## Pruebas y TDD

- Para un comportamiento nuevo o una corrección, escribir primero una prueba que describa el resultado esperado desde el requerimiento autorizado.
- Ejecutarla y comprobar que falla por el comportamiento faltante o el defecto real, no por errores de preparación. Registrar comando y resultado: fase RED.
- Implementar el cambio mínimo y ejecutar la prueba hasta que pase: fase GREEN.
- Refactorizar sólo si aporta claridad y volver a ejecutar las pruebas: fase REFACTOR. Mantener la suite relevante en verde.
- Usar las herramientas y los niveles de prueba que ya existen. Probar reglas con pruebas unitarias y límites reales con las pruebas de integración que correspondan; no simular todo el sistema para obtener un resultado verde.
- Evitar pruebas acopladas a métodos privados, al orden accidental de llamadas o al formato del código. Verificar comportamiento y contratos.
- Si no hay un entorno ejecutable o un cambio no admite una prueba automatizada útil, registrar el motivo y acordar explícitamente la excepción y la verificación alternativa. No omitir TDD silenciosamente ni presentar pruebas no ejecutadas como aprobadas.
- Ejecutar las pruebas relevantes y los checks existentes de compilación, formato o análisis antes de cerrar. Distinguir sus resultados; compilar no sustituye probar.

## Comprobación antes de cerrar

- Revisar el diff: alcance, legibilidad, duplicación, contratos, configuración, dependencias confirmadas y ausencia de secretos.
- Registrar los lineamientos usados, las pruebas ejecutadas y cualquier excepción acordada en la evidencia de la tarea, sin crear otro sistema de estados.
- Informar errores pendientes o limitaciones reales. Estos lineamientos no reemplazan QA de aplicación ni validación funcional.

## Procedencia y licencia

Las secciones «Archivos y orden de miembros», «Asincronía y cancelación», «Colecciones en memoria», «Datos que cruzan un límite (DTOs)», «Autorización de recursos», «Dependencias» y «Secretos» adaptan NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado. Fuentes bajo `nzt-software/method/skills/nzt/`: `software/references/code/code.md`, `code/collections.md`, `code/dtos.md`, `backend/security.md`, `build/references/dependencies.md` y `build/references/secrets.md`.

Se adaptan reglas al contrato FARO y a las convenciones del proyecto; no se copian routers, rutas `Docs/`, `tech.md`, estados ni autorizaciones de NZT. No se requiere instalar NZT.

Aviso de la fuente adaptada:

MIT License

Copyright (c) 2026 Ezefeola

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
