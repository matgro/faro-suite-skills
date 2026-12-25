#!/usr/bin/env python3
"""Gestor de trabajo local de FARO: items en context/seguimiento/, sin servicios externos.

Cada item es un Markdown `<PREFIJO>-NNNN.md` (`LOCAL` si el perfil no declara
`local.item_prefix`) con su estado en el encabezado y un historial
que sólo crece. Es la autoridad del estado operativo cuando el perfil declara
`work_tracking.provider: LOCAL`; el expediente y el catálogo no copian ese estado.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from work_item_contract import (  # noqa: E402
    ContractError,
    catalog_lock,
    load_contract_config,
    relative_target,
    safe_atomic_write,
    utc_now,
    workspace_root,
)

PROVIDER = "LOCAL"
PROJECT = "LOCAL"
KINDS = ("RM", "BUG", "TEC", "INC", "TASK")
STATES = ("PENDING", "DOING", "DONE", "CANCELLED")
STATE_LABELS = {"PENDING": "Pendiente", "DOING": "En curso", "DONE": "Hecho", "CANCELLED": "Cancelado"}
DEFAULT_PREFIX = "LOCAL"
# FARO identifiers: an item sharing them would be mistaken for a dossier.
RESERVED_PREFIXES = {*KINDS, "DF", "SOL", "ADR", "RFC"}
PREFIX_PATTERN = re.compile(r"[A-Z][A-Z0-9]{1,9}")
ID_PATTERN = re.compile(r"([A-Z][A-Z0-9]{1,9})-[0-9]{4,}")
FARO_REF = re.compile(r"(RM|BUG|TEC|INC)-[0-9]{3,4}")
FIELDS = ("id", "tipo", "estado", "titulo", "expediente", "padre", "creado", "actualizado")
HEADER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def tracker_root_value(config: dict | None = None) -> str:
    config = config or load_contract_config()
    return config["workspace"]["localTrackerRoot"]


def item_path_value(identifier: str, config: dict | None = None) -> str:
    """Workspace-relative path that the catalog stores as the item's URL."""
    return f"{tracker_root_value(config)}/{identifier}.md"


def canonical_local_id(value: str) -> str:
    """Accept any valid prefix: items created before a prefix change stay readable."""
    match = ID_PATTERN.fullmatch(value or "")
    if not match or match.group(1) in RESERVED_PREFIXES:
        raise ContractError("ID local debe tener la forma PREFIJO-NNNN en mayúsculas, por ejemplo LOCAL-0001")
    return value


def item_prefix(metadata: str) -> str:
    """Prefix for new items, from the profile front matter; LOCAL when not declared."""
    block = re.search(r"^  local:[ \t]*\n((?:(?:    .*)?(?:\n|\Z))+)", metadata, flags=re.MULTILINE)
    found = re.findall(r"^    item_prefix:[ \t]*([^#\n]*)", block.group(1), flags=re.MULTILINE) if block else []
    if not found:
        return DEFAULT_PREFIX
    value = found[0].strip().strip("\"'")
    if len(found) != 1 or not PREFIX_PATTERN.fullmatch(value) or value in RESERVED_PREFIXES:
        raise ContractError(
            "local.item_prefix debe declararse una vez, con 2 a 10 letras mayúsculas o números, "
            f"empezar con letra y no ser un prefijo de FARO: {value!r}"
        )
    return value


def _configured_prefix(root: Path, config: dict) -> str:
    profile = relative_target(root, config["workspace"]["profilePath"], label="perfil")
    if not profile.is_file() or profile.is_symlink():
        return DEFAULT_PREFIX
    header = HEADER.match(profile.read_text(encoding="utf-8"))
    return item_prefix(header.group(1)) if header else DEFAULT_PREFIX


def validate_item_path(value: str, identifier: str, config: dict | None = None) -> str:
    canonical_local_id(identifier)
    if value != item_path_value(identifier, config):
        raise ContractError(
            f"ruta del item local debe ser exactamente {item_path_value(identifier, config)}"
        )
    return value


def _clean(value: str, label: str) -> str:
    value = " ".join((value or "").split())
    if not value or '"' in value or "|" in value:
        raise ContractError(f"{label} no puede estar vacío ni contener comillas o '|'")
    return value


def _render(meta: dict[str, str | None], history: str) -> str:
    lines = ["---"]
    for name in FIELDS:
        value = meta.get(name)
        lines.append(f'{name}: "{value}"' if name == "titulo" else f"{name}: {value or 'null'}")
    lines += ["---", "", f"# {meta['id']} — {meta['titulo']}", "", "## Historial", ""]
    return "\n".join(lines) + "\n" + history.lstrip("\n")


def _event(timestamp: str, title: str, body: str) -> str:
    return f"### {timestamp} — {title}\n\n{body.strip()}\n\n"


