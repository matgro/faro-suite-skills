"""Offline tests for the Plane provider; no request reaches a real service."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("plane_contract", ROOT / "faro/scripts/work_item_contract.py")
CONTRACT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CONTRACT
SPEC.loader.exec_module(CONTRACT)

PROJECT = "4af68566-94a4-4eb3-94aa-50dc9427067b"
CLOUD = f"https://app.plane.so/acme/projects/{PROJECT}/issues/"
ITEM = "https://app.plane.so/acme/browse/SHOP-42/"
BLOCK = (ROOT / "faro/faro-int-plane/assets/profile-plane.yaml").read_text(encoding="utf-8")


class PlaneTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.profile = self.root / "context/requirements/project-profile.md"
        self.profile.parent.mkdir(parents=True)
        self.configure()

    def configure(self, project_url: str = CLOUD, remote_type: str = "Story", api: str = "v2") -> None:
        text = (ROOT / "faro/templates/project-profile.md").read_text(encoding="utf-8")
        block = BLOCK.replace("project_url: null", f"project_url: {project_url}")
        block = block.replace("project_identifier: null", "project_identifier: SHOP").replace("api_version: null", f"api_version: {api}")
        block = block.replace("      RM: null", f"      RM: {remote_type}")
        block = block.replace("RM: {PENDING: null, DOING: null, DONE: null", "RM: {PENDING: Todo, DOING: Doing, DONE: Done")
        for old, new in (
            ("  mode: PENDIENTE", "  mode: REQUIRED"), ("  provider: null", "  provider: PLANE"),
            ("credential_status: NO_VERIFICADO", "credential_status: VERIFICADO"),
            ("functional_documentation:", block + "functional_documentation:"),
        ):
            text = text.replace(old, new, 1)
        self.profile.write_text(text, encoding="utf-8")

    def entry(self, url: str = ITEM, identifier: str = "SHOP-42"):
        return CONTRACT.WorkItemEntry(
            "RM-0001", "RM", "context/requirements/work-items/RM-0001", "RM-0001.md", "test",
            "PLANE", identifier, url,
        )

    def payload(self, **changes) -> dict:
        return {
            "id": "item", "identifier": "SHOP-42", "project_id": PROJECT, "type_id": "t1",
            "type": {"id": "t1", "name": "Story"}, "state": {"name": "Done", "group": "completed"},
        } | changes

    def read(self, payload: dict | None = None, entry=None, **environment):
        payload = payload or self.payload()
        raw = json.dumps(payload).encode()
        with mock.patch.dict("os.environ", {"PLANE_API_KEY": "secret"} | environment, clear=True):
            with mock.patch.object(CONTRACT, "_http_get_json", return_value=(raw, payload)) as self.http:
                return CONTRACT.perform_provider_readback(self.root, entry or self.entry())

    def profile_issues(self) -> list:
        issues: list = []
        CONTRACT.validate_profile(self.root, CONTRACT.load_contract_config(), issues)
        return issues

    def test_cloud_readback_uses_api_host_and_survives_offline_validation(self) -> None:
        readback = self.read()
        url, key = self.http.call_args.args
        self.assertTrue(url.startswith(
            f"https://api.plane.so/api/v2/workspaces/acme/projects/{PROJECT}/work-items/SHOP-42/?"
        ))
        self.assertEqual((key, self.http.call_args.kwargs), ("secret", {"header": "X-Api-Key"}))
        self.assertNotIn("secret", json.dumps(readback))
        CONTRACT._validate_remote_readback_snapshot(self.root, self.entry(), readback)
        for tampered in ("https://evil.invalid", "https://api.plane.so.evil.invalid"):
            changed = readback | {"requestUrl": url.replace("https://api.plane.so", tampered)}
            with self.assertRaisesRegex(CONTRACT.ContractError, "requestUrl"):
                CONTRACT._validate_remote_readback_snapshot(self.root, self.entry(), changed)

    def test_self_hosted_requires_matching_global_root(self) -> None:
        base = "https://plane.example.com:8443/pm"
        self.configure(f"{base}/acme/projects/{PROJECT}/issues")
        entry = self.entry(f"{base}/acme/browse/SHOP-42")
        self.read(entry=entry, PLANE_BASE_URL=base + "/")
        self.assertTrue(self.http.call_args.args[0].startswith(f"{base}/api/v2/workspaces/acme/"))
        for environment in ({}, {"PLANE_BASE_URL": "https://other.example.com"}):
            with self.assertRaisesRegex(CONTRACT.ContractError, "PLANE_BASE_URL"):
                self.read(entry=entry, **environment)
            self.http.assert_not_called()

    def test_key_is_not_sent_without_exact_configuration(self) -> None:
        with self.assertRaisesRegex(CONTRACT.ContractError, "PLANE_API_KEY"):
            self.read(PLANE_API_KEY="")
        self.http.assert_not_called()
        for url, identifier in (
            ("https://app.plane.so/other/browse/SHOP-42/", "SHOP-42"),
            ("https://evil.invalid/acme/browse/SHOP-42/", "SHOP-42"),
            ("https://app.plane.so/acme/browse/OTHER-42/", "OTHER-42"),
            ("https://app.plane.so/acme/browse/SHOP-42/?x=1", "SHOP-42"),
        ):
            with self.subTest(url=url), self.assertRaises(CONTRACT.ContractError):
                self.read(entry=self.entry(url, identifier))
            self.http.assert_not_called()

    def test_community_edition_uses_v1_workspace_route(self) -> None:
        base = "https://plane.example.com"
        self.configure(f"{base}/acme/projects/{PROJECT}/issues/", "WORK_ITEM", "v1")
        entry = self.entry(f"{base}/acme/browse/SHOP-42/")
        payload = {
            "id": "item", "sequence_id": 42, "project": PROJECT, "type_id": None, "type": None,
            "state": {"id": "s", "name": "Done", "group": "completed"},
        }
        readback = self.read(payload, entry, PLANE_BASE_URL=base)
        self.assertTrue(readback["requestUrl"].startswith(f"{base}/api/v1/workspaces/acme/work-items/SHOP-42/?"))
        CONTRACT._validate_remote_readback_snapshot(self.root, entry, readback)
        for changes in ({"sequence_id": 43}, {"sequence_id": "42"}, {"project": "other"}):
            with self.subTest(changes=changes), self.assertRaises(CONTRACT.ContractError):
                self.read(payload | changes, entry, PLANE_BASE_URL=base)
        self.configure(f"{base}/acme/projects/{PROJECT}/issues/", "WORK_ITEM", "v3")
        with self.assertRaisesRegex(CONTRACT.ContractError, "api_version"):
            self.read(payload, entry, PLANE_BASE_URL=base)

    def add_projects(self, *lines: str) -> None:
        text = self.profile.read_text(encoding="utf-8")
        block = "    additional_projects:\n" + "".join(f"      {line}\n" for line in lines)
        self.profile.write_text(text.replace("    additional_projects: {}\n", block, 1), encoding="utf-8")

    def test_item_closes_against_its_own_configured_project(self) -> None:
        other = "11111111-2222-4333-8444-555555555555"
        entry = self.entry("https://app.plane.so/acme/browse/SHOPAPP-7/", "SHOPAPP-7")
        payload = self.payload(identifier="SHOPAPP-7", project_id=other)
        with self.assertRaisesRegex(CONTRACT.ContractError, "proyecto configurado"):
            self.read(payload, entry)
        self.http.assert_not_called()
        self.add_projects(f"SHOPAPP: https://app.plane.so/acme/projects/{other}/issues/  # móvil")
        readback = self.read(payload, entry)
        self.assertIn(f"/projects/{other}/work-items/SHOPAPP-7/", readback["requestUrl"])
        self.assertEqual(readback["mappedProject"], other)
        CONTRACT._validate_remote_readback_snapshot(self.root, entry, readback)
        self.assertEqual(self.read()["mappedProject"], PROJECT)
        with self.assertRaises(CONTRACT.ContractError):
            self.read(payload | {"project_id": PROJECT}, entry)
        with self.assertRaisesRegex(CONTRACT.ContractError, "proyecto configurado"):
            self.read(entry=self.entry("https://app.plane.so/acme/browse/OTHER-42/", "OTHER-42"))
        metadata = self.profile.read_text(encoding="utf-8").split("---\n")[1]
        target = CONTRACT._switch_target(metadata, "PLANE")
        CONTRACT._assert_item_in_target("PLANE", target, "SHOPAPP-7", entry.external_url)
        CONTRACT._assert_item_in_target("PLANE", target, "SHOP-42", ITEM)
        with self.assertRaises(CONTRACT.ContractError):
            CONTRACT._assert_item_in_target("PLANE", target, "OTHER-1", "https://app.plane.so/acme/browse/OTHER-1/")

    def test_additional_projects_reject_ambiguous_or_foreign_entries(self) -> None:
        other = "11111111-2222-4333-8444-555555555555"
        url = f"https://app.plane.so/acme/projects/{other}/"
        for lines in (
            (f"APP: https://app.plane.so/other/projects/{other}/",),
            (f"APP: https://evil.invalid/acme/projects/{other}/",),
            (f"SHOP: {url}",), (f"APP: {CLOUD}",), (f"APP: {url}", f"WEB: {url}"),
            (f"app: {url}",), ("APP: null",), ("APP:",),
        ):
            with self.subTest(lines=lines):
                self.configure()
                self.add_projects(*lines)
                with self.assertRaises(CONTRACT.ContractError):
                    self.read()
                self.http.assert_not_called()

    def test_profile_without_additional_projects_keeps_working(self) -> None:
        text = self.profile.read_text(encoding="utf-8")
        self.profile.write_text(text.replace("    additional_projects: {}\n", ""), encoding="utf-8")
        self.assertEqual(self.read()["mappedProject"], PROJECT)

    def test_skill_asks_project_initiative_and_scheduling_on_creation(self) -> None:
        skill = (ROOT / "faro/faro-int-plane/SKILL.md").read_text(encoding="utf-8")
        for rule in ("## Alta de un work item", "un único proyecto", "`additional_projects`", "iniciativa", "queda para después"):
            self.assertIn(rule, skill)

    def test_project_url_must_be_canonical(self) -> None:
        for url in (
            "https://app.plane.so/acme/projects/", f"http://app.plane.so/acme/projects/{PROJECT}/",
            f"https://app.plane.so/projects/{PROJECT}/", CLOUD + "?token=x",
            f"https://app.plane.so/extra/acme/projects/{PROJECT}/",
        ):
            with self.subTest(url=url), self.assertRaises(CONTRACT.ContractError):
                CONTRACT._plane_project_location(url)

    def test_remote_observation_must_match_item_project_type_and_done(self) -> None:
        for changes in (
            {"identifier": "SHOP-43"}, {"project_id": "00000000-0000-0000-0000-000000000000"},
            {"state": {"name": "Done", "group": "started"}}, {"state": {"name": "Shipped", "group": "completed"}},
            {"type": {"id": "t1", "name": "Bug"}}, {"type": None}, {"type_id": None, "type": None},
        ):
            with self.subTest(changes=changes), self.assertRaises(CONTRACT.ContractError):
                self.read(self.payload(**changes))

    def test_projects_without_types_use_explicit_mapping(self) -> None:
        self.configure(remote_type="WORK_ITEM")
        self.assertEqual(self.read(self.payload(type_id=None, type=None))["remoteType"], "WORK_ITEM")
        with self.assertRaises(CONTRACT.ContractError):
            self.read()

    def test_profile_block_is_optional_until_plane_is_selected(self) -> None:
        self.assertEqual(self.profile_issues(), [])
        text = self.profile.read_text(encoding="utf-8")
        block = text[text.index("  plane:\n"):text.index("functional_documentation:")]
        self.profile.write_text(text.replace(block, ""), encoding="utf-8")
        self.assertIn("profile-v2-missing", {issue.code for issue in self.profile_issues()})
        self.profile.write_text(text.replace(block, block + block), encoding="utf-8")
        self.assertIn("profile-v2-missing", {issue.code for issue in self.profile_issues()})
        template = (ROOT / "faro/templates/project-profile.md").read_text(encoding="utf-8")
        self.assertNotRegex(template, r"(?m)^  plane:")
        self.profile.write_text(template, encoding="utf-8")
        self.assertEqual(self.profile_issues(), [])

    def test_identifier_is_canonical(self) -> None:
        self.assertEqual(CONTRACT.canonical_remote_id("PLANE", "SHOP-42"), "SHOP-42")
        for value in ("shop-42", "SHOP-042", "42", PROJECT):
            with self.subTest(value=value), self.assertRaises(CONTRACT.ContractError):
                CONTRACT.canonical_remote_id("PLANE", value)

    def test_header_reaches_the_request(self) -> None:
        opener = mock.MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.getcode.return_value, response.read.return_value = 200, b"{}"
        with mock.patch.object(CONTRACT, "build_opener", return_value=opener):
            CONTRACT._http_get_json("https://api.plane.so/x/", "secret", header="X-Api-Key")
        request = opener.open.call_args.args[0]
        self.assertEqual(request.get_header("X-api-key"), "secret")
        self.assertIsNone(request.get_header("Authorization"))

    def test_skill_keeps_key_out_of_chat_and_requires_install_authorization(self) -> None:
        skill = (ROOT / "faro/faro-int-plane/SKILL.md").read_text(encoding="utf-8")
        for guard in ("no pedir que la pegue en el chat", "pedir autorización explícita", "`PLANE_API_KEY`"):
            self.assertIn(guard, skill)
        self.assertNotRegex(BLOCK, re.compile("key|token|secret", re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
