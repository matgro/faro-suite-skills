#!/usr/bin/env python3
"""Read-only checks for project files kept under context/."""
from __future__ import annotations

import hashlib
import os
import re
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from work_item_contract import ContractError, _require_headers, _table, cell

INDEX_HEADERS = ["Fecha", "Archivo", "ID", "Descripción", "Origen o destinatario"]
FILE_NAME = re.compile(
    r"(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})"
    r"_(?P<id>general|(?:RM|BUG|TEC|INC)-[0-9]{4}|(?:DF|ADR|RFC)-[0-9]{3})"
    r"_(?P<description>[a-z0-9]+(?:-[a-z0-9]+)*)_v(?P<version>[0-9]{2,})\.[a-z0-9]+"
)
DOCUMENT_SUFFIXES = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".mp3", ".wav", ".m4a", ".mp4", ".mov", ".webm", ".mkv", ".avi",
}
# Documents never live inside a work item or incident; captures and logs do.
GENERATED_DOCUMENT_SUFFIXES = {".pdf", ".doc", ".docx", ".ppt", ".pptx"}


def _walk(base: Path) -> list[Path]:
    """Return regular files below base, without following symlinks or hidden names."""
    found: list[Path] = []
    for current, directories, files in os.walk(base, followlinks=False):
        directories[:] = sorted(name for name in directories if not name.startswith("."))
        for name in sorted(files):
            path = Path(current) / name
            if not name.startswith(".") and path.is_file() and not path.is_symlink():
                found.append(path)
    return found


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _name_parts(name: str) -> tuple[str, str] | None:
    match = FILE_NAME.fullmatch(name)
    if match is None:
        return None
    try:
        date.fromisoformat(match.group("date"))
    except ValueError:
        return None
    return match.group("date"), match.group("id")


def _stale_versions(context: Path, current: Path, files: list[Path]) -> list[str]:
    """Report every version but the latest that stays directly in the deliverables folder."""
    families: dict[tuple[str, str, str], list[tuple[int, Path]]] = {}
    for path in files:
        match = FILE_NAME.fullmatch(path.name)
        if path.parent == current and match is not None:
            key = (match.group("id"), match.group("description"), path.suffix.lower())
            families.setdefault(key, []).append((int(match.group("version")), path))
    return [
        f"versión anterior fuera de versiones-anteriores: {path.relative_to(context).as_posix()}"
        for versions in families.values() if len(versions) > 1
        for _number, path in sorted(versions)[:-1]
    ]


def _duplicates(context: Path, files: list[Path]) -> list[str]:
    by_size: dict[int, list[Path]] = {}
    for path in files:
        by_size.setdefault(path.stat().st_size, []).append(path)
    groups: dict[str, list[str]] = {}
    for same_size in by_size.values():
        if len(same_size) > 1:
            for path in same_size:
                groups.setdefault(_digest(path), []).append(path.relative_to(context).as_posix())
    return [
        "archivos duplicados: " + ", ".join(sorted(paths))
        for paths in sorted(groups.values()) if len(paths) > 1
    ]


def inspect_project_files(root: Path, config: dict) -> list[str]:
    """Describe disorder as warnings; these never invalidate a workspace."""
    context = root / "context"
    if context.is_symlink() or not context.is_dir():
        return []
    policy = config["projectFiles"]
    index = root / config["workspace"]["filesIndexPath"]
    folders = [root / relative for relative in policy["directories"]]
    evidence = [root / relative for relative in policy["evidenceDirectories"]]
    previous = policy.get("previousVersionsDirectory")
    previous = root / previous if previous else None
    deliverables = previous.parent if previous else None
    free_names = [root / relative for relative in policy.get("freeNameDirectories", [])]
    sources = policy.get("sourcesDirectory")
    sources = root / sources if sources else None

    def is_source(path: Path) -> bool:
        """Files a PDF is rebuilt from: kept beside the deliverables, never indexed."""
        return sources is not None and path.is_relative_to(sources)

    warnings: list[str] = []
    stored: list[Path] = []
    for folder in folders:
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            warnings.append(f"{folder.relative_to(root).as_posix()}: debe ser un directorio regular")
        elif folder.is_dir():
            stored.extend(path for path in _walk(folder) if not is_source(path))
    misplaced = [
        path for path in _walk(context)
        if path.suffix.lower() in DOCUMENT_SUFFIXES
        and not any(path.is_relative_to(base) for base in [*folders, *evidence])
    ]
    warnings.extend(
        f"archivo fuera de lugar: {path.relative_to(root).as_posix()}" for path in misplaced
    )
    for base in evidence:
        if base.is_dir() and not base.is_symlink():
            warnings.extend(
                f"documento dentro de un expediente: {path.relative_to(root).as_posix()}"
                for path in _walk(base) if path.suffix.lower() in GENERATED_DOCUMENT_SUFFIXES
            )

    rows: list[dict[str, str]] | None = []
    if index.exists() or index.is_symlink():
        try:
            headers, rows = _table(index, "Archivos")
            _require_headers(headers, INDEX_HEADERS, index, "Archivos")
        except (ContractError, OSError, UnicodeError) as error:
            warnings.append(f"índice de archivos ilegible: {error}")
            rows = None
    indexed: dict[str, dict[str, str]] = {}
    for row in rows or []:
        relative = cell(row, "Archivo").strip("`")
        if relative in indexed:
            warnings.append(f"fila duplicada en el índice de archivos: {relative}")
        indexed[relative] = row

    names: set[str] = set()
    for path in stored:
        relative = path.relative_to(context).as_posix()
        names.add(relative)
        if path.parent not in folders and path.parent != previous:
            warnings.append(f"archivo en una subcarpeta: {relative}")
        parts = _name_parts(path.name)
        if parts is None and not any(path.is_relative_to(base) for base in free_names):
            warnings.append(f"nombre fuera de formato: {relative}")
        if rows is None:
            continue
        row = indexed.get(relative)
        if row is None:
            warnings.append(f"archivo sin fila en el índice: {relative}")
        elif parts is not None and (cell(row, "Fecha"), cell(row, "ID")) != parts:
            warnings.append(f"fecha o ID del índice no coincide con el nombre: {relative}")
    warnings.extend(
        f"fila del índice sin archivo: {relative or '(vacía)'}" for relative in indexed
        if relative not in names
    )
    if deliverables is not None:
        warnings.extend(_stale_versions(context, deliverables, stored))
    warnings.extend(_duplicates(context, [*stored, *misplaced]))
    return warnings
