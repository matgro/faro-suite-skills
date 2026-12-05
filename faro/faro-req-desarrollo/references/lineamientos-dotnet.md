# Lineamientos de desarrollo .NET y C#

## Uso y edición

Leer este archivo junto con los lineamientos comunes sólo para componentes .NET/C#. El usuario puede editar estas reglas sin cambiar `SKILL.md`; el agente sólo las modifica por pedido explícito.

Estas reglas adaptan las guías del paquete NZT aportado por el usuario. Son valores por defecto, no una orden de migrar proyectos existentes: prevalecen sus instrucciones explícitas, arquitectura y convenciones establecidas. Aplicar únicamente las secciones que correspondan al componente y a la tarea.

## Plataforma y convenciones

- Confirmar `TargetFramework`, versión de C#, SDK y paquetes en los archivos reales del proyecto y su configuración. No actualizar versiones para hacer compilar un ejemplo o habilitar una preferencia de estilo.
- Reutilizar los nombres del dominio y su glosario. Para nombres nuevos sin convención previa, usar inglés; los textos visibles conservan el idioma y contenido del contrato.
- No cambiar el ORM, el patrón de endpoints, el modelo de dominio ni la estrategia de resultados dentro de una tarea que no autorice esa decisión.

## Estilo de C#

- Usar tipos explícitos en declaraciones, variables de `foreach` y resultados LINQ; no usar `var` como convención por defecto.
- Usar constructores convencionales. Para dependencias inyectadas, declarar campos `readonly` y asignarlos en el constructor; no introducir constructores primarios por defecto.
- Usar namespaces de archivo cuando la versión y las convenciones lo permitan. Un tipo por archivo y el orden de miembros siguen los lineamientos comunes.
- Declarar clases `sealed` por defecto cuando no exista un uso de herencia o un requisito del framework que lo impida. No cerrar una jerarquía existente ni impedir proxies por aplicar esta preferencia.
- Escribir los `using` necesarios en el archivo. No agregar `global using`, `using static` o alias como atajo de estilo; respetar las excepciones justificadas y las convenciones del repositorio.
- No cambiar `ImplicitUsings`, `Nullable` ni otras opciones del proyecto para imponer estas reglas. No editar código generado para que siga una preferencia manual.
- Resolver los valores nulos explícitamente. No usar el operador de supresión `!` ni desactivar advertencias para ocultar casos no tratados; no introducir nuevas advertencias de nullabilidad.
- Preferir guard clauses y retornos claros para evitar anidamientos innecesarios. Mantener condiciones, conversiones y asignaciones legibles, sin concentrarlas en expresiones complejas.
- Para tipos de datos nuevos, preferir propiedades explícitas; usar `record`, clase o `struct` según la semántica y el contrato existentes, sin convertir DTOs públicos sólo por estilo.
- Evitar reflexión escrita a mano para acceder a propiedades conocidas. Usar contratos tipados; si una integración exige reflexión, justificar la excepción antes de incorporarla.

## Extensión de clases existentes y organización de archivos

- Antes de agregar una operación, revisar la clase responsable, su interfaz, dependencias, métodos y consumidores. Reutilizar las operaciones existentes cuando resuelvan la necesidad; si falta una, incorporarla en esa clase y en su archivo actual, siguiendo sus convenciones.
- No dividir clases existentes en archivos `partial` por operación o responsabilidad, como `Repository.Queries.cs`, `Repository.Resend.cs` o `Service.Commands.cs`, salvo que esa organización ya sea una convención explícita del componente o el usuario la autorice. Reutilizar el mismo tipo mediante otro archivo parcial no cumple por sí solo la regla de cambio mínimo.
- Si la responsabilidad pertenece a un repositorio existente, agregar o modificar los métodos dentro de su archivo original y reutilizar sus dependencias. No crear repositorios paralelos, clases auxiliares o métodos de extensión sólo para ubicar el código nuevo fuera de él.
- La longitud del archivo o una preferencia de organización no justifican fragmentarlo. Si se considera necesaria una separación, proponer el motivo y el alcance antes de implementarla; no convertir una tarea funcional en una reorganización incidental.
- Esta restricción no aplica a código generado ni a archivos parciales exigidos por el framework. No consolidar divisiones preexistentes como efecto secundario: respetar el alcance autorizado y las convenciones explícitas del proyecto.

## Async, cancelación y LINQ

