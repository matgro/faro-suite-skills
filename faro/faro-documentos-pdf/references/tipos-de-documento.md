# Tipos de documento

El tipo fija el formato de página y lo que el documento debe traer. La estructura común es la de [Estructura y piezas](estructura-y-piezas.md).

| Tipo | Página | Lector | Pregunta que responde |
| --- | --- | --- | --- |
| `tecnico` | A4 vertical | Desarrollo, QA, operación, integradores | ¿Cómo está hecho y cómo se opera o se integra? |
| `funcional` | A4 vertical | Producto, análisis, QA | ¿Qué hace el sistema y con qué reglas? |
| `negocio` | A4 vertical | Dueños, clientes, quienes presentan el producto | ¿Qué me resuelve y qué puedo hacer? |
| `tutorial` | A4 vertical | Quien usa el sistema | ¿Cómo hago esta tarea paso a paso? |
| `informe` | A4 vertical | Quien decide | ¿Qué se hizo, qué resultó y qué sigue? |
| `marca` | Apaisado 16:9 | Diseño, marketing, proveedores | ¿Cómo se usa la marca? |

## `tecnico`

Capítulos habituales: panorama, arquitectura con diagrama, catálogo de piezas con su ubicación, flujos y secuencias, datos y contratos, estados y errores, operación y diagnóstico, seguridad, pendientes. Lleva código, rutas y nombres reales. Los ejemplos usan datos ficticios; una credencial de prueba va sólo si la persona lo pide y con un aviso `riesgo`.

## `funcional`

Capítulos habituales: panorama, participantes y permisos, procesos, reglas, estados con su tabla de pills, casos especiales, pendientes y fuera de alcance. Sin código ni nombres internos. Cuando es el PDF de un DF, el contenido es el del DF vigente: no agrega reglas ni presenta como vigente lo que todavía no se validó.

## `negocio`

Capítulos habituales: resumen con dónde estamos, qué hace en palabras del negocio, qué puede hacer cada persona, ejemplos concretos, qué falta. Preguntas y respuestas en lugar de especificaciones; un diagrama o una línea de tiempo por idea. No admite `<pre>` ni `<code>`: `revisar` lo rechaza.

## `tutorial`

Una tarea por documento o por capítulo. Cada capítulo: para qué sirve, qué hace falta antes, pasos con `ol.pasos-lista`, una captura por paso que cambia la pantalla y cómo se sabe que salió bien. Las capturas usan datos de demostración, llevan epígrafe y no se cortan entre páginas. Cierra con preguntas frecuentes o qué hacer si algo falla.

## `informe`

Abre con `div.cifras` y la conclusión. Sirve para un reporte de pruebas, un informe de mejoras, un diagnóstico o un avance. Capítulos habituales: resumen con números, alcance y entorno, resultados, hallazgos ordenados por gravedad con una pill cada uno, lo que no se cubrió, evidencia y próximos pasos. Un hallazgo dice qué pasa, cómo se reproduce y qué se propone.

## `marca`

Cada capítulo es una lámina que empieza en página nueva, con tapa y contratapa oscuras. Capítulos habituales: esencia, logo y sus versiones, área de respeto y tamaños mínimos, usos incorrectos, color con valores de pantalla e imprenta, tipografía, voz y tono, aplicaciones, archivos entregados y pendientes de aprobación. `data-etiqueta` lleva la palabra corta de cada lámina. Si una lámina no entra en una página, se parte en dos capítulos en lugar de achicar el contenido. `verificar` lo marca como falla.

## Elegir cuando hay duda

- Lo va a leer alguien que no programa y tiene que entender o decidir: `negocio` o `informe`.
- Tiene que hacer algo en pantalla: `tutorial`.
- Describe el comportamiento acordado: `funcional`. Describe la construcción: `tecnico`.
- Un mismo tema para dos lectores son dos documentos con la misma marca y versión.
