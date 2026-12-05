# Lineamientos de desarrollo Laravel

## Uso y edición

Leer este archivo junto con los lineamientos comunes sólo cuando el componente a modificar sea Laravel. El usuario puede editar estas reglas sin cambiar `SKILL.md`; el agente sólo las modifica por pedido explícito.

Confirmar Laravel en `composer.json`, contrastar versiones con `composer.lock` y revisar el código del componente. No aplicar estas reglas a cualquier proyecto PHP ni asumir versiones, paquetes o comandos.

Varias APIs mencionadas dependen de la versión de PHP, Laravel o Livewire: comprobarlas en la documentación oficial de la versión resuelta en `composer.lock` antes de usarlas. Si la versión no las admite, aplicar la intención de la regla con el mecanismo disponible. No actualizar PHP, Laravel ni paquetes para habilitar una regla de esta guía.

## PHP

- Respetar `declare(strict_types=1)` si el repositorio lo usa; en archivos nuevos, seguir la convención de los archivos vecinos.
- Declarar tipos de parámetros, retornos y propiedades en código nuevo, incluidos `?Tipo` y `void`. No usar `mixed` o arrays sin forma para evitar modelar un dato; documentar la forma con PHPDoc cuando el tipo nativo no alcance.
- Usar `enum` nativos para estados y tipos cerrados cuando la versión de PHP lo permita y el repositorio no tenga otro mecanismo. Reutilizar los existentes; no duplicar valores como cadenas sueltas.
- Usar propiedades `readonly` y promoción de constructor según la convención del repositorio. Las dependencias llegan por el constructor o la inyección de Laravel, no mediante `app()` o facades dentro de lógica de dominio si la arquitectura lo separa.
- Comparar con `===` y `!==`. No suprimir errores con `@`.
- Aplicar las herramientas de formato y análisis que el proyecto declara (Pint, PHP-CS-Fixer, PHPStan o Larastan, Rector). No instalarlas ni subir su nivel sólo por esta guía; no agregar ignores o bajar el nivel para que un cambio pase.

## Estructura y responsabilidades

- Respetar la organización y las convenciones del proyecto. No introducir otra arquitectura, una capa de repositorios o un patrón de servicios si el cambio no lo necesita.
- Mantener las entradas HTTP enfocadas en recibir, validar, autorizar y delegar al flujo existente. Reutilizar los servicios, acciones u operaciones de negocio ya definidos.
- Ubicar cada regla de negocio en un único lugar del backend. No mantener versiones distintas de esa regla en controladores, modelos, formularios o plantillas.
- No convertir modelos Eloquent en contenedores de todo el negocio ni mover lógica a observers o eventos de modelo donde el flujo explícito del proyecto la haga visible.
- Registrar servicios, rutas, eventos y políticas como ya lo hace el proyecto. No depender de descubrimiento automático que el proyecto no use.

## Entradas HTTP y contratos

- Separar validación de entrada y autorización. Reutilizar Form Requests, Policies o Gates cuando sean los mecanismos adoptados por el proyecto; no instalarlos ni reorganizar todo sólo para cumplir una preferencia.
- Trabajar con los datos validados (`$request->validated()` o equivalente), nunca con todo el request.
- Autorizar el recurso concreto (Policy con el modelo, o consulta acotada al usuario o tenant), no sólo la ruta. Aplicar la autorización de recursos de los lineamientos comunes también a listados, exportaciones y relaciones.
- Respetar el contrato de respuesta y su serialización existente, incluidos API Resources si se utilizan. No agregar campos ni exponer atributos internos de modelos por comodidad; no devolver modelos crudos donde el contrato usa Resources.
- En Resources, incluir relaciones sólo si fueron cargadas (`whenLoaded` o el mecanismo adoptado), para no disparar consultas desde la serialización.
- Mantener nombres de rutas, verbos, códigos de estado y formatos de error. Un cambio de contrato requiere autorización explícita.

## Persistencia y datos