- Aplicar la asincronía y cancelación de los lineamientos comunes con `async`/`await` y `CancellationToken`. No bloquear con `.Result`, `.Wait()` ni `.GetAwaiter().GetResult()`.
- No usar `async void` para operaciones de aplicación; limitarlo a handlers de eventos que realmente requieran esa firma.
- Aplicar las reglas de colecciones en memoria de los lineamientos comunes con LINQ: `Any` sobre secuencias diferidas y `Count`/`Length` sobre colecciones materializadas, `MaxBy`/`MinBy`, `Single`/`First`, `DistinctBy` y `OfType` según la intención. No materializar una `IQueryable` antes de filtrar.

## Arquitectura y dominio

- En Clean Architecture, respetar las dependencias hacia el núcleo y la composición existente. No agregar proyectos, capas o carpetas vacías para reproducir una plantilla.
- En arquitectura hexagonal, mantener el núcleo independiente de los adaptadores y conectar las implementaciones mediante los contratos y la composición adoptados.
- En vertical slice, mantener juntas las piezas de una operación y no depender de detalles internos de otra slice. No convertir incidentalmente el módulo en una arquitectura por capas.
- Si existe un modelo DDD, preservar encapsulación, invariantes y límites de agregados. No abrir setters para facilitar persistencia ni introducir value objects, eventos o IDs tipados sin necesidad aprobada.
- Si el modelo es anémico, mantener las reglas en las operaciones de negocio existentes. No migrar parcialmente a un modelo rico ni duplicar una regla entre ambos estilos.
- Distinguir modelo de dominio y persistencia: DDD no obliga a usar repositorios. Si hay acceso directo, no introducir repositorios o Unit of Work sólo por plantilla; si existen, respetar sus responsabilidades y límites de guardado.

## Entradas, operaciones y errores

- Mantener Minimal APIs o Controllers según el componente. No trasladar negocio a los endpoints ni cambiar rutas, binding, cuerpos, estados HTTP o serialización sin autorización.
- El endpoint enlaza, llama y devuelve: no valida, no contiene negocio, no accede a persistencia, no mapea entidades ni elige códigos de estado. Un handler por caso de uso; un handler que elige qué caso de uso llamar es un caso de uso no escrito.
- Binding explícito: cuerpo sólo para el DTO de entrada de `POST`/`PUT`/`PATCH`, ruta para lo que identifica el recurso, query string para filtros, paginación y orden, contenedor para servicios. Un header nunca transporta autenticación.
- En endpoints nuevos, autenticación requerida por defecto en el grupo; un endpoint público lo declara a propósito. No agregar versionado de API, políticas con nombre ni roles en texto si el proyecto no los adoptó.
- Validar la entrada antes de consultar estado o producir efectos, usando el mecanismo existente. Derivar formatos, límites y mensajes del contrato, no de suposiciones del desarrollador.
- En operaciones nuevas, el orden es: validar la entrada, comprobar lo que necesita la base (unicidad, versión, dependientes), decidir, escribir y devolver. Un fallo de validación es un `Result` fallido, nunca una excepción.
- El validador no consulta la base: unicidad, existencia y permisos son del caso de uso. No inventa límites ni mensajes: los toma de la entidad o del contrato.
- Distinguir ausente, null, vacío y espacios cuando el contrato lo diga; un valor por defecto no prueba que el llamador envió el campo. Validar cada objeto anidado y cada elemento, tratando antes un padre o elemento null.
- Normalizar sólo como define el contrato, con la misma representación para validar y para lo que sigue. Nunca recortar, cambiar mayúsculas, acotar ni sustituir valores para que la validación pase.
- Un enum acepta los valores del contrato, no cualquier número que el tipo admita.
- `try/catch` dentro de un caso de uso sólo para compensar un efecto externo fuera de la transacción (y relanzar con `throw;`) o para traducir un tipo de excepción documentado de un SDK externo que el contrato responde como fallo esperado. Nunca alrededor de un guardado o consulta, nunca registrar y relanzar, nunca tragar la excepción.
- Distinguir validación de forma, invariantes de dominio y reglas dependientes de datos. Los mappers transforman datos; no consultan persistencia ni deciden negocio o respuestas HTTP.
- Reutilizar los DTOs y la estrategia de mapping apropiados al contrato. No exponer entidades ni agregar campos para simplificar la implementación.
- Si el proyecto usa `Result` o un equivalente, representar con él los fallos esperables y comprobar éxito antes de leer el payload. No instalar otro patrón de resultados ni copiar los tipos de NZT como contrato nuevo.
- El caso de uso decide el código de estado, coherente con el resto del proyecto. Cada retorno construye su propio `Result` con estado y mensaje visibles; no ocultarlos en métodos privados que devuelven un `Result`. Un único lugar traduce los `Result` a HTTP.
- Mantener la traducción a HTTP donde el proyecto la haya definido. No introducir acoplamiento a HTTP en el dominio o aplicación si su arquitectura lo prohíbe, ni cambiar los códigos de un resultado existente.
### Conflictos de datos y excepciones

