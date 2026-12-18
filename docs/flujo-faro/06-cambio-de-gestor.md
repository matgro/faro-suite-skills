# 06 — Cambiar de gestor y migrar de Jira a Plane

[Volver al árbol central e índice](README.md) · [Integraciones y entrega](05-integraciones-y-entrega.md)

## Qué resuelve este flujo

Un proyecto FARO tiene un único gestor de trabajo: Jira, Azure DevOps, Plane o el local (`context/seguimiento/`, sin servicio externo). Este flujo lo cambia sin perder la trazabilidad de los expedientes. El usuario lo inicia con una frase como:

```text
/faro cambiar gestor a Plane
/faro pasar este proyecto de Jira a Plane
/faro cambiar gestor a Azure DevOps
/faro dejar Plane y seguir local
/faro pasar el seguimiento local a Jira
```

Con destino local no hay datos que pedir ni copia del historial remoto: después de aplicar, FARO ofrece crear un item `LOCAL-NNNN` por cada expediente abierto. Con origen local, los items quedan en `context/seguimiento/` como historial y se recrean en el destino sólo los de expedientes abiertos.

Son dos trabajos distintos, con una skill para cada uno:

| Skill | Qué hace | Qué no hace |
| --- | --- | --- |
| `faro-cambio-seguimiento` | Pide los datos del destino, pregunta si migrar, cambia el gestor del proyecto y reenlaza los expedientes abiertos | No copia items por sí misma |
| `faro-migracion-jira-plane` | Copia las incidencias de Jira Cloud a Plane y compara el resultado | No cambia el gestor que usa FARO ni modifica Jira; puede usarse sola |

No editar `provider` a mano en el perfil: los expedientes abiertos seguirían enlazados al gestor anterior y los congelados dejarían de validar.

**Fuentes:** [router](../../faro/SKILL.md), [cambio de gestor](../../faro/faro-cambio-seguimiento/SKILL.md), [migración](../../faro/faro-migracion-jira-plane/SKILL.md).

## 1. Árbol completo del cambio

```mermaid
flowchart TD
    A0["Pedido de cambiar gestor"] --> A1{"¿Contrato 2.0.0 válido y seguimiento REQUIRED?"}
    A1 -->|"Contrato anterior o inválido"| A2["Skill: faro-doctor"]
    A1 -->|"Seguimiento OFF"| A3["Skill: adaptador del proveedor elegido"]
    A1 -->|"Sí"| A4["Skill: faro-cambio-seguimiento\npide los datos del destino"]
    A4 --> A5["Adaptador del destino verifica acceso\ny completa su bloque, sin activarlo"]
    A5 --> A6{"¿Migrar los items?"}
    A6 -->|"Sí, de Jira a Plane"| A7["Skill: faro-migracion-jira-plane"]
    A6 -->|"Ya están copiados"| A8["export y verify generan el mapa"]
    A6 -->|"No"| A9["El historial queda en el origen"]
    A7 --> A10["switch-provider en simulación"]
    A8 --> A10
    A9 --> A10
    A10 --> A11{"¿Autoriza aplicar?"}
    A11 -->|"No"| A12["Sigue vigente el gestor anterior"]
    A11 -->|"Sí"| A13["switch-provider --apply"]
    A13 --> A14["Releer destino, marcar VERIFICADO\ny enlazar pendientes"]
    classDef skill fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef decision fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef result fill:#f3f4f6,stroke:#6b7280,color:#111827
    class A2,A3,A4,A7 skill
    class A1,A6,A11 decision
    class A0,A5,A8,A9,A10,A12,A13,A14 result
```

Hasta el paso de aplicar, el gestor anterior sigue siendo la autoridad. Si la persona detiene el proceso antes, sólo queda en el perfil un bloque del destino configurado y sin activar.

## 2. Qué datos se piden

| Destino | En la conversación | En la configuración global del agente, nunca en el chat |
| --- | --- | --- |
| Plane | URL del proyecto, con la forma `https://<host>/<workspace>/projects/<uuid>/` | `PLANE_API_KEY`; para Plane propio, también `PLANE_BASE_URL` |
| Jira | URL base y clave del proyecto | `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` |
| Azure DevOps | URL de organización, proyecto, área y equipo | `AZDO_ORGANIZATION_URL`, `AZDO_PAT` |

El adaptador descubre lo demás y lo somete a confirmación: tipos, estados, relaciones y, en Plane, identificador y versión de API. La URL y los mapeos se guardan en el perfil del proyecto; la credencial, no. Antes de enviar una credencial, los comandos comprueban que la raíz autorizada en el agente coincida con la URL confirmada.

**Fuentes:** [adaptador Plane](../../faro/faro-int-plane/SKILL.md), [credenciales de Plane](../../faro/faro-int-plane/references/capability-plane.md), [adaptador Jira](../../faro/faro-int-jira/SKILL.md), [adaptador Azure DevOps](../../faro/faro-int-azure-devops/SKILL.md).

## 3. La pregunta de migración

FARO pregunta siempre y espera la respuesta. La falta de respuesta no equivale a ninguna opción.

| Respuesta | Efecto | Disponible |
| --- | --- | --- |
| Migrar todo | Se copian y verifican los items; los expedientes abiertos pasan a su item nuevo | De Jira a Plane |
| Ya están migrados | Se comprueba la copia anterior y se genera el mapa, sin volver a copiar | De Jira a Plane, si cada item conserva `external_source: jira` y su clave en `external_id` |
| No migrar | El historial queda en el origen; cada expediente abierto queda pendiente de enlazar | Cualquier combinación |

Entre otros gestores no hay copia masiva. Se ofrece recrear, con autorización, sólo los items de los expedientes abiertos.

