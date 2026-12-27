# Piezas de documento declaradas

Las piezas que no son diagramas ni contratos técnicos: listas de control, casos de prueba, casos de uso, aceptación con firma, matrices de permisos, funcionalidades con su avance, avisos salientes, comandos, comparación de opciones, piezas del manual de marca y bloques de tutorial. Se declaran en `piezas.json` y se ubican con `<div data-pieza="identificador"></div>`, igual que las [Piezas técnicas](piezas-tecnicas.md). `revisar` rechaza claves que no existen y lo que falta.

`titulo` es opcional en todas las que lo admiten. Los textos aceptan `` `así` `` para nombres técnicos, salvo en un documento de negocio.

## Qué pieza usa cada tipo

| Tipo | Piezas habituales |
| --- | --- |
| `tecnico` | Las técnicas, más `interfaces`, `webhook`, `comandos`, `lista-control` y las tablas `riesgos` y `pendientes` |
| `funcional` | `avance`, `funcionalidades`, `matriz`, `caso-de-uso`, y las tablas `glosario`, `valores` y `pendientes` |
| `negocio` | `matriz`, y las tablas `preguntas`, `glosario`, `mejoras` y `contactos` |
| `tutorial` | `antes-de-empezar`, `captura`, y la tabla `preguntas` |
| `informe` | `resumen-pruebas`, `casos-de-prueba`, y las tablas `datos`, `hallazgos`, `versiones` y `proximos-pasos` |
| `pruebas` | `casos-de-prueba` con `registro`, `lista-control`, `aceptacion` y la tabla `datos` |
| `comparacion` | `opciones` |
| `ficha` | `comandos`, `lista-control` y las tablas `datos` y `contactos` |
| `marca` | `colores`, `combinaciones`, `voz` y la tabla `tamanos` |

Un documento de negocio no admite `endpoint`, `credenciales`, `webhook`, `interfaces` ni `comandos`.

## Control y pruebas

### `lista-control`

Controles que se recorren en orden: un pasaje a producción, una entrega, una revisión.

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `items` | Sí | Lista con `control`, y opcionales `momento` (antes, durante, después) y `esperado` |
| `registro` | No | `true` agrega la casilla «Hecho» para marcar en papel o sobre el PDF |

### `casos-de-prueba`

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `casos` | Sí | Lista con `id`, `accion` y `esperado`; opcionales `precondicion`, `resultado`, `evidencia` y `nota` |
| `registro` | No | `true` imprime cuatro casillas por caso en lugar del resultado: es el plan que se completa al probar |

`resultado` es `paso`, `fallo`, `bloqueado` o `no-ejecutado`. Los `id` no se repiten en todo el documento. Un caso que falló sin `nota` genera un aviso.

### `resumen-pruebas`

`{"tipo": "resumen-pruebas"}`. Arma las cifras contando todos los casos del documento: total, pasaron, fallaron, bloqueados y sin ejecutar. Los números no se escriben a mano. Reemplaza a `div.cifras` en un informe de pruebas.

### `aceptacion`

Cierre de un plan de pruebas o de una entrega: `texto` con lo que se acepta y `firmantes`, de 1 a 4, cada uno con `rol` y `organizacion` opcional. Imprime los renglones de nombre, cargo, fecha y firma. No lleva nombres de personas: se completan al firmar.

## Documento funcional

### `caso-de-uso`

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `id`, `titulo`, `actor` | Sí | Identificador, nombre y quién lo inicia |
| `precondicion`, `resultado` | Sí | Qué tiene que cumplirse antes y qué queda al terminar |
| `flujo` | Sí | Lista de pasos, uno por texto |
| `alternativas`, `pendiente` | No | Lista de caminos alternativos; lo que falta definir |

### `matriz`

Qué puede hacer cada participante, o cualquier cruce de filas por columnas con un valor cerrado.

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `columnas` | Sí | De 2 a 8 nombres |
| `niveles` | Sí | Lista con `valor`, `pill` y `significado`; es la leyenda, que se imprime debajo |
| `filas` | Sí | Lista con `nombre` y `valores`: un valor por columna, tomado de `niveles`, o `""` si no aplica |
| `primera` | No | Encabezado de la primera columna |

### `avance` y `funcionalidades`

`avance` define los estados una sola vez por documento: `estados` con `estado`, `pill` y `significado`, y `nota` opcional. Imprime la tabla de estados con la cantidad de filas en cada uno, contadas de todas las piezas `funcionalidades`.