Aplica a código nuevo. Si el proyecto ya clasifica errores del proveedor, respetarlo dentro de lo existente y no extenderlo a operaciones nuevas sin decisión explícita.

- Los fallos esperables se comprueban antes de escribir y se devuelven como `Result` fallido con el mensaje de la entidad: duplicado con una consulta de existencia en el alcance del índice único, concurrencia comparando la versión que envió el cliente con la almacenada, borrado con una consulta de existencia sobre los dependientes. En una actualización, la comprobación excluye el propio registro.
- La restricción de la base se mantiene: el pre-check no la reemplaza, porque dos peticiones pueden pasar la misma comprobación.
- Nada captura un error de base de datos para construir un `Result`: sin `catch` alrededor de `SaveChangesAsync`, sin catch filtrado, sin clasificadores de errores ni tipos de excepción creados para atraparlos en un lugar.
- Nunca reconocer un conflicto por `SqlException.Number`, SQLSTATE, nombres de restricciones ni texto del mensaje, salvo que el proyecto haya adoptado esa clasificación como decisión registrada.
- Lo que escapa del caso de uso termina en un único handler global (`IExceptionHandler` registrado con `AddExceptionHandler` y `UseExceptionHandler`, o el mecanismo existente): un despacho por tipo de excepción, del más específico al más general (`DbUpdateConcurrencyException` antes que `DbUpdateException`). Sin filtros de excepción ni middlewares con su propio `try/catch` adicionales.
- El handler responde con la misma forma que un `Result` fallido y el mismo estado que el pre-check de esa regla. No expone stack trace, SQL, tablas, restricciones ni el mensaje de la excepción, salvo un campo de detalle en desarrollo. Los mensajes son los acordados en el contrato.
- Cada excepción se registra una sola vez, por el handler o por el framework, nunca ambos; comprobar el comportamiento de registro de la versión de ASP.NET Core del proyecto. El handler vive con la traducción HTTP del host, nunca bajo persistencia.
- No convertir timeout o cancelación en un error de negocio.

## EF Core, sólo si el componente lo utiliza

- Mantener `DbContext` dentro de su scope. No capturarlo en un singleton, compartirlo entre operaciones concurrentes ni usarlo en tareas que sobrevivan al scope.
- Distinguir lecturas de entidades destinadas a modificación. Usar consultas sin tracking cuando corresponda, sin cambiar la configuración global incidentalmente.
- Filtrar, proyectar, ordenar y paginar en la base antes de materializar. Evitar N+1 y cargas de columnas o relaciones que la operación no necesita.
- No usar `AsEnumerable` o `ToListAsync` para ocultar una consulta que no se puede traducir. Verificar el comportamiento con el proveedor y la versión reales; parametrizar SQL manual cuando sea necesario.
- Usar una comprobación de existencia en lugar de cargar o contar todas las filas cuando sólo se necesita saber si hay alguna. Respetar el límite de persistencia adoptado al devolver consultas o resultados.
- Paginar con un orden determinista y un desempate único. Mantener tamaño, filtros, conteos y semántica de página según el contrato, sin truncamientos ocultos.
- Modificar entidades tracked sin marcar indiscriminadamente todos sus campos como modificados. Evitar `SaveChangesAsync` por fila y coordinar el guardado de una operación atómica.
- Usar una transacción explícita sólo cuando la operación lo requiera. Un guardado no protege automáticamente lecturas previas ni efectos externos; no incluir llamadas remotas en una transacción de base.
- Insertar con `Add`/`AddRange`, borrar con `Remove` y actualizar una entidad tracked cambiando sus propiedades; no usar `Update`, que marca todas las columnas. Una transacción explícita es `await using` con `CommitAsync`: el dispose sin commit revierte.
- Para unicidad, alinear comprobación y restricción con el tenant, la normalización, los nulos y el borrado lógico. Excluir el propio registro al actualizar y considerar carreras concurrentes: un pre-check no reemplaza la restricción de base.
- Los conflictos de escritura siguen la sección «Conflictos de datos y excepciones»: comprobación previa, restricción en la base y handler global por tipo. Mantener el mismo tratamiento de negocio para el conflicto comprobado.
- Usar operaciones bulk sólo si no omiten invariantes, eventos, auditoría o controles de concurrencia necesarios; considerar también el estado del tracker y las filas afectadas.
- No calcular una regla de todo un agregado sobre una colección cargada parcialmente. Obtener la información suficiente y respetar la estrategia de concurrencia de la operación.
- Revisar mappings, precisión, relaciones e índices contra el esquema y las consultas reales. Generar migraciones con el tooling del proyecto y revisar drops, renombres y tratamiento de datos; generarlas no autoriza aplicarlas a un ambiente compartido.

