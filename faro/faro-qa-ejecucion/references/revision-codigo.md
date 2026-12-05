# Revisión de código en busca de defectos

Lectura del código de un incremento, un componente o un módulo para encontrar defectos de comportamiento, incluso donde ningún CA habla: ahí viven los defectos de larga duración. **Un defecto es comportamiento, no forma**: el estilo y los lineamientos de código no entran en este reporte; para eso está la revisión del diff de `faro-req-desarrollo`.

## Alcance y autorización

- Es de sólo lectura: no se modifica código, datos ni configuración, aunque el arreglo sea evidente.
- Con un expediente, el alcance es su incremento y sus CA. Sin expediente, la persona acota componente, rutas o módulo; el reporte queda en la conversación y cada defecto se propone como BUG o INC por su ruta.
- Leer el código vecino, los consumidores y las pruebas antes de afirmar un defecto.

## Dónde buscar

- Bordes de rango: cero, uno, último, vacío, máximo, negativo, fechas pasadas o futuras, zonas horarias.
- Dos a la vez: el mismo recurso usado dos veces antes de que se registre el primer uso.
- Estados que el modelo permite y el negocio no.
- Orden: dos pasos con resultados distintos si se invierten y nada que fije el orden.
- Fallos ajenos: timeouts, errores, respuestas inesperadas. **Un valor por defecto aplicado ante un fallo** es donde nace un defecto silencioso.
- Dinero, redondeos, cantidades e igualdad entre no enteros.
- Errores capturados y no informados; cancelaciones convertidas en éxito.
- Autorización: listados, conteos, exportaciones y relaciones que no filtran por el alcance del usuario.

## Reporte

Ordenar por lo que más se rompe. Cada hallazgo con su etiqueta de evidencia ([Conducta del agente](../../references/agent-conduct.md)):

```text
[1] El segundo uso de un cupón de uso único se acepta
    Falla cuando: dos pedidos confirman el mismo cupón al mismo tiempo
    El código:    lo marca usado después del pago — Coupons/Redeem.cs:41 (OBSERVADO)
    Contradice:   RM-0012#RN-003                   → BUG trazable
[2] Un importe negativo llega a la pasarela
    Falla cuando: el descuento supera el total
    El código:    resta sin piso — Checkout/Total.cs:52 (OBSERVADO)
    La definición no dice nada                      → PD o RM: se decide antes de construir
```

- **Contradice la definición** (RM, DF, CA o RN): citarla y abrir o resolver el BUG por la ruta de QA.
- **La definición no dice nada**: es una brecha. Va a `faro-req-ingenieria` o `faro-documentacion-funcional` como PD; los resultados posibles se proponen separados del hallazgo.
- **Causa desconocida o síntoma no reproducido**: `faro-incidentes`.
- Sin campo de severidad inventado. Un camino que no se pudo seguir hasta el final se rotula `INFERIDO` o `NO VERIFICADO`.
- Indicar qué partes del alcance no se leyeron.

## Terminado cuando

Cualquiera puede reproducir cada hallazgo con lo que dice, y queda claro qué no se revisó.


## Procedencia y licencia

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, fuente `nzt-software/method/skills/nzt/verify/references/review.md`. Se adapta al contrato FARO (expedientes, BUG, INC, PD y rutas propias); no se copian routers, rutas `Docs/` ni autorizaciones de NZT. No se requiere instalar NZT.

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
