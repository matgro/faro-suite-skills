# Capability externa de Plane

## Qué se usa

La capability es el servidor MCP oficial `plane-mcp-server`, publicado por Plane en `https://github.com/makeplane/plane-mcp-server` (licencia MIT según su documentación). La documentación de referencia es `https://developers.plane.so/dev-tools/mcp-server`. En la revisión de diciembre de 2026 no se encontró una skill oficial de Plane para operar su gestor; existen skills y servidores de terceros, que no se instalan ni sustituyen al oficial sin revisión de código y autorización específica. El paquete npm `@makeplane/plane-mcp-server` está obsoleto: no usarlo.

FARO no distribuye este servidor ni audita su código. Antes de instalar, mostrar al usuario origen, versión exacta, destino y modo, y esperar su autorización.

## Modos

| Modo | Cuándo | Conexión documentada |
| --- | --- | --- |
| Local (`stdio`) | Plane propio, o Cloud con la misma API key que usa FARO | `uvx plane-mcp-server stdio`; exige Python 3.10+ y `uv` |
| Alojado con API key | Plane Cloud, agentes sin navegador | `https://mcp.plane.so/http/api-key/mcp` con cabeceras `Authorization: Bearer <API key>` y `x-workspace-slug: <workspace>` |
| Alojado con OAuth | Plane Cloud interactivo | `https://mcp.plane.so/http/mcp` |

Los modos alojados sólo sirven para Plane Cloud. OAuth no entrega una API key: el cierre de FARO sigue necesitando `PLANE_API_KEY`. Para el modo local, fijar la versión autorizada en lugar de resolver siempre la última (`uvx plane-mcp-server@<versión> stdio`).

## Variables globales del agente

| Variable | Obligatoria | Uso |
| --- | --- | --- |
| `PLANE_API_KEY` | Sí | API key. Secreto: sólo en el almacén o entorno global del agente. |
| `PLANE_BASE_URL` | Sólo Plane propio | Raíz HTTPS de la instancia. Ausente equivale a `https://api.plane.so`. |
| `PLANE_WORKSPACE_SLUG` | Sólo MCP local | Workspace que usa el servidor MCP; no es secreto. |

La API key es general al agente, pero el workspace no: si el usuario trabaja con más de uno, declarar `PLANE_WORKSPACE_SLUG` en la configuración MCP del ámbito de cada proyecto, sin la key. Si las instancias o cuentas son distintas, usar un entorno de agente separado para cada una.

## Alta de la API key

1. La persona crea la key en Plane: **Profile Settings → Personal Access Tokens** (actúa con sus permisos) o, para automatización, **Workspace Settings → Access Tokens**. Recomendar permisos mínimos y vencimiento cuando Plane los ofrezca.
2. La persona la guarda directamente en el mecanismo global de su agente. El agente indica ese lugar según la documentación de su propio runtime; no la pide en el chat ni la pasa como argumento de un comando, porque quedaría en la conversación o en el historial.
3. Reiniciar el agente si su runtime lo requiere y comprobar el acceso con una lectura.

Ante una key expuesta, revocarla en Plane y crear otra; borrar el mensaje no alcanza.

## Operaciones y API

Descubrir las herramientas reales del servidor conectado antes de usarlas: sus nombres cambian entre versiones. La documentación revisada muestra herramientas por recurso con un argumento `action`, por ejemplo `member` (`me`), `project` (`list`), `state` (`list`), `workitem` (`create`, `retrieve_by_identifier`, `update`) y `workitem_comment` (`create`). Verificar en el servidor conectado las de tipos, relaciones y enlaces.

El readback de cierre no usa MCP. `work_item_contract.py` hace un GET con la cabecera `X-Api-Key`, según `plane.api_version`:

| Versión | Endpoint |
| --- | --- |
| `v2` | `/api/v2/workspaces/<workspace>/projects/<uuid>/work-items/<PROJECT-N>/` |
| `v1` | `/api/v1/workspaces/<workspace>/work-items/<PROJECT-N>/` |

La `v1` se comprobó en una instancia propia Community Edition 1.5.1, que no expone la `v2` y responde 404. Leer un item durante la configuración, no al cerrar. Enviar un `User-Agent` propio, porque algunos proxies rechazan el predeterminado de Python, y no superar una solicitud por segundo.

Community Edition no tiene tipos de work item ni épicas: usar `WORK_ITEM`, etiquetas para distinguir clases y módulos para agrupar.

| Respuesta | Significado y acción |
| --- | --- |
| `401` | Key ausente, vencida o inválida: pedir reemplazo seguro. |
| `402` | Función no incluida en el plan o desactivada: no simularla. |
| `403` | Permiso insuficiente: informar el permiso faltante. |
| `404` | Item, proyecto o versión de API no disponible, o item archivado: confirmar configuración. |
| `409` | Los tipos se administran en el otro ámbito, proyecto o workspace: no forzar. |
| `429` | Límite de solicitudes: respetar `Retry-After`, con reintentos acotados. |