- Si el proyecto usa Eloquent, revisar relaciones, claves, casts y restricciones reales antes de cambiar modelos o consultas. No inferir el esquema únicamente a partir de un nombre.
- Filtrar y seleccionar los datos necesarios antes de materializar una consulta. Revisar accesos repetidos a relaciones y evitar N+1 con carga anticipada (`with`, `load`, `withCount`) según el caso. Si el proyecto activa la prevención de lazy loading en desarrollo, no desactivarla para que un cambio pase.
- Para saber si hay registros, usar `exists()`, no contar ni cargar filas. Para volúmenes grandes, procesar por bloques (`chunkById`, `lazyById` o `cursor` según el caso) en lugar de `get()` completo.
- Respetar el orden, los filtros y la paginación del contrato; no agregar límites arbitrarios ni cargar todo para filtrar después en memoria. Paginar con un orden determinista y un desempate único (por ejemplo, la clave primaria).
- Controlar explícitamente qué atributos se escriben. No asignar indiscriminadamente todo el contenido del request a un modelo ni usar `$guarded = []` para que una asignación masiva funcione; respetar `$fillable` o el mecanismo adoptado.
- Nunca interpolar entrada del usuario en SQL. En `DB::raw`, `whereRaw`, `orderByRaw` y similares, usar bindings; para columnas u orden elegidos por el usuario, validar contra una lista permitida.
- Para unicidad, combinar la regla de validación con un índice único en la base, alineados en tenant, normalización y borrado lógico, y excluir el propio registro al actualizar. La validación previa no reemplaza la restricción.
- Usar una transacción cuando el caso requiera atomicidad entre escrituras. Mantenerla corta y no incluir llamadas remotas dentro de ella.
- Crear migraciones sólo cuando el cambio de esquema esté autorizado. Revisar compatibilidad, tratamiento de datos y reversibilidad; ejecutar sobre un ambiente compartido o productivo requiere autorización específica.
- No modificar una migración que ya pudo ejecutarse en otro ambiente: crear una nueva. Implementar `down()` cuando el proyecto lo use, o declarar que el cambio no es reversible.

## Colas, eventos y tareas programadas

- Un job debe poder ejecutarse más de una vez sin duplicar efectos: diseñarlo idempotente o protegerlo con el mecanismo adoptado (unicidad, bloqueo o marca de procesado).
- Definir intentos, espera entre reintentos y timeout según el proyecto. No reintentar sin límite una operación que no es idempotente; registrar el fallo definitivo con el mecanismo existente.
- Despachar jobs, eventos o notificaciones que dependen de datos recién escritos después del commit de la transacción (`afterCommit` o la configuración adoptada).
- Pasar al job identificadores o modelos serializables, no datos sensibles ni objetos grandes. El job vuelve a leer y autorizar lo que necesita.
- En tareas programadas, evitar ejecuciones superpuestas o duplicadas entre servidores cuando el proyecto lo requiera (`withoutOverlapping`, `onOneServer` o equivalente).
- Un listener o un observer no oculta reglas de negocio que el flujo principal debería mostrar; si el proyecto ya los usa, respetar su alcance.

## Integraciones, configuración y errores

- Reutilizar el cliente HTTP, las colas y las políticas de reintento existentes. Definir tiempos de espera y evitar reintentos que dupliquen operaciones no idempotentes.
- Acceder a parámetros operativos mediante la configuración del proyecto. Mantener la lectura de variables de ambiente en su capa de configuración, sin dispersarla por la lógica de negocio.
- Llamar a `env()` sólo dentro de `config/`: con la configuración cacheada, `env()` fuera de esos archivos deja de devolver los valores del archivo de entorno. En el resto del código, usar `config()`.
- Respetar el manejo centralizado de errores. No convertir una excepción en una respuesta exitosa, ni devolver su detalle interno al consumidor.
- No registrar tokens, credenciales ni payloads con datos sensibles. Conservar el contexto no secreto necesario para diagnosticar la operación.

## Blade, Livewire y frontend