def parse_item(text: str, identifier: str) -> tuple[dict[str, str | None], str]:
    header = HEADER.match(text)
    if not header:
        raise ContractError(f"item local {identifier} sin encabezado válido")
    meta: dict[str, str | None] = {}
    for line in header.group(1).splitlines():
        match = re.fullmatch(r"([a-z]+):\s*(.*?)\s*", line)
        if not match or match.group(1) not in FIELDS or match.group(1) in meta:
            raise ContractError(f"item local {identifier} tiene un encabezado no canónico: {line!r}")
        value = match.group(2)
        if value.startswith('"') and value.endswith('"') and len(value) >= 2:
            value = value[1:-1]
        meta[match.group(1)] = None if value in {"null", ""} else value
    if set(meta) != set(FIELDS) or meta["id"] != identifier:
        raise ContractError(f"item local {identifier} no declara exactamente {', '.join(FIELDS)}")
    if meta["tipo"] not in KINDS or meta["estado"] not in STATES:
        raise ContractError(f"item local {identifier} con tipo o estado inválido")
    marker = "\n## Historial\n"
    if marker not in text:
        raise ContractError(f"item local {identifier} sin sección ## Historial")
    return meta, text.split(marker, 1)[1]


def _item_file(root: Path, identifier: str, config: dict) -> Path:
    return relative_target(root, item_path_value(canonical_local_id(identifier), config), label="item local")


def read_item(root: Path, identifier: str, config: dict | None = None) -> tuple[dict[str, str | None], str, bytes]:
    config = config or load_contract_config()
    path = _item_file(root, identifier, config)
    if not path.is_file() or path.is_symlink():
        raise ContractError(f"item local inexistente o no regular: {item_path_value(identifier, config)}")
    raw = path.read_bytes()
    meta, history = parse_item(raw.decode("utf-8"), identifier)
    return meta, history, raw


def readback_payload(root: Path, identifier: str, config: dict | None = None) -> tuple[bytes, dict]:
    """Canonical JSON snapshot of an item, the local equivalent of an HTTP GET."""
    meta, _history, raw = read_item(root, identifier, config)
    payload = {
        "id": meta["id"], "type": meta["tipo"], "state": meta["estado"], "project": PROJECT,
        "updatedAt": meta["actualizado"], "fileSha256": hashlib.sha256(raw).hexdigest(),
    }
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return body, payload


def _lock_target(root: Path, config: dict) -> Path:
    tracker = relative_target(root, tracker_root_value(config), label="gestor local")
    if tracker.is_symlink() or (tracker.exists() and not tracker.is_dir()):
        raise ContractError(f"gestor local no es un directorio regular: {tracker}")
    tracker.mkdir(parents=True, exist_ok=True)
    return tracker / "tablero"


def _existing_ids(root: Path, config: dict) -> list[str]:
    tracker = relative_target(root, tracker_root_value(config), label="gestor local")
    if not tracker.is_dir():
        return []
    return sorted(
        (path.stem for path in tracker.glob("*-*.md") if ID_PATTERN.fullmatch(path.stem)),
        key=lambda value: (int(value.split("-", 1)[1]), value),
    )


def create_item(
    root: Path, kind: str, title: str, *, faro_ref: str | None = None, parent: str | None = None,
    apply: bool = False,
) -> tuple[dict, str]:
    root = workspace_root(root)
    config = load_contract_config()
    if kind not in KINDS:
        raise ContractError(f"tipo local inválido: {kind}; usar {', '.join(KINDS)}")
    title = _clean(title, "título")
    if faro_ref is not None and not FARO_REF.fullmatch(faro_ref):
        raise ContractError(f"expediente FARO inválido: {faro_ref!r}")
    if kind == "TASK" and parent is None:
        raise ContractError("una TASK exige --parent con el item local de su RM/BUG/TEC")

    def build() -> tuple[dict, str, str]:
        if parent is not None:
            parent_meta, _h, _r = read_item(root, parent, config)
            if parent_meta["tipo"] not in {"RM", "BUG", "TEC"}:
                raise ContractError("el padre de una TASK debe ser un item RM, BUG o TEC")
        existing = _existing_ids(root, config)
        number = int(existing[-1].split("-", 1)[1]) + 1 if existing else 1
        identifier = f"{_configured_prefix(root, config)}-{number:04d}"
        now = utc_now()
        meta = {
            "id": identifier, "tipo": kind, "estado": "PENDING", "titulo": title,
            "expediente": faro_ref, "padre": parent, "creado": now, "actualizado": now,
        }
        detail = f"Estado inicial: {STATE_LABELS['PENDING']}."
        if faro_ref:
            detail += f" Expediente: {faro_ref}."
        return meta, identifier, _render(meta, _event(now, "Creado", detail))

    if not apply:
        meta, identifier, _text = build()
        return {"item": meta, "url": item_path_value(identifier, config)}, "dry-run"
    with catalog_lock(root, _lock_target(root, config)):
        meta, identifier, text = build()
        path = _item_file(root, identifier, config)
        if path.exists():
            raise ContractError(f"item local ya existe: {identifier}")
        safe_atomic_write(root, path, text.encode("utf-8"))
    return {"item": meta, "url": item_path_value(identifier, config)}, "applied"


