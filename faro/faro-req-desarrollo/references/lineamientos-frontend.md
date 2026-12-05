# Lineamientos de frontend

## Uso y edición

Leer este archivo junto con los lineamientos comunes cuando la tarea cree o modifique una interfaz: pantalla, página, componente, formulario o vista, cualquiera sea la tecnología (Blazor, Blade o Livewire, React, React Native, Vue u otra). La guía de la tecnología, si existe, especializa estas reglas; si no existe, estas reglas y las instrucciones locales son la base, y se informa que no hay guía específica.

El usuario puede editar estas reglas sin cambiar `SKILL.md`; el agente sólo las modifica por pedido explícito. El aspecto visual, el catálogo de componentes y los textos pertenecen a `faro-ux`; este archivo cubre el código que maneja la interfaz.

## Antes de escribir

- Pasar por `faro-ux`: revisar el sistema de diseño, el catálogo de componentes y las pantallas del mismo dominio. Reutilizar la biblioteca de componentes adoptada antes de escribir un control propio; no instalar otra.
- Nombrar el archivo como el componente. Dónde vive su código (en el mismo archivo o al lado) lo decide la convención del proyecto, nunca la cantidad de líneas.
- Mantener el orden: declaraciones, markup y luego código (entradas, estado, ciclo de vida, handlers y auxiliares privados). No reorganizar componentes existentes fuera del alcance.

## Componentes

- Entradas hacia adentro, eventos hacia afuera: todo lo que llega del padre es una entrada declarada (obligatoria cuando el framework lo permita) y todo lo que vuelve es un evento esperado. No usar estáticos ni servicios inventados para transportar un clic.
- Un componente nunca modifica una entrada recibida: el dueño del estado la cambia.
- Los elementos repetidos que pueden moverse llevan una clave estable y única entre hermanos, nunca la posición.
- Los datos que dependen de una entrada se cargan cuando esa entrada cambia, con una guarda, sin duplicar la carga en la inicialización. Una respuesta de una entrada ya reemplazada se descarta.
- Dejar un estado renderizable antes de cada espera asíncrona.
- La inicialización no produce efectos de negocio: puede ejecutarse más de una vez (prerenderizado, montaje doble en desarrollo, reconexión).
- Sin bucles de renderizado ni trabajo que bloquee el hilo de interfaz. Al desmontar, liberar suscripciones, temporizadores y recursos.
- El componente es dueño de su cancelación: la pasa por el cliente tipado y cancela al reemplazar la carga o al desmontar; antes de asignar un resultado tardío comprueba que sigue vigente.
- No compartir estado mediante estáticos ni tocar fuera del ciclo de vida previsto el DOM o la jerarquía que administra el framework.

## Comunicación con el backend

- Un cliente tipado es la única vía hacia la API, con un método por operación: el componente no construye URLs, no usa el cliente HTTP directamente ni interpreta códigos de estado.
- El cliente devuelve la forma de resultado del backend y no lanza excepciones para un fallo esperado. Mantener separados error esperado, cancelación y timeout; un timeout nunca deja la pantalla cargando indefinidamente.
- El detalle técnico se registra, nunca se muestra crudo al usuario.

## Estados y textos

- Cubrir carga, vacío, error y datos disponibles desde la primera versión, como indique el sistema de diseño. Considerar también sin conexión cuando la plataforma lo permita.
- No cambiar textos acordados: los del requerimiento se conservan, los de rutina siguen el sistema de diseño, y una promesa de negocio nueva es una pregunta.

## Reglas de negocio y seguridad

- La interfaz nunca decide ni recalcula una regla de negocio; muestra lo que resuelve el backend.
- Ocultar no es proteger: si una operación puede ejecutarse lo decide el backend.
- Toda entrada del usuario es no confiable. Respetar el escape del framework y revisar cualquier salida de contenido sin escapar.
- Nada secreto en estado o código visible para el cliente: lo que se envía al navegador o se empaqueta en una app es inspeccionable.

## Formularios

- El formulario se enlaza a un modelo de edición propio, nunca a una entidad ni a un DTO de respuesta: cada campo que agregue la API se convertiría en un campo editable.
- Una sola forma de proveer el modelo y un solo enfoque de envío por formulario.
- Cada entrada tiene una etiqueta accesible y cada campo puede mostrar su propio error.
- La interfaz valida forma (obligatorio, longitud, formato, rango) con el mecanismo adoptado, nunca reglas de negocio. El resultado de una regla de negocio llega como errores en la respuesta y se muestra tal como llegó.
- Un envío no puede ejecutarse dos veces: deshabilitar la acción mientras está en curso y restaurar la interfaz tanto ante éxito como ante error.
- En formularios renderizados en servidor sin interactividad: identificar cada formulario, inicializar el modelo sólo cuando no existe (para no pisar lo enviado) y validar en el servidor.
- Nunca desactivar la protección contra falsificación de peticiones (CSRF/antiforgery) para que un envío funcione.
- Probar envío válido, envío inválido, envío repetido y llamada fallida.

## Rendimiento

La mayoría de los componentes no lo necesita. Aplica a un componente repetido a gran escala, a un evento que se dispara muchas veces por segundo o a un cambio barato que vuelve a renderizar un árbol grande.

- Medir antes y después, con un build publicado y datos representativos. No citar un tiempo de muestra como constante.
- Usar la herramienta más barata que resuelva lo medido: pasar al hijo el identificador en lugar del objeto; evitar renderizar un subárbol cuyas entradas no cambiaron; paginar o virtualizar listas grandes según evidencia, conservando foco, tamaño y accesibilidad.
- Limitar eventos frecuentes (throttle) cerca de su origen cuando se midió el costo; aplicar debounce con cancelación a búsquedas y llamadas, sin que una respuesta vieja reemplace una más nueva.
- Tomar control manual del renderizado es el último recurso: un renderizado faltante es más difícil de encontrar que uno lento.

## Verificación

- Ejecutar build, pruebas y analizadores existentes con las herramientas del repositorio; no instalar un framework de pruebas de componentes o E2E sólo por esta guía.
- Comprobar el resultado renderizado de una pantalla nueva o un cambio visual mediante `faro-ux`, o declarar que no se pudo renderizar.
- Probar cambios de entradas, respuestas fuera de orden, cancelación y los cuatro estados cuando afecten la tarea. Registrar lo ejecutado y las limitaciones; no declarar probados navegador, dispositivo o accesibilidad sin evidencia.

## Procedencia y licencia

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado. Fuentes bajo `nzt-software/method/skills/nzt/software/references/frontend/`: `components.md`, `forms.md` y `performance.md`.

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