## Seguridad y pruebas

- Aplicar la autorización de recursos de los lineamientos comunes mediante la abstracción del usuario actual que use el proyecto; el caso de uso no lee el `HttpContext` directamente si la arquitectura lo separa. La autorización del endpoint responde quién es el llamador, no si el recurso le pertenece.
- Aplicar la disciplina de pruebas de los lineamientos comunes con el framework y runner existentes. No imponer xUnit, NUnit, MSTest, mocks, contenedores ni librerías nuevas sólo por aparecer en una guía.
- Probar comportamiento, límites y rechazos del alcance, incluida la ausencia de escrituras o efectos externos cuando una operación falla.
- Usar `TimeProvider` (y su versión falsa en pruebas) para el tiempo cuando la versión lo permita y el proyecto no tenga otra abstracción; no leer `DateTime.Now` en lógica que se prueba.
- Expresar particiones como filas de datos (`[Theory]`/`[InlineData]`, `[DataRow]`, `[TestCase]` según el framework) en lugar de pruebas copiadas.
- No mockear `DbContext`, `DbSet` ni los repositorios del proyecto. Si existe el nivel de pruebas en proceso, probar endpoints con `WebApplicationFactory<TProgram>` verificando estado y cuerpo.
- Mantener separados los proyectos de pruebas unitarias y de integración cuando el repositorio ya los separa; una librería de aserciones nueva es una dependencia y requiere confirmación.

## Logs y observabilidad

- Registrar con `ILogger` y plantillas con marcadores nombrados (`"Order {OrderId} created"`), nunca interpolación de strings en la llamada. No incluir secretos, tokens ni datos personales.
- Usar `Meter` y `ActivitySource` para métricas y trazas si el proyecto ya emite telemetría; no agregar OpenTelemetry u otro proveedor sin confirmación.
- Si el proyecto expone health checks, separar liveness y readiness según su convención; un health check nuevo no consulta dependencias costosas ni expone detalles internos.
- Verificar traducción SQL, restricciones, concurrencia o migraciones con el proveedor real en un entorno de prueba autorizado cuando sean parte del cambio. Mocks o EF InMemory no acreditan esos aspectos.
- Obtener los comandos de compilación, pruebas y análisis del repositorio o de CI. Registrar lo ejecutado y lo que quedó sin verificar; no confundir compilación con prueba de integración.

## Procedencia de la adaptación

Fuentes del ZIP `nzt-ai 3.zip`, bajo `nzt-ai/`:

- `skills/nzt/build/csharp/SKILL.md`, `csharp/dtos/SKILL.md` y `csharp/linq/SKILL.md`: estilo, nullabilidad, async, DTOs y consultas.
- `skills/nzt/build/backend/dotnet/SKILL.md` y sus guías `architecture/`, `domain/` y `persistence/`: selección por evidencia y alternativas de arquitectura.
- Sus guías `api/`, `endpoints/`, `use-cases/`, `validation/` y `results/`: entradas, operaciones y tratamiento de resultados.
- Sus guías `ef-core/`, `security/` y `testing/`: persistencia, autorización y comprobaciones.
- `skills/nzt/build/tdd/SKILL.md` y `skills/nzt/build/refactor/SKILL.md`: pruebas y preservación de comportamiento; la adopción por defecto de TDD la establece la guía común de FARO.

Actualización con NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, bajo `nzt-software/method/skills/nzt/software/references/`: `backend/errors.md`, `backend/use-cases.md`, `backend/validation.md`, `backend/results.md`, `backend/api.md`, `dotnet/exceptions.md`, `dotnet/use-cases.md`, `dotnet/ef-core-writes.md`, `dotnet/testing.md` y `dotnet/ship-observability.md`. Las reglas generales de async, colecciones, DTOs y autorización pasaron a los lineamientos comunes.

Se adaptaron las reglas, no los routers ni los contratos específicos de NZT. No hace falta instalar NZT ni conservar el ZIP para usar o editar este archivo.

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
