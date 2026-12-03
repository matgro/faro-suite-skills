#!/usr/bin/env python3
"""Copy a Jira Cloud project to an existing Plane project and verify the result.

export  read Jira into the work directory
plan    read both sides and show what would be written
apply   write to Plane; resumable, adds only what is missing and never deletes
verify  compare both sides and write mapping.json for work_item_contract.py

Jira is never modified. Credentials come only from the agent environment.
"""
from __future__ import annotations

import argparse
import base64
import collections
import html
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from work_item_contract import (  # noqa: E402
    PLANE_CLOUD_API, ContractError, _NoRedirect, _plane_project_location, _service_root,
)

SOURCE = "jira"
FIELDS = (
    "summary,description,status,priority,labels,issuetype,created,updated,resolutiondate,"
    "parent,issuelinks,attachment,assignee,duedate"
)
PRIORITIES = {
    "highest": "urgent", "high": "high", "medium": "medium", "low": "low", "lowest": "low",
}
GROUPS = {"new": "unstarted", "indeterminate": "started", "done": "completed"}
MODULE_STATUS = {"new": "planned", "indeterminate": "in-progress", "done": "completed"}
LABEL_COLOR = "#2563EB"
TITLE_LIMIT = 255


class MigrationError(RuntimeError):
    pass


class Conflict(Exception):
    def __init__(self, payload: object) -> None:
        super().__init__("409")
        self.payload = payload


class Client:
    """Small JSON client: paced, bounded retries, no redirects, no secrets in errors."""

    def __init__(self, base: str, headers: dict[str, str], pause: float = 0.0) -> None:
        self.base, self.pause, self.last = base.rstrip("/"), pause, 0.0
        self.headers = headers | {
            "Accept": "application/json", "Content-Type": "application/json",
            # Some proxies reject Python's default agent.
            "User-Agent": "jira-plane-migration/1.0",
        }

    def call(self, method: str, path: str, body: object = None) -> object:
        data = None if body is None else json.dumps(body).encode("utf-8")
        failure = ""
        for attempt in range(8):
            time.sleep(max(0.0, self.pause - (time.monotonic() - self.last)))
            request = Request(self.base + path, data=data, method=method, headers=self.headers)
            try:
                with build_opener(_NoRedirect).open(request, timeout=60) as response:
                    raw = response.read()
                return json.loads(raw) if raw else None
            except HTTPError as error:
                text = error.read().decode("utf-8", "replace")
                if error.code == 409:
                    try:
                        raise Conflict(json.loads(text)) from None
                    except ValueError:
                        raise Conflict(None) from None
                if error.code != 429 and error.code < 500:
                    raise MigrationError(f"{method} {path} respondió {error.code}: {text[:300]}") from None
                failure = f"HTTP {error.code}"
                after = error.headers.get("Retry-After") or ""
                wait = min(int(after), 120) if after.isdigit() else 20
            except (URLError, TimeoutError, OSError) as error:
                # A lost response may have been applied; external_id turns the retry into a 409.
                failure, wait = type(error).__name__, min(5 * (attempt + 1), 30)
            finally:
                self.last = time.monotonic()
            if attempt < 7:
                time.sleep(wait)
        raise MigrationError(f"{method} {path} falló tras varios reintentos: {failure}")

    def rows(self, path: str) -> list[dict]:
        result: list[dict] = []
        cursor = ""
        while True:
            page = self.call("GET", f"{path}?per_page=100" + (f"&cursor={quote(cursor)}" if cursor else ""))
            if isinstance(page, list):
                return page
            result += page["results"]
            if not page.get("next_page_results"):
                return result
            cursor = page["next_cursor"]


def jira_client(config: dict) -> Client:
    def variable(name: str) -> str:
        value = (os.environ.get(name) or os.environ.get(f"ATREST_{name}") or "").strip()
        if not value:
            raise MigrationError(f"falta {name} en el entorno global del agente")
        return value

    base = variable("JIRA_BASE_URL")
    if _service_root(base, "JIRA_BASE_URL") != _service_root(config["jira_base_url"], "jira_base_url"):
        raise MigrationError("JIRA_BASE_URL autorizado no coincide con jira_base_url")
    token = base64.b64encode(f"{variable('JIRA_EMAIL')}:{variable('JIRA_API_TOKEN')}".encode()).decode()
    return Client(base, {"Authorization": f"Basic {token}"})


