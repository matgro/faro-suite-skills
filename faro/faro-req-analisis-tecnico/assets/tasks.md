---
schema_version: "1.0"
work_item_id: "<RM-ID / BUG-ID / TEC-ID>"
artifact_type: "TECHNICAL_TASKS"
canonical_path: "context/requirements/work-items/<ID>/<ID>-tareas.md"
document_version: "0.1"
---
# Tareas y evidencia de implementación — <RM-ID / BUG-ID / TEC-ID>

## Control
- Documento/version/plan/revisión/entorno/reporte/autorizaciones: NO DEFINIDO.
- Item remoto y tareas/subitems asociados, si aplica: NO DEFINIDO. Estado, prioridad y asignación se consultan allí.

## Trayecto
- Trayecto: COMPLETO / ABREVIADO. Con ABREVIADO, ver `faro/references/abbreviated-track.md`.
- Autorización del trayecto (persona, fecha y zona, versión, frase o localizador): NO APLICA / NO DEFINIDO.
- Fases recorridas, punto de detención y motivo: NO APLICA / NO DEFINIDO.

## Tareas
### TASK-001 — <Acción concreta>
- Referencia remota de tarea/subitem, si existe: NO APLICA / NO DEFINIDO.
- Objetivo, RF/RN/CA o justificación, archivos, dependencias, inicio, terminado, verificación, evidencia y bloqueo material: NO DEFINIDO.
- Resultado verificable: PENDIENTE / COMPLETADO / NO_EJECUTADO, con evidencia. Este resultado no es el estado operativo del item.
- Catálogo UI (obligatorio si la tarea crea o modifica `*.blade.php`; sin esta tabla la tarea no puede quedar `COMPLETADO`): NO APLICA / tabla siguiente.

  | Elemento visible | Archivo de `/template/components` usado | Clases aplicadas |
  |---|---|---|

- Refactorización (si aplica): origen/destino; Consumidor real actualizado; Retiro o delegación; prueba desde entrada real; código sin uso y falsos positivos; Revisor independiente, revisión/diff inspeccionado, hallazgos y resolución. NO DEFINIDO / No aplica justificado.

## Registro de evidencia
| Fecha | Versión funcional | TASK | Resultado verificable | Evidencia | Responsable/referencia remota |
|---|---|---|---|---|---|

`COMPLETADO` acredita la unidad y su evidencia; no equivale a `VERIFIED`, cierre ni transición remota `DONE`.
