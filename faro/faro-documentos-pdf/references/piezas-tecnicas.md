# Piezas técnicas declaradas

Lo técnico se declara con datos y el generador lo dibuja siempre igual: una API, una secuencia, una máquina de estados, un flujo, las capas de una arquitectura, los datos sensibles y las tablas de operación. Vale para cualquier tipo de documento, salvo donde se indica. Los avisos salientes (`webhook`), el resumen de interfaces, los comandos y el resto de las piezas que no son diagramas están en [Piezas de documento](piezas-de-documento.md).

## Cómo se usa

1. Las piezas se escriben en `piezas.json`, junto a `documento.json`: un objeto por pieza, con un identificador en minúsculas y guiones y un `tipo`.
2. El contenido ubica cada una con `<div data-pieza="identificador"></div>`, vacío. Una pieza se usa una sola vez.
3. `revisar` controla cada pieza antes de generar y rechaza claves que no existen, referencias rotas, diagramas que no entran en una página y posibles secretos.

Los textos admiten `` `así` `` para nombres técnicos. `iniciar --tipo tecnico` deja un `piezas.json` con un ejemplo de cada una; `--variante integracion` deja el de una guía de integración.

## De dónde sale cada pieza

Antes de escribir una pieza, leer la fuente y anotarla en `fuentes` de `documento.json`. No se declara lo que no se leyó.

| Pieza | Se lee de |
| --- | --- |
| `endpoint` | Rutas, controladores, validaciones y pruebas; o el contrato OpenAPI si es la fuente acordada |
| `secuencia` | El recorrido real de una operación: quién llama a quién, en qué orden y qué queda guardado |
| `estados` | Los valores posibles del campo de estado y cada lugar del código que lo cambia |
| `flujo` | Las decisiones del proceso, con cada rama |
| `capas` | La estructura del código y la arquitectura vigente del workspace |
| `datos-sensibles` | El modelo de datos, la configuración y los registros que se escriben |
| Un diagrama Mermaid de un DF | Se vuelve a declarar como `secuencia`, `estados` o `flujo`; Mermaid no se imprime |

## `endpoint`: una operación de una API

| Clave | Obligatoria | Contenido |
| --- | --- | --- |
| `metodo`, `ruta` | Sí | `GET`, `POST`, `PUT`, `PATCH` o `DELETE`, y la ruta desde `/`, sin dominio |
| `uso` | Sí | Qué hace, en una o dos frases |
| `autenticacion` | Sí | Cómo se accede: `Bearer`, `Sesión`, `Ninguna` u otra |
| `campos` | No | Lista con `campo`, `en` (`ruta`, `consulta`, `encabezado` o `cuerpo`), `tipo`, `requerido` (`true` o `false`) y `regla` |
| `solicitud` | No | Ejemplo completo; la credencial va como `<token>` |
| `respuesta` | No | Ejemplo con `http` y `cuerpo` |
| `respuestas` | Sí | Lista con `http`, `significado` y, si existen, `codigo` y `accion`. Lleva al menos una 2xx y conviene declarar los errores |
| `titulo`, `notas` | No | Nombre de la operación y una aclaración |

El dominio va una sola vez, en una tabla `ambientes`. Los ejemplos usan datos ficticios.

## `secuencia`: quién llama a quién

- `titulo` y `descripcion`: obligatorios; forman el epígrafe y el texto alternativo.
- `participantes`: de 2 a 6, cada uno con `id` y `nombre`.
- `pasos`: cada uno con `de`, `a` y `texto`. El generador los numera. `tipo` es `llamada` (por defecto), `respuesta` (línea punteada: respuesta o envío asíncrono) o `destacado` (color de marca: el resultado que le llega a una persona o a otro sistema). Un paso con `de` igual a `a` es un paso interno.
- Bloques: `{"condicion": "…"}` abre, `{"sino": "…"}` separa la alternativa y `{"fin": true}` cierra. No se anidan.

Si no entra en una página, `revisar` pide partirla en dos piezas.

## `estados`: máquina de estados

- `estados`: cada uno con `id`, `nombre` y `significado`; `codigo` es el valor guardado; `tipo` es `inicio`, `normal` (por defecto), `foco` (el resultado buscado) o `final`.
- `transiciones`: cada una con `de`, `a` y `cuando`.

