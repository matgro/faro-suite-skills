# Estructura y piezas

Lo que arma el generador, lo que escribe el agente y las piezas que puede usar. Todo lo demás está fuera de la plantilla.

## Lo que arma el generador

| Parte | Sale de | Contenido |
| --- | --- | --- |
| Portada | `marca.json` y `documento.json` | Franja de dos colores, logo, marca y rubro, título, bajada, versión y fecha, un segundo dato (`dato`), recuadro de propósito, audiencia y confidencialidad |
| Cabecera | `marca.json` y `documento.json` | Logo, nombre del documento y pill con marca y versión, repetidos en cada página |
| Índice | Los capítulos | Número, título, página y enlace. Aparece con 3 capítulos o más; `"indice": false` lo quita sólo en documentos de menos de 8 páginas |
| Capítulos | `contenido.html` | Numerados `01.`, `02.`, con su bajada |
| Cierre | `documento.json` | Tabla de fuentes, historial de versiones y firma; el historial y la firma no se separan entre páginas. En una serie de tutoriales, antes va el enlace al anterior y al siguiente |
| Pie | `marca.json` y `documento.json` | Marca y documento a la izquierda, «página / total» a la derecha |
| Archivo | Todo lo anterior | Marcadores de PDF, título, autor y asunto en las propiedades |

## `marca.json`

Uno por workspace, en `context/entregables/origen/marca.json`. Las rutas son relativas a ese archivo; los logos y fuentes van en `context/entregables/origen/assets/`.

| Campo | Obligatorio | Uso |
| --- | --- | --- |
| `nombre` | Sí | Marca en portada, cabecera, pie y firma |
| `rubro` | No | Línea sobre el título y en la firma |
| `logo`, `logo_sobre_oscuro` | No | PNG o SVG. Sin logo se escribe el nombre |
| `logo_incluye_nombre` | No | `true` si el logo ya trae el nombre; si no, el nombre se escribe al lado |
| `colores.principal` | Sí | Color de marca: números de capítulo, pills de documento, pasos y avisos de regla |
| `colores.secundario`, `colores.tinta` | No | Color oscuro de franja, encabezados de tabla y tapas; color del texto |
| `fuente` | No | `familia` y `archivos` con `ruta`, `peso` y `estilo`. Sin este campo se usa la fuente del sistema |
| `firma` | No | `texto`, `nombre`, `url` y `logo` de quien firma el documento |
| `contacto` | No | Línea de la contratapa en el formato apaisado |

Una fuente propia va en **archivos de un solo peso** (regular, negrita). Una fuente variable se incrusta como dibujo y el buscador de varios lectores deja de encontrar el texto; `verificar` lo marca como falla.

## `documento.json`

| Campo | Obligatorio | Uso |
| --- | --- | --- |
| `tipo` | Sí | `tecnico`, `funcional`, `negocio`, `tutorial`, `informe`, `pruebas`, `ficha`, `marca` o `comparacion` |
| `titulo`, `bajada` | Sí | Título y la línea que dice qué cubre |
| `titulo_corto` | No | Nombre para cabecera y pie cuando el título es largo |
| `version`, `fecha` | Sí | Versión del documento y fecha `AAAA-MM-DD` |
| `dato` | No | Segundo dato de portada, con `etiqueta` y `valor`: estado del producto, versión descrita, ambiente |
| `proposito`, `audiencia` | Sí | Para qué sirve y quién lo lee. En una `ficha`, `proposito` es opcional |
| `confidencialidad` | No | `Uso interno` si no se indica |
| `fuentes` | No | Lista de `fuente` y `alcance`: de dónde sale el contenido |
| `historial` | Sí | Filas con `version`, `fecha` y `cambios`; la última es la versión del documento. En una `ficha` es opcional |
| `orientacion` | No | `horizontal` apaisa un documento A4 con portada; no vale en `marca`, `comparacion` ni `ficha` |
| `serie` | No | Sólo en `tutorial`: `nombre` y `numero`; `total`, `anterior` y `siguiente` opcionales |
| `pill`, `indice`, `contenido`, `piezas`, `marca`, `idioma` | No | Texto de la pill, índice, archivo de contenido, archivo de piezas declaradas, ruta de la marca e idioma |

## `contenido.html`

Un `<section data-titulo="…">` por capítulo. Atributos opcionales: `data-bajada` con la línea que anticipa el capítulo, `class="nueva-pagina"` para empezar en página nueva y, en el formato apaisado, `data-etiqueta` con la palabra corta que va sobre el título. Dentro, `<h2>` y `<h3>` para subtítulos, párrafos, listas y las piezas de abajo.

No se admite `<h1>`, `<style>`, `<script>`, tamaños o fuentes propios, texto fuera de un capítulo ni imágenes remotas. Los comentarios HTML son notas de quien redacta y no se imprimen.

## Piezas