def _update(root: Path, identifier: str, mutate, apply: bool) -> tuple[dict, str]:
    root = workspace_root(root)
    config = load_contract_config()

    def run() -> tuple[dict, str]:
        meta, history, _raw = read_item(root, identifier, config)
        now = utc_now()
        title, body = mutate(meta)
        meta["actualizado"] = now
        return meta, _render(meta, history.lstrip("\n") + _event(now, title, body))

    if not apply:
        meta, _text = run()
        return {"item": meta, "url": item_path_value(identifier, config)}, "dry-run"
    with catalog_lock(root, _lock_target(root, config)):
        meta, text = run()
        safe_atomic_write(root, _item_file(root, identifier, config), text.encode("utf-8"))
    return {"item": meta, "url": item_path_value(identifier, config)}, "applied"


def transition_item(root: Path, identifier: str, state: str, *, note: str | None = None, apply: bool = False) -> tuple[dict, str]:
    if state not in STATES:
        raise ContractError(f"estado local inválido: {state}; usar {', '.join(STATES)}")

    def mutate(meta: dict) -> tuple[str, str]:
        before = meta["estado"]
        if before == state:
            raise ContractError(f"{identifier} ya está en {state}")
        meta["estado"] = state
        body = f"{STATE_LABELS[before]} → {STATE_LABELS[state]}."
        return "Cambio de estado", body + (f"\n\n{note.strip()}" if note and note.strip() else "")

    return _update(root, identifier, mutate, apply)


def comment_item(root: Path, identifier: str, text: str, *, apply: bool = False) -> tuple[dict, str]:
    if not text or not text.strip():
        raise ContractError("el comentario no puede estar vacío")
    if re.search(r"^(---|## |### )", text, flags=re.MULTILINE):
        raise ContractError("el comentario no puede contener líneas que empiecen con ---, ## o ###")
    return _update(root, identifier, lambda _meta: ("Comentario", text), apply)


def list_items(root: Path, *, state: str | None = None) -> list[dict]:
    root = workspace_root(root)
    config = load_contract_config()
    items = []
    for identifier in _existing_ids(root, config):
        meta, _history, _raw = read_item(root, identifier, config)
        if state is None or meta["estado"] == state:
            items.append(meta | {"url": item_path_value(identifier, config)})
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="Crea un item local PENDING.")
    create.add_argument("--kind", required=True, choices=KINDS)
    create.add_argument("--title", required=True)
    create.add_argument("--faro-ref", help="Expediente FARO del item, por ejemplo RM-0001.")
    create.add_argument("--parent", help="Item local padre; obligatorio para TASK.")
    transition = commands.add_parser("transition", help="Cambia el estado de un item local.")
    transition.add_argument("--id", required=True)
    transition.add_argument("--to", required=True, choices=STATES)
    transition.add_argument("--note")
    comment = commands.add_parser("comment", help="Agrega un comentario al historial.")
    comment.add_argument("--id", required=True)
    group = comment.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--file", type=Path)
    show = commands.add_parser("show", help="Muestra un item local.")
    show.add_argument("--id", required=True)
    board = commands.add_parser("list", help="Lista los items locales como tablero.")
    board.add_argument("--state", choices=STATES)
    for sub in (create, transition, comment, show, board):
        sub.add_argument("--root", type=Path, default=Path.cwd())
        sub.add_argument("--json", action="store_true")
    for sub in (create, transition, comment):
        sub.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "list":
            items = list_items(args.root, state=args.state)
            if args.json:
                print(json.dumps({"items": items}, ensure_ascii=False, indent=2))
            else:
                for state in STATES:
                    group_items = [item for item in items if item["estado"] == state]
                    if group_items:
                        print(f"{STATE_LABELS[state]} ({len(group_items)})")
                        for item in group_items:
                            ref = f" [{item['expediente']}]" if item["expediente"] else ""
                            print(f"  {item['id']} {item['tipo']}{ref} — {item['titulo']}")
                if not items:
                    print("Sin items locales.")
            return 0
        if args.command == "show":
            meta, history, _raw = read_item(workspace_root(args.root), args.id)
            if args.json:
                print(json.dumps({"item": meta, "history": history.strip()}, ensure_ascii=False, indent=2))
            else:
                print(f"{meta['id']} {meta['tipo']} — {meta['titulo']} ({STATE_LABELS[str(meta['estado'])]})")
                print(history.strip())
            return 0
        if args.command == "create":
            result, mode = create_item(
                args.root, args.kind, args.title, faro_ref=args.faro_ref, parent=args.parent, apply=args.apply,
            )
        elif args.command == "transition":
            result, mode = transition_item(args.root, args.id, args.to, note=args.note, apply=args.apply)
        else:
            text = args.file.read_text(encoding="utf-8") if args.file else args.text
            result, mode = comment_item(args.root, args.id, text, apply=args.apply)
        if args.json:
            print(json.dumps({"mode": mode} | result, ensure_ascii=False, indent=2))
        else:
            item = result["item"]
            print(f"{args.command}: {mode} — {item['id']} {STATE_LABELS[str(item['estado'])]} ({result['url']})")
        return 0
    except (ContractError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
