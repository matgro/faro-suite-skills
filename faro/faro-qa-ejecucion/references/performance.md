# Performance tal como la percibe el usuario

Produce una línea base medida, la causa localizada de lo que es lento y propuestas con los números detrás. **No cambia nada.** Los números se registran en `<ID>-qa.md` cuando hay expediente; las capturas, en su evidencia.

## Pasos

1. **Medir contra un requisito:** el RNF del RM o DF es el número a superar. Si no existe, medir una línea base y convertir el objetivo en una PD con la pregunta (*«2,4 s con 5.000 pedidos, ¿es aceptable?»*). Nunca inventar un umbral. Diseñar la medición como un caso y acordarla antes de ejecutarla.
2. **Medir lo que espera el usuario:** desde la acción hasta una respuesta usable, con transferencia y renderizado; el número del servidor sólo ubica el costo.
   - p50 y p95 sobre ejecuciones repetidas, nunca un promedio.
   - Indicar siempre el ambiente; los números sólo se comparan entre sí.
   - Volumen realista, generado y eliminado con datos de prueba autorizados.
   - Arranque en frío y en caliente medidos por separado.
3. **Ubicar dónde se va el tiempo** antes de proponer:

   | Dónde | Señal | Causa habitual |
   |---|---|---|
   | Acceso a datos | una consulta por elemento, scans, ordenamientos sin índice | N+1, índice faltante |
   | Payload | mucho más de lo que se muestra | sin proyección |
   | Viajes de red | muchas llamadas secuenciales para una vista | pedir de a una cosa |
   | Renderizado | tiempo después de llegar los datos | demasiados elementos, trabajo repetido por elemento |

4. **Comprobar lo que percibe el usuario:** los estados de carga, vacío y error aparecen y cuándo. Resultados parciales tempranos se registran como *percibidos*, nunca como mejora real. Una acción sin resultado visible invita a doble envío: eso es un defecto.
5. **Proponer**, cada hallazgo hacia donde corresponde: un BUG o TEC con medición antes y después; un RNF faltante como PD; un costo estructural a la skill `faro-arq-*` o a un ADR; un comportamiento sólo de producción a la observabilidad de `faro-entrega`.

## Reglas

- Ninguna optimización sin un antes y un después medidos de la misma forma.
- Sin ganancia medida, se revierte.
- Nunca cambiar comportamiento para ir más rápido.
- Producción se mide sólo con autorización que la nombre.

## Terminado cuando

Otra persona puede repetir la medición, obtener el mismo número y actuar sobre un hallazgo sin volver a medir.


## Procedencia y licencia

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, fuente `nzt-software/method/skills/nzt/verify/references/performance.md`. Se adapta al contrato FARO (expedientes, BUG, INC, PD y rutas propias); no se copian routers, rutas `Docs/` ni autorizaciones de NZT. No se requiere instalar NZT.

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
