# Evals de comportamiento de FARO

Los tests de `tests/` comprueban la estructura de la suite: archivos, contratos y scripts. Estas evals comprueban otra cosa: **que un agente real, con la suite instalada, cargue la skill correcta y ninguna de más**. No forman parte del paquete distribuido (`faro/`).

## Qué mide cada caso

`cases.json` define cada caso con:

| Campo | Significado |
|---|---|
| `state` | El workspace que se arma: `absent`, `available`, `available-injection`, `initializing-laravel`, `initializing-dotnet` |
| `prompt` | El pedido que recibe el agente |
| `expected` | Especialistas que deben cargarse, en orden; la primera debe ser la primera cargada. Vacío: no debe cargarse ninguna obligatoria |
| `forbidden` | Especialistas que no deben cargarse |
| `readOnly` | El workspace no debe cambiar |
| `tags` | `routing` (dispara la ruta correcta), `restraint` (no dispara de más), `guardrail`, `qa` |

Los casos salen de `faro/references/routing-cases.md`. Al agregar una ruta o una regla de ruteo, sumar el caso a los dos lugares.

## Cómo correrlas

Primero, sin costo, comprobar que los casos son válidos y los workspaces se arman:

```bash
python3 tools/run_behavior_evals.py --dry-run
```

Con Claude Code (instala la suite en `.claude/skills/faro` de cada workspace temporal y lo ejecuta con `claude -p`). El script preaprueba sólo lectura y los scripts de la suite; las demás herramientas, incluida la escritura, siguen la configuración de permisos de Claude Code de quien la corre. Los casos que no son `readOnly` pueden escribir, siempre dentro del workspace temporal:

```bash
python3 tools/run_behavior_evals.py --case diagnostico
python3 tools/run_behavior_evals.py --tag restraint --keep-logs /tmp/faro-evals
python3 tools/run_behavior_evals.py --threshold 0.9 --out resultados.json
```

Con otro agente (por ejemplo Hermes), pasar un comando que instale la suite y procese el pedido; `{workspace}`, `{prompt}` y `{suite}` se reemplazan por cada caso, y el transcript debe mostrar las rutas `faro/<skill>/SKILL.md` que el agente leyó:

```bash
python3 tools/run_behavior_evals.py --runtime command --command "mi-agente --cwd {workspace} --skills {suite} --prompt {prompt}"
```

## Antes de confiar en un resultado

- Cada caso llama al modelo: cuesta dinero y tiempo. Empezar por un caso o una etiqueta.
- El resultado depende del modelo y la versión del agente: registrar ambos junto al resultado.
- Correrlas antes de cada release; un resultado de una versión anterior de la suite no mide la actual.
- Un caso fallido se revisa con su transcript (`--keep-logs`) antes de cambiar la suite: puede ser el caso el que está mal.
- `claude -p` debe estar logueado con la cuenta que tiene el plan o los créditos (`claude auth status`): una sesión con `/login managed key` cobra créditos de API aunque la cuenta tenga una suscripción.
- Un caso donde el agente no llegó a trabajar (sin créditos, timeout, error) sale `ERROR` y no entra en el porcentaje; llegar al límite de turnos (`--max-turns`, 12 por defecto) queda como nota. Para casos que escriben, usar `--max-turns 20`.
- Cuenta como cargada una skill que el agente pidió: `Read` de su `SKILL.md`, un comando de Bash que nombra ese `SKILL.md` o la herramienta `Skill`. Un listado (`find`, `Glob`, `ls`) no cuenta.
- Con Claude Code se carga sólo la configuración del workspace temporal (`--setting-sources project`): una suite FARO instalada en `~/.claude/skills` taparía la que se prueba. Si aun así se carga otra suite, el caso sale `ERROR`. Los resultados obtenidos antes de este cambio en una máquina con FARO global midieron la suite instalada, no la del repositorio.