def plane_client(config: dict) -> tuple[Client, dict[str, str]]:
    key = os.environ.get("PLANE_API_KEY", "").strip()
    if not key:
        raise MigrationError("falta PLANE_API_KEY en el entorno global del agente")
    target = _plane_project_location(config["plane_project_url"])
    base = os.environ.get("PLANE_BASE_URL", "").strip() or PLANE_CLOUD_API
    if _service_root(base, "PLANE_BASE_URL") != _service_root(target["apiRoot"], "plane_project_url"):
        raise MigrationError("PLANE_BASE_URL autorizado no coincide con plane_project_url")
    root = f"{target['apiRoot']}/api/v1/workspaces/{quote(target['workspace'], safe='')}"
    return Client(root, {"X-API-Key": key}, pause=1.1), target


def number(key: str) -> int:
    return int(key.rsplit("-", 1)[1])


def link(url: str, label: str) -> str:
    if not re.match(r"(?i)(https?://|mailto:)", url or ""):
        return label
    return f'<a href="{html.escape(url)}">{label}</a>'


def adf(node: object) -> str:
    """Atlassian Document Format to HTML; unknown nodes keep their inner text."""
    if not node:
        return ""
    if isinstance(node, str):
        return f"<p>{html.escape(node)}</p>"
    kind, attrs = node.get("type"), node.get("attrs") or {}
    inner = "".join(adf(child) for child in node.get("content") or [])
    if kind == "text":
        text = html.escape(node.get("text", ""))
        tags = {"strong": "strong", "em": "em", "code": "code", "strike": "s", "underline": "u"}
        for mark in node.get("marks") or []:
            if mark.get("type") in tags:
                text = f"<{tags[mark['type']]}>{text}</{tags[mark['type']]}>"
            elif mark.get("type") == "link":
                text = link((mark.get("attrs") or {}).get("href", ""), text)
        return text
    simple = {
        "paragraph": "p", "bulletList": "ul", "orderedList": "ol", "listItem": "li", "taskList": "ul",
        "blockquote": "blockquote", "panel": "blockquote", "table": "table", "tableRow": "tr",
        "tableHeader": "th", "tableCell": "td",
    }
    if kind in simple:
        return f"<{simple[kind]}>{inner}</{simple[kind]}>"
    if kind == "heading":
        level = min(max(int(attrs.get("level", 3)), 1), 6)
        return f"<h{level}>{inner}</h{level}>"
    if kind == "codeBlock":
        return f"<pre><code>{inner}</code></pre>"
    if kind == "hardBreak":
        return "<br>"
    if kind == "rule":
        return "<hr>"
    if kind == "taskItem":
        return f"<li>{'☑' if attrs.get('state') == 'DONE' else '☐'} {inner}</li>"
    if kind in ("mention", "status", "emoji"):
        return html.escape(attrs.get("text") or attrs.get("shortName") or "")
    if kind == "date":
        return time.strftime("%Y-%m-%d", time.gmtime(int(attrs.get("timestamp", 0)) / 1000))
    if kind in ("inlineCard", "blockCard", "embedCard"):
        return link(attrs.get("url", ""), html.escape(attrs.get("url", "")))
    if kind == "expand":
        return f"<p><strong>{html.escape(attrs.get('title', ''))}</strong></p>{inner}"
    if kind == "media":
        return f"<p><em>[Adjunto en Jira: {html.escape(attrs.get('alt') or 'archivo')}]</em></p>"
    return inner


def field_text(value: object) -> str:
    if isinstance(value, list):
        return ", ".join(filter(None, map(field_text, value)))
    if isinstance(value, dict):
        return str(value.get("value") or value.get("displayName") or value.get("name") or plain(adf(value)))
    return "" if value is None else str(value)


