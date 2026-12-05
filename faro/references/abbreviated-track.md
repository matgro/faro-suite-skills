# Trayecto abreviado

Un cambio chico recorre las mismas fases y deja los mismos artefactos que el circuito completo, pero con una sola autorización y sin detenerse entre fases. **El trayecto recorta ceremonia, nunca la definición de terminado.**

## Elegibilidad

Se decide por lo que el cambio toca, nunca por cómo está redactado el pedido. Deben cumplirse todas:

1. Es un **BUG** con comportamiento esperado documentado, un **TEC** que preserva el contrato observable, o un **RM `LITE`** con un solo RF y como máximo tres CA.
2. Cabe en **una tarea** (`TASK-001`) sobre **un componente**.
3. No cambia contratos públicos (API, eventos, mensajes, datos serializados), esquema de base de datos ni migraciones, permisos, autenticación o autorización, dependencias, configuración de ambientes ni integraciones externas.
4. No agrega pantallas, flujos ni estados visibles. Un ajuste visual sobre una pantalla existente pasa igual por `faro-ux`, dentro del trayecto.
5. No hay PD bloqueantes, RFC abierto que lo afecte ni contradicción con un ADR aceptado.
6. No es una extracción, traslado o sustitución de lógica: las refactorizaciones siguen siempre el circuito completo y su cierre verificable.

Ante la duda, circuito completo. El trayecto lo propone el agente y lo decide la persona; nunca se aplica en silencio.

## Lo que no cambia

- ID reservado con el helper, expediente estable y seguimiento `REQUIRED` con item remoto vinculado.
- Primario con aprobación humana de la versión exacta.
- `<ID>-plan-tecnico.md` y `<ID>-tareas.md` con `plan_readiness: LISTO_PARA_DESARROLLO`.
- Lineamientos de desarrollo, disciplina de pruebas, control de cambios ajenos en Git y rama de trabajo.
- `<ID>-qa.md` con un caso por CA y `<ID>-validacion.md` con veredicto por CA.
- `work_item_contract.py validate --root <root> --strict` antes de cada handoff.
- `faro-entrega` y `faro-cierre` siguen siendo pasos separados, cada uno con su propio pedido explícito.

## Lo que cambia

1. **Una autorización para la cadena.** La persona autoriza en la conversación, una vez, el trayecto abreviado de la versión exacta: análisis técnico, desarrollo, QA y validación. Se registra en `<ID>-tareas.md`, sección «Trayecto», con persona, fecha y zona, versión y la frase o localizador de la autorización. La aprobación funcional del primario sigue siendo un registro propio cuando el tipo la exige.
2. **Fases encadenadas.** Con esa autorización, `faro` carga en orden, en la misma interacción, `faro-req-analisis-tecnico`, `faro-ux` si corresponde, `faro-req-desarrollo`, `faro-qa-ejecucion` y `faro-req-validacion`. Cada una comprueba sus propias precondiciones y valida el expediente antes de pasar a la siguiente.
3. **Plan proporcional.** Plan con una tarea; las secciones que no aplican se marcan `NO APLICA` con su motivo, nunca se omiten.
4. **QA con evidencia reutilizada.** `faro-qa-ejecucion` puede acreditar un caso con la prueba que desarrollo ya ejecutó, si esa prueba ejerce el CA tal como está escrito: se registran comando, resultado y localizador. Lo que esa prueba no alcanza (UI, integración real, datos) se ejecuta en QA o queda `BLOCKED` o `PENDING` con causa; nunca se da por aprobado.
5. **Sincronización remota mínima.** Una transición al estado de trabajo al iniciar y una actualización concisa al terminar la cadena o al detenerse, conforme a `comment-format.md`, en lugar de una por fase.

## Cuándo se detiene la cadena

En el punto seguro de la fase en curso, con checkpoint y evidencia escritos, la cadena se detiene y se informa cuando:

- una prueba falla y no se corrige dentro de la unidad;
- aparece una PD, una contradicción o un desvío del plan;
- el cambio deja de cumplir cualquier condición de elegibilidad (por ejemplo, necesita otra tarea, un componente más o una dependencia);
- un caso de QA queda `FAILED` o `BLOCKED`, o la validación no da `VERIFIED`;
- el uso de contexto pasa el 40 %.

Al detenerse por elegibilidad, se informa que el trabajo pasa al circuito completo: lo ya hecho se conserva como evidencia y la siguiente fase vuelve a necesitar su propio pedido.

## Registro

En `<ID>-tareas.md`, sección «Trayecto»: `ABREVIADO`, la autorización, las fases recorridas, dónde se detuvo y por qué si no llegó a validación. `context/workflow.json` conserva `workItemRef`, el checkpoint de la fase en curso y `nextRoute`.
