# Tipos de documento

El tipo fija el formato de página y lo que el documento debe traer. La estructura común es la de [Estructura y piezas](estructura-y-piezas.md).

| Tipo | Página | Lector | Pregunta que responde |
| --- | --- | --- | --- |
| `tecnico` | A4 vertical | Desarrollo, QA, operación, integradores | ¿Cómo está hecho y cómo se opera o se integra? |
| `funcional` | A4 vertical | Producto, análisis, QA | ¿Qué hace el sistema y con qué reglas? |
| `negocio` | A4 vertical | Dueños, clientes, quienes presentan el producto | ¿Qué me resuelve y qué puedo hacer? |
| `tutorial` | A4 vertical | Quien usa el sistema | ¿Cómo hago esta tarea paso a paso? |
| `informe` | A4 vertical | Quien decide | ¿Qué se hizo, qué resultó y qué sigue? |
| `pruebas` | A4 horizontal | QA, quien acepta la entrega | ¿Qué se prueba, con qué resultado esperado y quién lo acepta? |
| `ficha` | A4 vertical, una hoja | Quien opera o atiende | ¿Qué necesito tener a mano? |
| `marca` | Apaisado 16:9 | Diseño, marketing, proveedores | ¿Cómo se usa la marca? |
| `comparacion` | Apaisado 16:9 | Quien elige | ¿Qué opciones hay y cuál conviene? |

`iniciar --tipo <tipo>` deja el esqueleto de cada uno, con sus capítulos en orden y un ejemplo de cada pieza: se reemplaza el ejemplo y se quita lo que no aplica. Las piezas de cada tipo están en [Piezas de documento](piezas-de-documento.md) y [Piezas técnicas](piezas-tecnicas.md).

Un documento A4 con muchas columnas puede ir apaisado con `"orientacion": "horizontal"` en `documento.json`. `pruebas` nace así.

## `tecnico`

Tiene dos esqueletos, según la pregunta del lector:

- **Arquitectura y operación** (`iniciar --tipo tecnico`): panorama, arquitectura, interfaces, flujos y secuencias, estados, datos y seguridad, configuración y operación, pendientes y riesgos. Es para quien mantiene el sistema.
- **Guía de integración** (`iniciar --tipo tecnico --variante integracion`): panorama, primeros pasos con ambientes y autenticación, operaciones, avisos salientes, errores, cambios por versión, pasaje a producción. Es para quien se conecta desde afuera: no describe la construcción interna.

En los dos se quitan los capítulos que no aplican. El capítulo de interfaces abre con la pieza `interfaces`; los comandos de despliegue van en `comandos` y el control del pasaje en `lista-control`. Un cambio respecto de la versión anterior se marca con un aviso `cambio`. La arquitectura, cada operación de una API, las secuencias, los estados, los datos sensibles y las tablas de catálogo, configuración, permisos, diagnóstico y pendientes se declaran como [Piezas técnicas](piezas-tecnicas.md). Lleva código, rutas y nombres reales. Los ejemplos usan datos ficticios; una credencial de prueba va sólo si la persona lo pide, con la pieza `credenciales`.

## `funcional`

Capítulos del esqueleto: panorama con la pieza `avance`, participantes y permisos con `matriz`, procesos, funcionalidades, reglas y estados, pendientes y fuera de alcance, palabras. Las funcionalidades van en piezas `funcionalidades`, una por módulo, con el estado definido en `avance`; un proceso con actor y pasos puede ir como `caso-de-uso`. Sin código ni nombres internos. Los procesos y estados se declaran como piezas `flujo`, `secuencia` y `estados`, sin `codigo` ni `detalle`. Cuando es el PDF de un DF, el contenido es el del DF vigente: no agrega reglas ni presenta como vigente lo que todavía no se validó.

## `negocio`

Capítulos del esqueleto: resumen con dónde estamos, qué puede hacer cada persona (`matriz`), ejemplos concretos, preguntas frecuentes, qué falta y qué se puede sumar (tabla `mejoras`), palabras (tabla `glosario`). Preguntas y respuestas en lugar de especificaciones; un diagrama por idea. No admite `<pre>`, `<code>` ni las piezas `endpoint`, `credenciales`, `webhook`, `interfaces` y `comandos`: `revisar` lo rechaza.