def description(issue: dict, config: dict) -> str:
    fields, key = issue["fields"], issue["key"]
    browse = config["jira_base_url"].rstrip("/") + "/browse/"
    day = lambda value: (value or "")[:10]  # noqa: E731
    head = (
        f"Migrada desde Jira {link(browse + key, key)} ({html.escape(fields['issuetype']['name'])}). "
        f"Estado original: {html.escape(fields['status']['name'])}. Creada: {day(fields['created'])}. "
        f"Última actualización: {day(fields['updated'])}"
        + (f". Resuelta: {day(fields['resolutiondate'])}" if fields.get("resolutiondate") else "") + "."
    )
    for name, label in config["custom_fields"].items():
        text = field_text(fields.get(name))
        head += f" {html.escape(label)}: {html.escape(text)}." if text else ""
    result = f"<p><em>{head}</em></p>"
    relations = []
    for item in fields.get("issuelinks") or []:
        side = "outward" if "outwardIssue" in item else "inward"
        other = item[f"{side}Issue"]["key"]
        relations.append(f"{html.escape(item['type'][side])} {link(browse + other, other)}")
    if relations:
        result += f"<p><em>Vínculos en Jira: {'; '.join(relations)}.</em></p>"
    files = [
        link(item.get("content", ""), html.escape(item.get("filename", "archivo")))
        for item in fields.get("attachment") or []
    ]
    if files:
        result += f"<p><em>Adjuntos que quedan en Jira: {'; '.join(files)}.</em></p>"
    if len(fields["summary"]) > TITLE_LIMIT:
        result += f"<p><strong>{html.escape(fields['summary'])}</strong></p>"
    return result + "<hr>" + adf(fields.get("description"))


def comment_body(comment: dict) -> str:
    author = html.escape((comment.get("author") or {}).get("displayName") or "Autor desconocido")
    moment = comment["created"][:16].replace("T", " ")
    return f"<p><em>{author} · {moment} (Jira)</em></p>" + adf(comment.get("body"))


def plain(value: str | None) -> str:
    return re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", value or "")))


def is_epic(issue: dict) -> bool:
    kind = issue["fields"]["issuetype"]
    return kind.get("hierarchyLevel") == 1 or kind["name"].casefold() in {"epic", "épica", "epica"}


def parent_key(issue: dict) -> str | None:
    return (issue["fields"].get("parent") or {}).get("key")


def labels_of(issue: dict, config: dict) -> list[str]:
    values = [item for item in issue["fields"].get("labels") or [] if item not in config["skip_labels"]]
    extra = config["type_labels"].get(issue["fields"]["issuetype"]["name"])
    return list(dict.fromkeys(values + ([extra] if extra else [])))


def priority_of(issue: dict) -> str:
    return PRIORITIES.get(((issue["fields"].get("priority") or {}).get("name") or "").casefold(), "none")


def export(config: dict, output: Path) -> None:
    client = jira_client(config)
    issues: list[dict] = []
    token = None
    while True:
        query = {"jql": f'project = "{config["jira_project"]}" ORDER BY key ASC', "maxResults": 100,
                 "fields": ",".join([FIELDS, *config["custom_fields"]])}
        page = client.call("GET", "/rest/api/3/search/jql?" + urlencode(query | ({"nextPageToken": token} if token else {})))
        issues += page["issues"]
        token = page.get("nextPageToken")
        if not token:
            break
    if not issues:
        raise MigrationError("Jira no devolvió incidencias: comprobar proyecto y permisos")
    for issue in issues:
        comments: list[dict] = []
        while True:
            page = client.call("GET", f"/rest/api/3/issue/{issue['key']}/comment?" + urlencode(
                {"startAt": len(comments), "maxResults": 100, "orderBy": "created"}))
            comments += page["comments"]
            if not page["comments"] or len(comments) >= page["total"]:
                break
        issue["comments"] = comments
    issues.sort(key=lambda issue: number(issue["key"]))
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(issues, handle, ensure_ascii=False)
    print(f"Exportadas {len(issues)} incidencias y {sum(len(i['comments']) for i in issues)} comentarios.")


