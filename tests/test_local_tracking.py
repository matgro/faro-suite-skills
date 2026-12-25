"""Local work tracker (provider LOCAL): no service, items under context/seguimiento/."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "faro/scripts"
SPEC = importlib.util.spec_from_file_location("work_item_contract_v2_local", ROOT / "tests/test_work_item_contract_v2.py")
assert SPEC and SPEC.loader
V2 = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = V2
SPEC.loader.exec_module(V2)
CONTRACT = V2.CONTRACT
BLOCK = (ROOT / "faro/faro-int-local/assets/profile-local.yaml").read_text(encoding="utf-8")


class LocalTrackingTests(unittest.TestCase):
    tearDown = V2.WorkItemContractV2Tests.tearDown
    create_primary = V2.WorkItemContractV2Tests.create_primary
    write_valid_validation = V2.WorkItemContractV2Tests.write_valid_validation
    reserve_and_register = V2.WorkItemContractV2Tests.reserve_and_register

    def setUp(self) -> None:
        V2.WorkItemContractV2Tests.setUp(self)
        # macOS temp dirs live behind the /var -> /private/var symlink.
        self.root = self.root.resolve()

    def tracker(self, *args: str, expect: int = 0) -> dict | str:
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "local_tracker.py"), *args, "--root", str(self.root)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        return json.loads(result.stdout) if "--json" in args and expect == 0 else result.stdout + result.stderr

    def configure_local(self) -> Path:
        profile = self.root / "context/requirements/project-profile.md"
        text = profile.read_text(encoding="utf-8")
        for old, new in (
            ("  mode: PENDIENTE", "  mode: REQUIRED"), ("  provider: null", "  provider: LOCAL"),
            ("  credential_status: NO_VERIFICADO", "  credential_status: VERIFICADO"),
            ("functional_documentation:", BLOCK + "functional_documentation:"),
        ):
            text = text.replace(old, new, 1)
        profile.write_text(text, encoding="utf-8")
        return profile

    def register_local(self, identifier: str = "RM-0001") -> tuple[Path, str]:
        kind = identifier.split("-", 1)[0]
        CONTRACT.reserve_identifier(
            self.root, kind, f"test:{identifier}", identifier=identifier,
            reserved_at="2026-12-18T10:00:00-03:00", apply=True,
        )
        primary = self.create_primary(identifier)
        item = self.tracker("create", "--kind", kind, "--title", f"Pedido {identifier}", "--faro-ref", identifier, "--apply", "--json")
        local_id, url = item["item"]["id"], item["url"]
        CONTRACT.register_identifier(
            self.root, identifier, primary.relative_to(self.root).as_posix(),
            reservation_source=f"test:{identifier}", provider="LOCAL",
            external_id=local_id, external_url=url, apply=True,
        )
        return primary, local_id

    def test_cli_creates_moves_comments_and_lists_without_services(self) -> None:
        preview = self.tracker("create", "--kind", "RM", "--title", "Alta", "--json")
        self.assertEqual(preview["mode"], "dry-run")
        self.assertFalse((self.root / "context/seguimiento").exists())
        created = self.tracker("create", "--kind", "RM", "--title", "Alta de clientes", "--faro-ref", "RM-0001", "--apply", "--json")
        self.assertEqual((created["item"]["id"], created["item"]["estado"]), ("LOCAL-0001", "PENDING"))
        self.assertEqual(created["url"], "context/seguimiento/LOCAL-0001.md")
        self.tracker("create", "--kind", "TASK", "--title", "Sin padre", "--apply", expect=2)
        task = self.tracker("create", "--kind", "TASK", "--title", "Migración", "--parent", "LOCAL-0001", "--apply", "--json")
        self.assertEqual(task["item"]["id"], "LOCAL-0002")
        moved = self.tracker("transition", "--id", "LOCAL-0001", "--to", "DOING", "--note", "Arranca desarrollo", "--apply", "--json")
        self.assertEqual(moved["item"]["estado"], "DOING")
        self.tracker("transition", "--id", "LOCAL-0001", "--to", "DOING", "--apply", expect=2)
        self.tracker("comment", "--id", "LOCAL-0001", "--text", "QA iniciado.", "--apply", "--json")
        self.tracker("comment", "--id", "LOCAL-0001", "--text", "## inyectado", "--apply", expect=2)
        history = self.tracker("show", "--id", "LOCAL-0001", "--json")["history"]
        for fragment in ("— Creado", "Pendiente → En curso.", "Arranca desarrollo", "QA iniciado."):
            self.assertIn(fragment, history)
        board = self.tracker("list")
        self.assertIn("En curso (1)", board)
        self.assertIn("LOCAL-0001 RM [RM-0001] — Alta de clientes", board)
        self.assertEqual([item["id"] for item in self.tracker("list", "--state", "PENDING", "--json")["items"]], ["LOCAL-0002"])

    def test_register_validate_and_freeze_read_the_local_item(self) -> None:
        self.configure_local()
        primary, local_id = self.register_local()
        self.assertEqual(CONTRACT.validate_layout(self.root).errors, [])
        self.write_valid_validation(primary)
        with self.assertRaisesRegex(CONTRACT.ContractError, "DONE"):
            CONTRACT.freeze_work_item(self.root, "RM-0001", apply=True)
        self.tracker("transition", "--id", local_id, "--to", "DONE", "--apply", "--json")
        closure, mode = CONTRACT.freeze_work_item(self.root, "RM-0001", apply=True)
        self.assertEqual(mode, "applied")
        self.assertEqual(closure["remoteReadback"]["requestUrl"], f"context/seguimiento/{local_id}.md")
        self.assertEqual(closure["remoteReadback"]["observedState"], "DONE")
        # The closure keeps its own snapshot: later item changes do not break it.
        self.tracker("comment", "--id", local_id, "--text", "Nota posterior.", "--apply", "--json")
        self.assertEqual(CONTRACT.validate_layout(self.root).errors, [])
        readback = closure["remoteReadback"] | {"requestUrl": "https://evil.invalid/x"}
        entry = CONTRACT.validate_layout(self.root).work_items["RM-0001"]
        with self.assertRaisesRegex(CONTRACT.ContractError, "requestUrl"):
            CONTRACT._validate_remote_readback_snapshot(self.root, entry, readback, frozen=True)

    def test_local_references_are_canonical(self) -> None:
        for identifier, url in (
            ("LOCAL-0001", "context/seguimiento/LOCAL-0002.md"),
            ("LOCAL-0001", "../seguimiento/LOCAL-0001.md"),
            ("LOCAL-0001", "https://example.com/context/seguimiento/LOCAL-0001.md"),
            ("local-0001", "context/seguimiento/local-0001.md"),
            ("LOCAL-1", "context/seguimiento/LOCAL-1.md"),
        ):
            with self.subTest(identifier=identifier, url=url), self.assertRaises(CONTRACT.ContractError):
                CONTRACT.canonical_remote_id("LOCAL", identifier)
                CONTRACT._validate_provider_item_url("LOCAL", CONTRACT.validated_item_url("LOCAL", url), identifier)

    def test_item_prefix_is_configurable_and_keeps_former_items(self) -> None:
        profile = self.configure_local()
        self.register_local()
        base = profile.read_text(encoding="utf-8")

        def set_prefix(value: str) -> list:
            profile.write_text(base.replace("  local:\n", f"  local:\n    item_prefix: {value}\n", 1), encoding="utf-8")
            issues: list = []
            CONTRACT.validate_profile(self.root, CONTRACT.load_contract_config(), issues)
            return [issue.code for issue in issues]

        for invalid in ("rpg", "RM", "DF", "R", "RPG-X", ""):
            with self.subTest(invalid=invalid):
                self.assertEqual(set_prefix(invalid), ["profile-local-prefix"])
                self.tracker("create", "--kind", "RM", "--title", "No", "--apply", expect=2)
        self.assertEqual(set_prefix("RPG"), [])
        primary, local_id = self.register_local("RM-0002")
        self.assertEqual(local_id, "RPG-0002")
        self.assertEqual([item["id"] for item in self.tracker("list", "--json")["items"]], ["LOCAL-0001", "RPG-0002"])
        self.write_valid_validation(primary)
        self.tracker("transition", "--id", local_id, "--to", "DONE", "--apply", "--json")
        CONTRACT.freeze_work_item(self.root, "RM-0002", apply=True)
        self.assertEqual(CONTRACT.validate_layout(self.root).errors, [])
        with self.assertRaises(CONTRACT.ContractError):
            CONTRACT.canonical_remote_id("LOCAL", "RM-0002")

    def test_profile_requires_local_block_once(self) -> None:
        profile = self.configure_local()
        issues: list = []
        CONTRACT.validate_profile(self.root, CONTRACT.load_contract_config(), issues)
        self.assertEqual(issues, [])
        profile.write_text(profile.read_text(encoding="utf-8").replace(BLOCK, ""), encoding="utf-8")
        issues = []
        CONTRACT.validate_profile(self.root, CONTRACT.load_contract_config(), issues)
        self.assertIn("bloque local", " ".join(issue.message for issue in issues))

    def test_switch_from_jira_to_local_and_back(self) -> None:
        self.reserve_and_register("RM-0001")
        profile = self.root / "context/requirements/project-profile.md"
        profile.write_text(
            profile.read_text(encoding="utf-8").replace("functional_documentation:", BLOCK + "functional_documentation:", 1),
            encoding="utf-8",
        )
        result, mode = CONTRACT.switch_provider(self.root, "LOCAL", apply=True)
        self.assertEqual((mode, [item["id"] for item in result["pendingLink"]]), ("applied", ["RM-0001"]))
        self.assertIn("  provider: LOCAL\n  previous_providers: [JIRA]\n", profile.read_text(encoding="utf-8"))
        item = self.tracker("create", "--kind", "RM", "--title", "Pedido", "--faro-ref", "RM-0001", "--apply", "--json")
        script = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "work_item_contract.py"), "link-external", "--root", str(self.root),
             "--id", "RM-0001", "--external-provider", "LOCAL", "--external-id", "LOCAL-0001",
             "--external-url", "context/seguimiento/LOCAL-0002.md", "--apply"],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(script.returncode, 2, script.stderr)
        self.assertIn("ERROR: ruta del item local", script.stderr)
        CONTRACT.link_external(self.root, "RM-0001", "LOCAL", item["item"]["id"], item["url"], apply=True)
        report = CONTRACT.validate_layout(self.root)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.work_items["RM-0001"].provider, "LOCAL")
        CONTRACT.switch_provider(self.root, "JIRA", apply=True)
        self.assertIn("  provider: JIRA\n  previous_providers: [LOCAL]\n", profile.read_text(encoding="utf-8"))
        self.assertEqual(CONTRACT.validate_layout(self.root).errors, [])

    def test_skills_route_local_tracking(self) -> None:
        router = (ROOT / "faro/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("faro-int-local", router)
        skill = (ROOT / "faro/faro-int-local/SKILL.md").read_text(encoding="utf-8")
        for fragment in ("local_tracker.py", "context/seguimiento/", "--external-provider LOCAL", "No es `OFF`"):
            self.assertIn(fragment, skill)
        switch = (ROOT / "faro/faro-cambio-seguimiento/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("LOCAL", switch)
        init = (ROOT / "faro/faro-inicializacion/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`LOCAL`", init)


if __name__ == "__main__":
    unittest.main()