`funcionalidades` lleva `filas` con `funcionalidad`, `que_hace` y `estado`; opcionales `origen` (RM, BUG o documento) y `tambien`. El `estado` tiene que existir en `avance`. Una pieza por capítulo o módulo.

## Integración y operación

### `webhook`: un aviso saliente

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `evento`, `cuando` | Sí | Nombre del aviso y qué lo dispara |
| `destino`, `autenticacion` | Sí | A dónde se envía y cómo se comprueba que es legítimo |
| `respuesta_esperada` | Sí | Qué tiene que responder quien lo recibe |
| `metodo`, `campos`, `cuerpo` | No | Método HTTP; lista con `campo`, `tipo` y `regla`; ejemplo con datos ficticios |
| `reintentos`, `notas` | No | Qué pasa si el destino no responde; aclaraciones |

Sin `reintentos` hay un aviso: es lo primero que pregunta quien integra.

### `interfaces`

`{"tipo": "interfaces"}`. Arma sola la tabla resumen de todas las piezas `endpoint` y `webhook` del documento. Va al principio del capítulo de interfaces; `revisar` avisa si hay tres operaciones o más y falta.

### `comandos`

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `donde` | Sí | En qué equipo y carpeta se ejecutan |
| `modo` | Sí | `secuencia`: se corren en orden y salen en un bloque; `referencia`: tabla de comando y para qué |
| `comandos` | Sí | Lista con `comando` y `para_que` (obligatorio en `referencia`) |
| `nota` | No | Aclaración al pie |

## Comparación de opciones

### `opciones`

De 2 a 4 opciones lado a lado. Cada una lleva `nombre`, `a_favor` y `en_contra` (listas de textos); opcionales `resumen`, `imagen` con `alt` y `recomendada`. Se recomienda una sola; si ninguna lo está hay un aviso, porque el documento existe para decidir.

## Manual de marca

### `colores`

De 1 a 6 colores, cada uno con `nombre`, `hex` (`#RRGGBB`) y `uso`; opcionales `cmyk`, `pantone` y `proporcion`. El RGB se calcula. Si se usa `proporcion`, va en todos y suma 100: se dibuja la barra de proporción. Sin `cmyk` hay un aviso para las marcas que se imprimen. `nota` es opcional.

### `combinaciones`

De 1 a 6 pares de texto sobre fondo, con `nombre`, `texto`, `fondo` y `uso`. El contraste se calcula y se imprime con su nivel: todo texto (7 o más), texto normal (4,5), sólo títulos grandes (3) o no usar para texto. Por debajo de 3 hay un aviso.

### `voz`

`pares` con `decimos` y `no_decimos`, y `porque` opcional.

## Tutorial

### `antes-de-empezar`

Abre cada tutorial: `logras` (qué va a poder hacer la persona), `necesitas` (lista) y `tiempo` opcional.

### `captura`

Una captura con marcas numeradas en lugar de flechas dibujadas sobre la imagen.

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `imagen`, `alt`, `epigrafe` | Sí | Archivo junto al documento, texto alternativo y epígrafe |
| `marcas` | No | Hasta 9, con `x` e `y` de 0 a 100 como porcentaje de la imagen, y `texto` |
| `movil` | No | `true` para una pantalla de celular |

Las marcas se numeran solas y el texto de cada una sale debajo, en el mismo orden.

## Tablas con columnas fijas

Se suman a las clases de [Piezas técnicas](piezas-tecnicas.md): `{"tipo": "tabla", "clase": "…", "filas": [...]}`.

| Clase | Columnas (claves) |
| --- | --- |
| `preguntas` | `pregunta`, `respuesta` |
| `glosario` | `palabra`, `significado` |
| `datos` | `elemento`, `detalle`: alcance, entorno, ficha de datos |
| `valores` | `valor`, `significado`: los valores permitidos de un campo |
| `versiones` | `version`, `cambio`, `detalle`: qué cambió en cada versión del producto |
| `contactos` | `para_que`, `quien`, `canal`; con roles o áreas, no con datos personales |
| `tamanos` | `version`, `pantalla`, `impreso`: tamaños mínimos del logo |
| `mejoras` | `tema`, `suma`, `falta`, `origen` (opcional); se numeran solas |
| `riesgos` | `prioridad`, `riesgo`, `impacto`, `accion` |
| `hallazgos` | `gravedad`, `hallazgo`, `reproduccion` (opcional), `propuesta`; se numeran solos |
| `proximos-pasos` | `prioridad`, `paso`, `por_que` |

`prioridad` es `alta`, `media` o `baja`; `gravedad` suma `critica`. Salen como pill y las filas van de mayor a menor: si no, `revisar` avisa.
