"""Offline tests for the Jira to Plane copy, using an in-memory Plane."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "jira_to_plane", ROOT / "faro/faro-migracion-jira-plane/scripts/jira_to_plane.py",
)
MIGRATION = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MIGRATION
SPEC.loader.exec_module(MIGRATION)

PROJECT = "4af68566-94a4-4eb3-94aa-50dc9427067b"
BASE = f"/projects/{PROJECT}"


def issue(number: int, *, kind: str = "Tarea", category: str = "new", parent: int | None = None, comments: int = 0) -> dict:
    return {
        "key": f"SHOP-{number}",
        "fields": {
            "summary": f"Item {number} ", "issuetype": {"name": kind}, "priority": {"name": "High"},
            "status": {"name": category, "statusCategory": {"key": category}}, "labels": ["web"],
            "created": "2026-01-01T10:00:00", "updated": "2026-01-02T10:00:00",
            "description": {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "<b> & c"}]}]},
            **({"parent": {"key": f"SHOP-{parent}"}} if parent else {}),
        },
        "comments": [
            {"id": f"{number}-{index}", "created": "2026-01-01T10:00:00", "author": {"displayName": "Ana"}, "body": "ok"}
            for index in range(comments)
        ],
    }


class FakePlane:
    def __init__(self) -> None:
        self.data = {
            f"{BASE}/states/": [
                {"id": group, "name": group, "group": group, "sequence": index}
                for index, group in enumerate(("unstarted", "started", "completed", "cancelled"))
            ],
            f"{BASE}/labels/": [], f"{BASE}/work-items/": [], f"{BASE}/modules/": [],
        }
        self.sequence, self.writes, self.fail_at = 0, 0, None

    def rows(self, path: str) -> list[dict]:
        return list(self.data.get(path, []))

    def call(self, method: str, path: str, body: object = None) -> object:
        if method == "GET":
            if path == f"{BASE}/":
                return {"name": "Shop", "identifier": "SHOP", "module_view": True}
            return next(item for item in self.data[f"{BASE}/work-items/"] if path.endswith(f"/{item['id']}/"))
        self.writes += 1
        if self.writes == self.fail_at:
            raise MIGRATION.MigrationError("corte")
        if method == "PATCH":
            item = next(item for item in self.data[f"{BASE}/work-items/"] if path.endswith(f"/{item['id']}/"))
            item.update(body)
            return item
        if path.endswith("/module-issues/"):
            self.data.setdefault(path, []).extend({"id": value} for value in body["issues"])
            return None
        rows = self.data.setdefault(path, [])
        for row in rows:
            if body.get("external_id") and row.get("external_id") == body["external_id"]:
                raise MIGRATION.Conflict({"id": row["id"]})
        item = dict(body, id=f"id-{self.writes}")
        if path == f"{BASE}/work-items/":
            self.sequence += 1
            item |= {"sequence_id": self.sequence, "name": body["name"].strip(), "labels": body.get("labels", [])}
        rows.append(item)
        return item


class JiraPlaneMigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        path = self.root / "migration.json"
        path.write_text(json.dumps({
            "jira_base_url": "https://acme.atlassian.net", "jira_project": "SHOP",
            "plane_project_url": f"https://plane.example.com/acme/projects/{PROJECT}/",
            "type_labels": {"Error": "bug"},
        }), encoding="utf-8")
        self.config = MIGRATION.load_config(path)
        self.plane = FakePlane()
        # SHOP-3 does not exist in Jira.
        self.issues = [
            issue(1, kind="Epic", category="done"), issue(2, parent=1, comments=2),
            issue(4, kind="Error", category="done", parent=1, comments=1),
        ]

    def run_step(self, name: str, *arguments):
        migration = MIGRATION.Migration(
            self.config, self.issues, self.plane, MIGRATION._plane_project_location(self.config["plane_project_url"]),
        )
        self.output = io.StringIO()
        with contextlib.redirect_stdout(self.output):
            return getattr(migration, name)(*arguments)

    def test_plan_is_read_only_and_apply_verifies_clean(self) -> None:
        self.assertEqual(self.run_step("plan"), 0)
        self.assertEqual(self.plane.writes, 0)
        self.run_step("apply")
        mapping = self.root / "mapping.json"
        self.assertEqual(self.run_step("verify", mapping), 0, self.output.getvalue())
        items = {item["external_id"]: item for item in self.plane.data[f"{BASE}/work-items/"]}
        self.assertEqual({key: item["sequence_id"] for key, item in items.items()},
                         {"SHOP-1": 1, "SHOP-2": 2, "gap-3": 3, "SHOP-4": 4})
        self.assertEqual(items["SHOP-4"]["parent"], items["SHOP-1"]["id"])
        self.assertIn("&lt;b&gt; &amp; c", items["SHOP-2"]["description_html"])
        module = self.plane.data[f"{BASE}/modules/"][0]
        self.assertEqual(module["status"], "completed")
        data = json.loads(mapping.read_text(encoding="utf-8"))
        self.assertEqual(set(data["items"]), {"SHOP-1", "SHOP-2", "SHOP-4"})
        self.assertEqual(data["items"]["SHOP-4"]["url"], "https://plane.example.com/acme/browse/SHOP-4/")

    def test_interruption_at_any_write_resumes_without_duplicates(self) -> None:
        self.run_step("apply")
        total = self.plane.writes
        for position in range(1, total + 1):
            with self.subTest(position=position):
                self.plane = FakePlane()
                self.plane.fail_at = position
                with self.assertRaises(MIGRATION.MigrationError):
                    self.run_step("apply")
                self.run_step("apply")
                self.assertEqual(self.run_step("verify", self.root / "mapping.json"), 0, self.output.getvalue())
                self.assertEqual(len(self.plane.data[f"{BASE}/work-items/"]), 4)
                self.assertEqual(sum(len(v) for k, v in self.plane.data.items() if k.endswith("/comments/")), 3)

    def test_blockers_stop_before_writing(self) -> None:
        self.plane.data[f"{BASE}/work-items/"].append({"id": "x", "sequence_id": 1, "name": "Ajeno"})
        self.assertEqual(self.run_step("plan"), 1)
        with self.assertRaisesRegex(MIGRATION.MigrationError, "ajenos"):
            self.run_step("apply")
        self.assertEqual(self.plane.writes, 0)

    def test_number_mismatch_stops_after_first_item(self) -> None:
        self.plane.sequence = 7
        with self.assertRaisesRegex(MIGRATION.MigrationError, "numeración desalineada"):
            self.run_step("apply")
        self.assertEqual(len(self.plane.data[f"{BASE}/work-items/"]), 1)

    def test_verify_reports_differences_and_missing_items_have_no_mapping(self) -> None:
        self.run_step("apply")
        mapping = self.root / "mapping.json"
        items = self.plane.data[f"{BASE}/work-items/"]
        items[1]["state"] = "completed"
        self.assertEqual(self.run_step("verify", mapping), 1)
        self.assertIn("SHOP-2: estado", self.output.getvalue())
        self.assertTrue(mapping.exists())
        items.pop()
        self.assertEqual(self.run_step("verify", mapping), 1)
        self.assertFalse(mapping.exists())

    def test_credentials_are_bound_to_confirmed_hosts(self) -> None:
        jira = {"JIRA_BASE_URL": "https://evil.invalid", "JIRA_EMAIL": "a", "JIRA_API_TOKEN": "b"}
        with mock.patch.dict("os.environ", jira, clear=True), self.assertRaisesRegex(MIGRATION.MigrationError, "JIRA_BASE_URL"):
            MIGRATION.jira_client(self.config)
        for extra in ({}, {"PLANE_BASE_URL": "https://evil.invalid"}):
            with mock.patch.dict("os.environ", {"PLANE_API_KEY": "k"} | extra, clear=True):
                with self.assertRaisesRegex(MIGRATION.MigrationError, "PLANE_BASE_URL"):
                    MIGRATION.plane_client(self.config)

    def test_client_retries_transient_errors_and_hides_the_key(self) -> None:
        client = MIGRATION.Client("https://plane.example.com", {"X-API-Key": "secret"})
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'{"ok": true}'
        limited = HTTPError("https://plane.example.com", 429, "", {"Retry-After": "3"}, io.BytesIO(b""))
        denied = HTTPError("https://plane.example.com", 403, "", {}, io.BytesIO(b"no"))
        with mock.patch.object(MIGRATION, "build_opener") as opener, mock.patch.object(MIGRATION.time, "sleep") as sleep:
            opener.return_value.open.side_effect = [limited, URLError("down"), response]
            self.assertEqual(client.call("GET", "/x"), {"ok": True})
            sleep.assert_any_call(3)
            opener.return_value.open.side_effect = [denied]
            with self.assertRaises(MIGRATION.MigrationError) as caught:
                client.call("GET", "/x")
        self.assertNotIn("secret", str(caught.exception))

    def test_unsafe_links_lose_their_target_and_custom_fields_are_kept(self) -> None:
        node = {"type": "text", "text": "x", "marks": [{"type": "link", "attrs": {"href": "javascript:alert(1)"}}]}
        self.assertEqual(MIGRATION.adf(node), "x")
        self.issues[0]["fields"]["customfield_1"] = [{"value": "Perfil"}]
        self.assertIn("Módulo: Perfil.", MIGRATION.description(self.issues[0], self.config | {"custom_fields": {"customfield_1": "Módulo"}}))

    def test_skills_ask_before_migrating_and_never_touch_jira(self) -> None:
        switch = (ROOT / "faro/faro-cambio-seguimiento/SKILL.md").read_text(encoding="utf-8")
        copy = (ROOT / "faro/faro-migracion-jira-plane/SKILL.md").read_text(encoding="utf-8")
        for guard in ("Preguntar siempre", "autorización específica", "switch-provider", "previous_providers"):
            self.assertIn(guard, switch)
        self.assertIn("No modificar, cerrar ni borrar nada en Jira", copy)
        self.assertIn("no declarar éxito sin `verify`", copy)


if __name__ == "__main__":
    unittest.main()
