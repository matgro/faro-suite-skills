# Auditoría de documentos contra el producto

Comprueba si los documentos FARO siguen diciendo la verdad: DF vigentes, arquitectura (`context/architecture-*.md`), glosario, ADR aceptados y el índice `context/README.md`. Produce un veredicto por afirmación dentro del corte acordado, lo que resultó consistente y lo que no se pudo comprobar. **No corrige nada por sí misma. La medida es siempre lo que afirma un documento, nunca una opinión.**

## Alcance y autorización

- Sólo lectura de documentos y producto. Acordar el corte antes de empezar: qué documentos y qué parte del producto.
- Un expediente congelado es histórico: se audita lo vigente (DF, arquitectura, ADR), no los expedientes cerrados.

## Pasos

1. **Documento → producto:** tomar cada afirmación del corte y comprobar que sigue siendo cierta. La estructura también es afirmación: «persistencia por repositorios» en la arquitectura es medible.
2. **Producto → documento:** leer lo que hace el producto y preguntar *si se decidiera hoy, ¿estaría en un documento?* Si sí y ninguno lo dice, el producto se adelantó a lo aprobado.
3. **Escribir los veredictos:**

   ```text
   Documento: context/architecture-dotnet.md — Pedidos.Api · Persistencia: repositorios
   Producto:  4 de 11 funcionalidades inyectan el DbContext en el endpoint (OBSERVADO)
   Veredicto: el documento ya no coincide

   Documento: ninguno
   Producto:  los pagos se reintentan con backoff — Payments/Retry.cs:22 (OBSERVADO)
   Veredicto: el producto se adelantó — ningún documento lo declara

   Consistente: glosario, modelo de dominio y las otras 7 funcionalidades
   No se pudo comprobar: si el límite de reintentos está configurado en producción
   ```

   Veredictos: *ya no coincide* (no implica cuál de los dos lados está mal), *el producto se adelantó*, *consistente* (también se informa). Lo que no se pudo comprobar va aparte, nunca como consistente.
4. **Decir qué corrección sostiene la evidencia:** actualizar el documento o volver atrás el producto. La elección es de la persona: un cambio funcional va a `faro-documentacion-funcional` o `faro-req-ingenieria`; una arquitectura desactualizada, a la skill `faro-arq-*` correspondiente; una decisión técnica, a `faro-arq-adr`.

No es parte de esta auditoría: un defecto sin documento detrás (`revision-codigo.md`) ni un CA que nunca se verificó (trabajo sin terminar).

## Terminado cuando

La persona puede decidir, por veredicto, si corregir el documento o el producto, y ve lo que no se revisó.


## Procedencia y licencia

Adaptación de NZT 6.0.0, repositorio `https://github.com/Ezefeola/nzt-ai`, rama `main`, commit `2514c0f` inspeccionado, fuente `nzt-software/method/skills/nzt/verify/references/audit.md`. Se adapta al contrato FARO (expedientes, BUG, INC, PD y rutas propias); no se copian routers, rutas `Docs/` ni autorizaciones de NZT. No se requiere instalar NZT.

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