- Aplicar los [lineamientos de frontend](lineamientos-frontend.md) a vistas Blade y componentes Livewire; esta sección sólo agrega lo propio de Laravel.
- Antes de escribir markup, cargar `faro-ux` y revisar `/template`, `/template/components`, `resources/views/template/components` y las pantallas del mismo dominio cuando existan. Haberlos leído no alcanza: la revisión se demuestra con la tabla siguiente.
- Reutilizar componentes y convenciones visuales. No duplicar markup ni crear una nueva biblioteca de componentes para la tarea.

### Evidencia de catálogo en Blade

Toda tarea que cree o modifique un archivo `*.blade.php` registra en `<ID>-tareas.md`, dentro de esa tarea, la tabla «Catálogo UI», con una fila por cada elemento visible creado o modificado:

| Elemento visible | Archivo de `/template/components` usado | Clases aplicadas |
|---|---|---|
| Botón «Guardar» del formulario | `/template/components/buttons.html` | `btn btn-primary` |

- **Sin esa tabla, la tarea no puede quedar `COMPLETADO`:** queda `PENDIENTE` con el motivo. Tampoco alcanza una tabla con filas vacías, genéricas («según template») o sin las clases realmente aplicadas.
- El archivo es la ruta real del componente del catálogo (`/template/components` o `resources/views/template/components`) o del componente Blade de dominio reutilizado. Si ningún componente sirve, la fila dice `SIN PATRÓN`, nombra la pantalla análoga tomada como referencia y la excepción justificada en `faro-ux`.
- Si el proyecto no tiene catálogo, registrarlo una vez en la tarea con las rutas buscadas; las filas usan como origen las pantallas análogas del dominio.
- La revisión del diff comprueba que cada elemento visible del cambio tiene su fila y que las clases coinciden con el markup entregado.
- No asumir que Livewire está instalado; usarlo sólo si forma parte del componente y respetar la versión verificada.
- Mantener las reglas de negocio en el backend. Las validaciones de experiencia de usuario no sustituyen validación ni autorización del servidor.
- Respetar el mecanismo de escape de las plantillas y revisar cualquier salida de contenido sin escapar. `{!! !!}` sólo con contenido confiable o sanitizado, con el motivo visible en la revisión.
- En Livewire, las propiedades públicas viajan al navegador y pueden alterarse: validar y autorizar dentro de cada acción, no confiar en IDs recibidos por propiedades y bloquear las que no deban cambiar con el mecanismo de la versión adoptada.
- Mantener la protección CSRF en formularios y rutas web; no excluir rutas del middleware para que un envío funcione.

## Pruebas y comprobaciones

- Aplicar el ciclo TDD definido en los lineamientos comunes con PHPUnit o Pest según lo que use el repositorio; no exigir ambos ni agregar dependencias sin autorización.
- Probar la regla modificada y los casos de autorización, validación y error que pertenezcan al alcance, incluido un usuario fuera del alcance del recurso.
- Cuando el cambio afecte consultas o escrituras, cubrir su comportamiento con el esquema y el motor adecuados a la prueba; no dar por validada la persistencia con mocks solamente. Usar el aislamiento de base que ya usa la suite (`RefreshDatabase`, `DatabaseTransactions` o equivalente) y factories para los datos.
- Aislar datos y efectos externos. No enviar mensajes, ejecutar compras ni modificar datos reales durante una prueba sin autorización. Usar los fakes de Laravel (`Http::fake`, `Queue::fake`, `Mail::fake`, `Notification::fake`, `Event::fake`, `Storage::fake`) y, si la versión lo permite, impedir peticiones HTTP no simuladas.
- Comprobar también que una operación rechazada no escribió datos ni despachó jobs, correos o eventos.
- Obtener los comandos de pruebas, formato y análisis desde `composer.json`, documentación o CI. Ejecutar sólo las herramientas disponibles y registrar resultados o bloqueos.

## Procedencia

Base adaptada a las reglas de arquitectura y frontend de `faro-arq-laravel` y a los lineamientos comunes y de frontend de esta skill. La evidencia de catálogo en Blade se incorporó en 2.2.1 porque la sola indicación de revisar `/template` se podía saltear. No deriva de NZT ni presupone una versión de Laravel; las APIs nombradas se verifican en la documentación oficial de la versión del proyecto.