| Pieza | Marcado | Cuándo |
| --- | --- | --- |
| Tabla | `<table>` con `<thead>`; `class="plana"` quita la negrita de la primera columna | Datos que se comparan por columnas. El encabezado se repite si la tabla pasa de página |
| Pasos en fila | `<ol class="pasos"><li><b>Título</b>texto</li></ol>` | Un proceso de 3 a 5 etapas visto de un golpe |
| Pasos de tutorial | `<ol class="pasos-lista"><li>…</li></ol>` | Instrucciones que la persona sigue en orden |
| Aviso | `<div class="aviso importante"><span class="etiqueta">Importante</span><div>texto</div></div>` | Lo que no se puede pasar por alto. Uno o dos por capítulo |
| Pill | `<span class="pill ok">Hecha</span>` | Estado de un renglón, dentro de una tabla |
| Tarjetas | `<div class="tarjetas"><div class="tarjeta"><h3>…</h3><p>…</p></div></div>`; `dos` o `cuatro` cambian las columnas; `destacada` resalta una | Tres o cuatro ideas del mismo peso |
| Cifras | `<div class="cifras"><div class="cifra ok"><b>14</b><span>funcionan</span></div></div>` | Los números que resumen un informe |
| Código | `<pre>` para bloques, `<code>` en línea | Sólo en documentos técnicos |
| Figura | `<figure class="captura"><img src="…" alt="…"><figcaption>…</figcaption></figure>`; `movil` para pantallas de celular, `ancha` para ocupar el ancho | Capturas y diagramas, siempre con epígrafe y texto alternativo |
| Diagrama | `<figure class="diagrama">` con un `<svg>` o una imagen | Flujo, secuencia o arquitectura |
| Dos columnas | `<div class="dos-columnas">` | Dos bloques cortos lado a lado |

Piezas propias del manual de marca:

| Pieza | Marcado | Cuándo |
| --- | --- | --- |
| Muestras de color | `<div class="muestras"><div class="muestra" style="--c:#C8371F"><b>Nombre</b><span>#C8371F</span></div></div>` | La paleta con sus valores |
| Láminas | `<div class="laminas"><div class="lamina oscura"><div class="caja"><img …></div><b>Nombre</b>uso</div></div>`; `oscura` y `color` cambian el fondo; `si` y `no` marcan usos correctos e incorrectos | Versiones del logo y usos |
| Espécimen | `<div class="especimen"><div class="aa">Aa</div><div class="muestra-texto">…</div></div>` | Tipografía |

### Juegos cerrados

| Pill | Significado habitual |
| --- | --- |
| `ok` | Hecho, activo, correcto |
| `info` | Aprobado, informativo |
| `espera` | En definición, pendiente, prioridad media |
| `no` | No existe, falla, prioridad alta |
| `neutro` | Sin estado, fuera de alcance |

| Aviso | Uso |
| --- | --- |
| `nota` | Aclaración |
| `regla` | Regla o decisión, con el color de la marca |
| `importante` | Advertencia |
| `riesgo` | Riesgo, dato confidencial o acción que no se deshace |
| `cambio` | Lo que cambió respecto de la versión anterior del producto o del contrato |
| `listo` | Cómo se sabe que salió bien, al final de un procedimiento |

Cuando un documento usa pills, define cada una en una tabla la primera vez que aparecen.

## Piezas declaradas

Lo que tiene una forma fija no se escribe como HTML: se declara con datos en `piezas.json` y se ubica con `<div data-pieza="identificador"></div>`. Son las [Piezas técnicas](piezas-tecnicas.md) y las [Piezas de documento](piezas-de-documento.md): listas de control, casos de prueba, casos de uso, aceptación con firma, matriz de permisos, funcionalidades con su avance, avisos salientes, comandos, opciones, colores, combinaciones, voz, bloques de tutorial y tablas de columnas fijas. Una pieza declarada tiene prioridad sobre la misma cosa escrita a mano.

## Diagramas y piezas técnicas

Una API, una secuencia, una máquina de estados, un flujo, una arquitectura por capas, los datos sensibles y las tablas de operación se declaran con datos según [Piezas técnicas](piezas-tecnicas.md): el generador las dibuja siempre igual. Es el camino por defecto.

Para lo que esas piezas no cubren, un diagrama es un SVG propio o una imagen guardada junto al documento. Usa los colores de la marca mediante las variables de la plantilla (`var(--marca)`, `var(--oscuro)`, `var(--linea)`, `var(--gris)`), con texto de 8 o más al tamaño final. Mermaid no se imprime: un diagrama Mermaid de un DF se vuelve a declarar como pieza técnica. Un diagrama no reemplaza el texto que explica lo mismo.

## Redacción

- Primero la conclusión. El capítulo 01 es el resumen o el panorama.
- Un capítulo, un tema; una tabla, una pregunta. Si la tabla tiene más de seis columnas, se parte.
- Frases cortas y voz activa. En un documento de negocio, palabras del glosario y ningún nombre interno.
- Un capítulo no se fuerza a página nueva salvo que lo necesite: las páginas a medio llenar son un defecto.