class Migration:
    def __init__(self, config: dict, issues: list[dict], client: Client, target: dict[str, str]) -> None:
        self.config, self.issues, self.client, self.target = config, issues, client, target
        self.path = f"/projects/{target['project']}"
        self.project = client.call("GET", f"{self.path}/")
        self.states = sorted(
            client.rows(f"{self.path}/states/"), key=lambda item: (not item.get("default"), item.get("sequence", 0)),
        )
        self.labels = {item["name"]: item["id"] for item in client.rows(f"{self.path}/labels/")}
        self.existing = client.rows(f"{self.path}/work-items/")
        self.done = {item["external_id"]: item for item in self.existing if item.get("external_source") == SOURCE}
        self.foreign = [item for item in self.existing if item.get("external_source") != SOURCE]
        numbers = {number(issue["key"]) for issue in issues}
        self.gaps = [n for n in range(1, max(numbers)) if n not in numbers] if config["keep_numbering"] else []
        self.members: dict[str, str] = {}
        if config["user_map"]:
            for member in client.rows("/members/"):
                person = member["member"] if isinstance(member.get("member"), dict) else member
                self.members[(person.get("email") or "").casefold()] = person["id"]

    def state_of(self, issue: dict) -> str | None:
        status = issue["fields"]["status"]
        wanted = self.config["status_map"].get(status["name"])
        group = GROUPS.get((status.get("statusCategory") or {}).get("key"))
        for state in self.states:
            if (state["name"] == wanted) if wanted else (state["group"] == group):
                return state["id"]
        return None

    def assignee_of(self, issue: dict) -> str | None:
        person = issue["fields"].get("assignee") or {}
        for key in ("accountId", "emailAddress", "displayName"):
            email = self.config["user_map"].get(person.get(key))
            if email:
                return self.members.get(email.casefold())
        return None

    def blockers(self) -> list[str]:
        result = []
        missing = sorted({i["fields"]["status"]["name"] for i in self.issues if not self.state_of(i)})
        if missing:
            result.append(f"estados sin equivalente en Plane: {', '.join(missing)}")
        unknown = sorted(e for e in self.config["user_map"].values() if e.casefold() not in self.members)
        if unknown:
            result.append(f"user_map apunta a {len(unknown)} persona(s) que no son miembros del workspace")
        if self.config["epics_as_modules"] and not self.project.get("module_view", True) and any(map(is_epic, self.issues)):
            result.append("el proyecto de Plane tiene los módulos desactivados")
        if self.config["keep_numbering"]:
            if self.foreign:
                result.append(f"Plane ya tiene {len(self.foreign)} item(s) ajenos: no se puede conservar la numeración")
            if self.project["identifier"] != self.config["jira_project"]:
                result.append(f"el identificador de Plane es {self.project['identifier']}, no {self.config['jira_project']}")
        return result

    def plan(self) -> int:
        names = {state["id"]: state["name"] for state in self.states}
        print(f"{self.config['jira_project']} → {self.project['name']} [{self.project['identifier']}]")
        statuses = collections.Counter(
            (i["fields"]["status"]["name"], names.get(self.state_of(i), "SIN EQUIVALENTE")) for i in self.issues)
        for (old, new), count in sorted(statuses.items()):
            print(f"  estado {old} → {new}: {count}")
        for kind, count in sorted(collections.Counter(i["fields"]["issuetype"]["name"] for i in self.issues).items()):
            print(f"  tipo {kind} → etiqueta {self.config['type_labels'].get(kind, 'ninguna')}: {count}")
        unassigned = {i["fields"]["assignee"].get("displayName", "?") for i in self.issues
                      if i["fields"].get("assignee") and not self.assignee_of(i)}
        keys = {i["key"] for i in self.issues}
        print(f"  incidencias: {len(self.issues)} ({len(keys & set(self.done))} ya copiadas)")
        print(f"  comentarios: {sum(len(i['comments']) for i in self.issues)}")
        print(f"  con tarea padre: {sum(parent_key(i) in keys for i in self.issues)}")
        print(f"  épicas: {sum(map(is_epic, self.issues))}; como módulos: {'sí' if self.config['epics_as_modules'] else 'no'}")
        print(f"  reservas para huecos de numeración: {len(self.gaps)} {self.gaps}")
        print(f"  etiquetas: {', '.join(sorted({n for i in self.issues for n in labels_of(i, self.config)})) or 'ninguna'}")
        print(f"  adjuntos que quedan sólo en Jira: {sum(len(i['fields'].get('attachment') or []) for i in self.issues)}")
        print(f"  quedarán sin asignar: {', '.join(sorted(unassigned)) or 'nadie'}")
        print(f"  títulos a recortar: {sum(len(i['fields']['summary']) > TITLE_LIMIT for i in self.issues)}")
        blockers = self.blockers()
        for blocker in blockers:
            print(f"BLOQUEO: {blocker}")
        return 1 if blockers else 0

    def create(self, key: str, expected: int | None, payload: dict) -> dict:
        try:
            item = self.client.call("POST", f"{self.path}/work-items/", payload | {"external_source": SOURCE, "external_id": key})
        except Conflict as conflict:
            identifier = conflict.payload.get("id") if isinstance(conflict.payload, dict) else None
            if not identifier:
                raise MigrationError(f"Plane rechazó {key} por conflicto sin indicar el item existente") from None
            item = self.client.call("GET", f"{self.path}/work-items/{identifier}/")
        self.done[key] = item
        if expected is not None and item["sequence_id"] != expected:
            raise MigrationError(f"numeración desalineada: {key} quedó como {item['sequence_id']}; detenido para revisar")
        return item

    def apply(self) -> None:
        blockers = self.blockers()
        if blockers:
            raise MigrationError("; ".join(blockers))
        for name in sorted({n for i in self.issues for n in labels_of(i, self.config)} - set(self.labels)):
            try:
                self.labels[name] = self.client.call("POST", f"{self.path}/labels/", {"name": name, "color": LABEL_COLOR})["id"]
            except Conflict:
                self.labels = {item["name"]: item["id"] for item in self.client.rows(f"{self.path}/labels/")}
                if name not in self.labels:
                    raise MigrationError(f"no se pudo crear la etiqueta {name}") from None
        cancelled = next((s["id"] for s in self.states if s["group"] == "cancelled"), None)
        if self.gaps and not cancelled:
            raise MigrationError("hacen falta reservas y el proyecto no tiene un estado cancelado")
        gaps = list(self.gaps)
        for issue in self.issues:
            fields, key = issue["fields"], issue["key"]
            while gaps and gaps[0] < number(key):
                gap = gaps.pop(0)
                if f"gap-{gap}" not in self.done:
                    self.create(f"gap-{gap}", gap, {
                        "name": f"(Reservado) {self.config['jira_project']}-{gap} no existe en Jira",
                        "description_html": "<p>Creada sólo para conservar la numeración de Jira.</p>",
                        "state": cancelled, "priority": "none",
                    })
            fresh = key not in self.done
            if fresh:
                person = self.assignee_of(issue)
                self.create(key, number(key) if self.config["keep_numbering"] else None, {
                    "name": fields["summary"][:TITLE_LIMIT],
                    "description_html": description(issue, self.config),
                    "state": self.state_of(issue), "priority": priority_of(issue),
                    "labels": [self.labels[name] for name in labels_of(issue, self.config)],
                    **({"assignees": [person]} if person else {}),
                    **({"target_date": fields["duedate"]} if fields.get("duedate") else {}),
                })
            if issue["comments"]:
                path = f"{self.path}/work-items/{self.done[key]['id']}/comments/"
                have = {item.get("external_id") for item in self.client.rows(path)}
                for comment in issue["comments"]:
                    if comment["id"] not in have:
                        try:
                            self.client.call("POST", path, {
                                "comment_html": comment_body(comment), "external_source": SOURCE, "external_id": comment["id"],
                            })
                        except Conflict:
                            pass  # Already stored by an earlier attempt.
            print(f"ok {key}", flush=True)
        for issue in self.issues:
            parent = self.done.get(parent_key(issue) or "")
            item = self.done[issue["key"]]
            if parent and not item.get("parent"):
                self.client.call("PATCH", f"{self.path}/work-items/{item['id']}/", {"parent": parent["id"]})
        if self.config["epics_as_modules"]:
            self.modules(write=True)
        print("Copia terminada; falta verificar.")

    def modules(self, *, write: bool) -> list[str]:
        problems = []
        epics = [issue for issue in self.issues if is_epic(issue)]
        found = {item["name"]: item for item in self.client.rows(f"{self.path}/modules/")} if epics else {}
        repeated = [n for n, c in collections.Counter(e["fields"]["summary"].strip() for e in epics).items() if c > 1]
        for epic in epics:
            name = epic["fields"]["summary"].strip()
            name = (f"{epic['key']} {name}" if name in repeated else name)[:TITLE_LIMIT]
            children = [i["key"] for i in self.issues if parent_key(i) == epic["key"]] or [epic["key"]]
            wanted = {self.done[key]["id"] for key in children if key in self.done}
            if name not in found:
                if not write:
                    problems.append(f"falta el módulo de {epic['key']}")
                    continue
                category = (epic["fields"]["status"].get("statusCategory") or {}).get("key")
                found[name] = self.client.call("POST", f"{self.path}/modules/", {
                    "name": name, "description": f"Épica {epic['key']} de Jira",
                    "status": MODULE_STATUS.get(category, "planned"),
                })
            path = f"{self.path}/modules/{found[name]['id']}/module-issues/"
            missing = wanted - {item["id"] for item in self.client.rows(path)}
            if missing and write:
                self.client.call("POST", path, {"issues": sorted(missing)})
            elif missing:
                problems.append(f"módulo de {epic['key']}: faltan {len(missing)} item(s)")
        return problems

    def verify(self, output: Path) -> int:
        names = {value: key for key, value in self.labels.items()}
        problems, absent, comments, mapping = [], 0, 0, {}
        for issue in self.issues:
            fields, key, item = issue["fields"], issue["key"], self.done.get(issue["key"])
            if not item:
                absent += 1
                problems.append(f"{key}: FALTA")
                continue
            stored = {c.get("external_id") for c in self.client.rows(f"{self.path}/work-items/{item['id']}/comments/")}
            comments += len(issue["comments"])
            parent = self.done.get(parent_key(issue) or "")
            checks = {
                "número": not self.config["keep_numbering"] or item["sequence_id"] == number(key),
                "título": item["name"].strip() == fields["summary"][:TITLE_LIMIT].strip(),
                "descripción": plain(item.get("description_html")) == plain(description(issue, self.config)),
                "estado": item["state"] == self.state_of(issue),
                "prioridad": item["priority"] == priority_of(issue),
                "etiquetas": set(labels_of(issue, self.config)) <= {names.get(value) for value in item["labels"]},
                "comentarios": {c["id"] for c in issue["comments"]} <= stored,
                "padre": not parent or item.get("parent") == parent["id"],
            }
            failed = [name for name, ok in checks.items() if not ok]
            if failed:
                problems.append(f"{key}: {', '.join(failed)}")
            identifier = f"{self.project['identifier']}-{item['sequence_id']}"
            mapping[key] = {"id": identifier, "url": f"{self.target['webRoot']}/{self.target['workspace']}/browse/{identifier}/"}
        if self.config["epics_as_modules"] and not absent:
            problems += self.modules(write=False)
        print(f"Verificadas {len(self.issues)} incidencias y {comments} comentarios; diferencias: {len(problems)}")
        for problem in problems:
            print(f"  {problem}")
        output.unlink(missing_ok=True)
        if not absent:
            output.write_text(json.dumps({
                "schemaVersion": 1, "sourceProvider": "JIRA", "targetProvider": "PLANE",
                "sourceProject": self.config["jira_project"], "targetProjectUrl": self.config["plane_project_url"],
                "differences": problems, "items": mapping,
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"Mapa de items: {output}")
        return 1 if problems else 0


def load_config(path: Path) -> dict:
    defaults = json.loads((Path(__file__).resolve().parents[1] / "assets/migration.json").read_text(encoding="utf-8"))
    config = json.loads(path.read_text(encoding="utf-8"))
    unknown = set(config) - set(defaults)
    if unknown:
        raise MigrationError(f"configuración con claves desconocidas: {', '.join(sorted(unknown))}")
    for key in ("jira_base_url", "jira_project", "plane_project_url"):
        if not config.get(key) or config[key] == defaults[key]:
            raise MigrationError(f"completar {key}")
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", config["jira_project"]):
        raise MigrationError("jira_project debe ser una clave de proyecto en mayúsculas")
    return defaults | config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("export", "plan", "apply", "verify"))
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True, help="Carpeta temporal privada, fuera de repositorios.")
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        args.work_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        data = args.work_dir / "jira-export.json"
        if args.command == "export":
            export(config, data)
            return 0
        if not data.is_file():
            raise MigrationError("ejecutar export primero")
        migration = Migration(config, json.loads(data.read_text(encoding="utf-8")), *plane_client(config))
        if args.command == "plan":
            return migration.plan()
        if args.command == "apply":
            migration.apply()
            return 0
        return migration.verify(args.work_dir / "mapping.json")
    except (MigrationError, ContractError, OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