## 4. Migración de Jira a Plane

```mermaid
flowchart LR
    M0["export\nsólo lee Jira"] --> M1["plan\nsólo lee Plane"]
    M1 --> M2{"¿Hay BLOQUEO?"}
    M2 -->|"Sí"| M3["Decidir con la persona\ny ajustar configuración"]
    M3 --> M1
    M2 -->|"No, y autoriza escribir"| M4["apply\ncopia reanudable"]
    M4 --> M5["verify\ncompara ambos lados"]
    M5 --> M6{"¿Diferencias?"}
    M6 -->|"Dato perdido"| M3
    M6 -->|"Ninguna, o explicadas"| M7["mapping.json"]
    classDef decision fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef result fill:#f3f4f6,stroke:#6b7280,color:#111827
    class M2,M6 decision
    class M0,M1,M3,M4,M5,M7 result
```

| Se copia | Queda sólo en Jira |
| --- | --- |
| Número, título, descripción, estado, prioridad, vencimiento y etiquetas | Archivos adjuntos: en Plane queda un enlace |
| Comentarios, con autor y fecha originales en el texto | Vínculos entre incidencias: quedan como enlaces a Jira |
| Jerarquía; las épicas pasan además a módulos | Sprints, tiempos, historial y observadores |
| Tipos, como etiquetas; campos personalizados elegidos; asignados mapeados por email | Autoría y fecha de creación reales: en Plane son las de la copia |

Puntos que conviene conocer antes de empezar:

- **Numeración:** para que `SHOP-42` siga siendo `SHOP-42`, el proyecto Plane debe estar vacío y usar la misma clave. Los números que faltan en Jira se ocupan con reservas canceladas.
- **Duración:** la copia va a cerca de una solicitud por segundo. Si se corta, se repite el mismo comando: reconoce lo ya copiado y agrega sólo lo que falta.
- **Community Edition:** no tiene tipos ni épicas; por eso se usan etiquetas y módulos.
- **Ediciones simultáneas:** no editar Jira entre la exportación y el final. Si ocurre, volver a exportar y verificar.
- **Privacidad:** la exportación contiene todas las incidencias. Va en una carpeta temporal fuera del proyecto y se propone borrarla al terminar.

**Fuentes:** [procedimiento y límites](../../faro/faro-migracion-jira-plane/SKILL.md), [script](../../faro/faro-migracion-jira-plane/scripts/jira_to_plane.py), [configuración](../../faro/faro-migracion-jira-plane/assets/migration.json).

## 5. Qué cambia en el proyecto

`switch-provider` simula por defecto y escribe sólo con `--apply`:

```text
python -B <skills-root>/faro/scripts/work_item_contract.py switch-provider --root <root> --to PLANE --mapping <mapping.json> --json
python -B <skills-root>/faro/scripts/work_item_contract.py switch-provider --root <root> --to PLANE --mapping <mapping.json> --apply --json
```

| Elemento | Resultado |
| --- | --- |
| Expediente abierto incluido en el mapa (`relinked`) | El catálogo apunta al item nuevo |
| Expediente abierto sin equivalente (`pendingLink`) | Queda sin enlace; no avanza hasta crear o importar su item y usar `link-external` |
| Expediente congelado (`unchanged`) | No cambia: conserva su item y su evidencia del gestor anterior |
| Perfil | `provider` nuevo, origen en `previous_providers` y `credential_status: NO_VERIFICADO` hasta releer el destino |
| `context/tracking-changes/` | Un registro por cambio, con las referencias anteriores y nuevas |
| Documentos primarios e incidentes | No se reescriben; los incidentes abiertos agregan el item nuevo mediante `faro-incidentes` |

Si una escritura o la validación final falla, el comando restaura catálogo y perfil. `previous_providers` y el bloque del gestor anterior deben conservarse, porque con ellos se validan los cierres antiguos.

**Fuentes:** [comando central](../../faro/scripts/work_item_contract.py), [ciclo de los expedientes](../../faro/references/work-item-lifecycle.md), [perfil](../../faro/templates/project-profile.md).

## 6. Bloqueos habituales y vuelta atrás

| Situación | Qué hacer |
| --- | --- |
| Contrato `1.13.0` | Migrarlo antes a `2.0.0` con [doctor y su migrador](01-inicio-y-doctor.md). Copiar items con `faro-migracion-jira-plane` no lo requiere |
| Plane responde 404 en la API v2 | Registrar `api_version: v1`; es lo observado en Community Edition 1.5.1 |
| «Plane ya tiene items ajenos» | Usar un proyecto vacío o aceptar numeración nueva con `keep_numbering: false`; no borrar items para desbloquear |
| «Numeración desalineada» | La copia se detuvo; revisar con la persona el item creado antes de seguir |
| Falta una credencial o no coincide el host | Corregir la configuración global del agente; nunca pegarla en el chat |
| Otro agente del equipo usa FARO anterior a `2.1.0` | Actualizarlo antes de aplicar: no reconoce `PLANE` |

Para volver al gestor anterior se repite el flujo en sentido inverso. Los items creados en el gestor nuevo no se borran. Dar de baja el gestor de origen es una decisión posterior y separada: los adjuntos y enlaces que apunten allí dejarían de funcionar.

## Límites de esta descripción

La copia se probó de forma automatizada contra un Plane simulado, con interrupciones en cada escritura. La exportación, la simulación y la verificación se probaron además, sólo con lecturas, contra proyectos reales en Plane Community Edition 1.5.1. Esto no acredita otras ediciones, credenciales ni permisos: cada migración exige su propio `plan` y `verify`.

Continuación: [integraciones y entrega](05-integraciones-y-entrega.md). Volver al [árbol central e índice](README.md).