## `tutorial`

Una tarea por documento. Siempre con los mismos bloques, en este orden: `antes-de-empezar` (qué se logra, qué hace falta, cuánto lleva), pasos con `ol.pasos-lista`, una `captura` por paso que cambia la pantalla, un aviso `listo` que dice cómo se sabe que salió bien, y «Si algo falla» con la tabla `preguntas`. Las capturas usan datos de demostración, llevan epígrafe, no se cortan entre páginas y señalan con marcas numeradas en lugar de flechas dibujadas.

Cuando hay varios tutoriales del mismo producto, cada uno declara `"serie": {"nombre": "…", "numero": 3, "total": 16, "anterior": "…", "siguiente": "…"}` en `documento.json`: la portada dice qué número es y el cierre enlaza con el anterior y el que sigue. Sólo `nombre` y `numero` son obligatorios.

## `informe`

Abre con la conclusión y sus números: `div.cifras`, o `resumen-pruebas` cuando es un reporte de pruebas, que cuenta los casos solo. Sirve para un reporte de pruebas, un informe de mejoras, un diagnóstico o un avance. Capítulos del esqueleto: resumen con alcance y entorno (tabla `datos`), resultados (`casos-de-prueba`), hallazgos (tabla `hallazgos`, de mayor a menor gravedad), cambios por versión (tabla `versiones`) y próximos pasos (tabla `proximos-pasos`). Un hallazgo dice qué pasa, cómo se reproduce y qué se propone.

## `pruebas`

El plan que se entrega para ejecutar y aceptar, en A4 horizontal para que entren las columnas. Capítulos del esqueleto: alcance y entorno, preparación (`lista-control`), casos (`casos-de-prueba` con `"registro": true`, que deja las casillas para marcar el resultado) y aceptación (`aceptacion`, con los renglones de firma). Cuando ya se ejecutó, el resultado va en un `informe`, no en este documento.

## `ficha`

Una hoja suelta, de una o dos páginas, sin portada, índice ni historial: los datos de un ambiente, los comandos de una tarea, a quién avisar. La cabecera lleva el título, la versión y la fecha. `proposito` e `historial` no hacen falta. Si pasa de dos páginas es otro tipo de documento; `verificar` lo marca como falla.

## `marca`

Cada capítulo es una lámina que empieza en página nueva, con tapa y contratapa oscuras. Capítulos habituales: esencia, logo y sus versiones con usos incorrectos y tamaños mínimos (tabla `tamanos`), color con valores de pantalla e imprenta y proporción de uso (`colores`), combinaciones de texto y fondo con su contraste calculado (`combinaciones`), tipografía, voz y tono (`voz`), aplicaciones, archivos entregados y pendientes de aprobación. `data-etiqueta` lleva la palabra corta de cada lámina. Si una lámina no entra en una página, se parte en dos capítulos en lugar de achicar el contenido. `verificar` lo marca como falla.

## `comparacion`

Apaisado, como `marca`. Dos láminas alcanzan: qué se decide y con qué criterios, y las opciones lado a lado con la pieza `opciones`, de 2 a 4, con lo que cada una tiene a favor y en contra y una sola recomendada. Si las opciones son visuales, cada una lleva su imagen.

## Elegir cuando hay duda

- Lo va a leer alguien que no programa y tiene que entender o decidir: `negocio` o `informe`.
- Tiene que hacer algo en pantalla: `tutorial`.
- Describe el comportamiento acordado: `funcional`. Describe la construcción: `tecnico`. Explica cómo conectarse: `tecnico` con la variante `integracion`.
- Hay que probar y firmar: `pruebas`. Ya se probó y hay que contar qué pasó: `informe`.
- Hay que elegir entre alternativas: `comparacion`. Entra en una hoja y se consulta seguido: `ficha`.
- Un mismo tema para dos lectores son dos documentos con la misma marca y versión.
