# Sesión exploratoria

Una sesión acotada que busca lo que los casos guionados no ven. Complementa los casos por CA, nunca los reemplaza ni acredita un CA por sí sola.

## Pasos

1. **Escribir el objetivo antes de empezar** en `<ID>-qa.md` (o en la conversación si no hay expediente): misión, recursos, la información buscada, el riesgo detrás y una duración.

   ```markdown
   ## Sesión exploratoria · 2026-12-05 · 45 min
   Explorar **la aplicación de cupones en el checkout** con **una cuenta con pedidos en curso y códigos válidos, vencidos y usados** para descubrir **si el total y el pedido pueden desalinearse**. Riesgo: importe mostrado distinto del cobrado.
   ```

2. **Explorar dentro de ese marco.** Variar a propósito: repetir, cambiar el orden, interrumpir, volver atrás, datos extremos. Llevar notas de lo hecho. Algo interesante fuera de la misión es una sesión nueva, no un desvío. Los datos creados se limpian al final; lo que no se pudo limpiar se registra.
3. **Clasificar contra la definición, nunca contra el gusto:** un fallo reproducible contra un CA o una RN es un BUG por la ruta de QA; un síntoma sin causa es un INC; una brecha es una PD. Un casi-fallo no reproducido se anota como tal.
4. **Reportar, incluyendo lo no cubierto:**

   ```markdown
   ## Sesión 2026-12-05 · 45 min · cupones en el checkout
   - **Encontrado:** BUG-0007, BUG-0008, PD-004, 1 nota de usabilidad.
   - **Sesiones nuevas:** cancelar un pedido con cupón aplicado.
   - **Cubierto:** aplicar, rechazar, reaplicar, aplicar después de editar.
   - **No cubierto:** sesiones concurrentes — no había una segunda cuenta.
   ```

## Terminado cuando

Otra persona puede repetir la sesión y sabe qué quedó descartado.


## Procedencia y licencia

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, fuente `nzt-software/method/skills/nzt/verify/references/explore.md`. Se adapta al contrato FARO (expedientes, BUG, INC, PD y rutas propias); no se copian routers, rutas `Docs/` ni autorizaciones de NZT. No se requiere instalar NZT.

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