El generador dibuja el diagrama y debajo arma siempre dos tablas: estados y transiciones. Un `cuando` de hasta 14 caracteres va sobre la flecha; uno más largo se numera y se lee en la tabla. Una transición que vuelve a un estado anterior sale punteada. Hace falta al menos un estado `inicio`; `revisar` avisa si a un estado no llega nada o si de un `final` sale algo.

## `flujo`: proceso con decisiones

- `nodos`: cada uno con `id` y `texto`; `detalle` es el nombre técnico; `tipo` es `inicio`, `normal`, `decision`, `foco`, `final`, `externo` (otro sistema) o `datos`.
- `conexiones`: cada una con `de` y `a`; `texto` es la condición o el dato que pasa.

De 2 a 14 nodos y hasta 4 en una misma fila. Sirve también para un diagrama de componentes.

## `capas`: arquitectura

`capas` es una lista ordenada de arriba hacia abajo. Cada capa lleva `nombre`, `detalle` opcional y de 1 a 5 `piezas`, cada una con `nombre` y `detalle` opcional.

## `datos-sensibles`

`datos` es una lista con `dato`, `clase`, `donde` y `tratamiento`.

| Clase | Qué es | En el documento |
| --- | --- | --- |
| `publico` | Se puede difundir | Puede llevar ejemplo |
| `interno` | Del equipo o la organización | Puede llevar ejemplo |
| `personal` | Identifica a una persona | Sin ejemplo real; los ejemplos del documento son ficticios |
| `confidencial` | Del negocio o del cliente | Sin ejemplo |
| `secreto` | Clave, contraseña, token | Nunca se imprime |

Un documento que declara una API lleva esta pieza: `revisar` avisa si falta.

## `credenciales`: accesos que la persona pidió imprimir

Sólo cuando la persona lo pide de forma explícita y para un ambiente de prueba. Lleva `ambiente`, `autorizado_por` y `accesos`, cada uno con `nombre` y, si se imprime, `valor`; `vigencia` y `nota` son opcionales. Un acceso sin `valor` se muestra como «Se entrega por canal seguro».

- Si algún acceso lleva `valor`, `confidencialidad` de `documento.json` debe decir `Confidencial`.
- Una credencial de producción no se imprime: `revisar` lo rechaza.
- El generador agrega el aviso de confidencialidad; no se redacta a mano.

Fuera de esta pieza, `revisar` rechaza lo que parece un secreto real: claves privadas, tokens firmados y claves de servicios conocidos. Ese control no reemplaza la lectura: una contraseña común no se detecta.

## `tabla`: tablas con columnas fijas

`{"tipo": "tabla", "clase": "…", "filas": [...]}`; `titulo` es opcional.

| Clase | Columnas (claves) |
| --- | --- |
| `ambientes` | `ambiente`, `url`, `uso` |
| `catalogo` | `pieza`, `ubicacion`, `responsabilidad` |
| `modelo-datos` | `tabla`, `guarda`, `clave` (opcional) |
| `configuracion` | `variable`, `para_que`, `ejemplo` (opcional); con `"sensible": true` no lleva ejemplo |
| `errores` | `http`, `codigo` (opcional), `motivo`, `accion` |
| `permisos` | `accion`, `quien`, `control` |
| `diagnostico` | `sintoma`, `revisar`, `causa` |
| `pendientes` | `tema`, `falta`, `origen`; se numeran solas |

Las clases de preguntas, glosario, riesgos, hallazgos, versiones y demás están en [Piezas de documento](piezas-de-documento.md). Una tabla que no encaja en ninguna clase se escribe como `<table>` en el contenido.

Cuando ningún estado lleva `codigo`, la tabla de estados sale sin esa columna; cuando ninguna transición se numera, la de transiciones sale sin «N.º».

## Límites

- El generador ubica las cajas y las flechas; no garantiza que ninguna flecha cruce a otra. Se comprueba en la revisión visual, y un diagrama enredado se parte o se reordena.
- Los diagramas numeran las figuras de todo el documento y llevan su leyenda sólo con lo que usan.
- Un SVG escrito a mano sigue permitido para lo que estas piezas no cubren, con las reglas de [Estructura y piezas](estructura-y-piezas.md).
