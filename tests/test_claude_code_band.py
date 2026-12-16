"""Contract checks for the optional FARO band for Claude Code."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "faro"
BAND = SUITE / "claude-code" / "faro-band"
REFERENCE = SUITE / "references" / "claude-code-band.md"


class ClaudeCodeBandTests(unittest.TestCase):
    def test_band_version_follows_the_package(self) -> None:
        plugin = json.loads((BAND / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        provenance = json.loads((SUITE / "references" / "suite-provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "faro-band")
        self.assertEqual(plugin["version"], provenance["packageVersion"])

    def test_local_marketplace_lists_the_band(self) -> None:
        marketplace = json.loads((SUITE / "claude-code" / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(marketplace["name"], "faro")
        self.assertEqual([(p["name"], p["source"]) for p in marketplace["plugins"]], [("faro-band", "./faro-band")])

    def test_band_ships_its_module_logo_and_tests(self) -> None:
        for relative in ("hooks/hooks.json", "hooks/register.tsx", "hooks/register.test.tsx", "types/index.d.ts", ".claude-plugin/icon.png"):
            self.assertTrue((BAND / relative).is_file(), relative)
        for look in ("pez", "faro"):
            for mood in ("rm", "bug", "espera", "libre", "niebla"):
                for extension in ("svg", "png"):
                    self.assertTrue((BAND / "assets" / f"{look}-{mood}.{extension}").is_file(), f"{look}-{mood}.{extension}")
            self.assertTrue((BAND / "assets" / f"{look}-espera-off.png").is_file(), look)
        self.assertFalse((BAND / ".claude-plugin" / "types").exists(), "engine-generated types must not ship")

    def test_band_only_reads(self) -> None:
        module = (BAND / "hooks" / "register.tsx").read_text(encoding="utf-8")
        for forbidden in ("$.fs.write", "$.fs.remove", "$.process", "$.model", "fetch("):
            self.assertNotIn(forbidden, module)

    def test_install_commands_match_the_reference(self) -> None:
        reference = REFERENCE.read_text(encoding="utf-8")
        self.assertIn("claude plugin marketplace add <skills-root>/faro/claude-code", reference)
        self.assertIn("claude plugin install faro-band@faro", reference)
        self.assertIn("sí explícito", reference)

    def test_init_doctor_and_router_offer_the_band(self) -> None:
        for skill in ("faro-inicializacion/SKILL.md", "faro-doctor/SKILL.md"):
            text = (SUITE / skill).read_text(encoding="utf-8")
            self.assertIn("../references/claude-code-band.md", text, skill)
            self.assertIn("sí explícito", text, skill)
        router = (SUITE / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/claude-code-band.md", router)
        doctor = (SUITE / "faro-doctor" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("nunca como bloqueo ni fallo de `--strict`", doctor)
        self.assertIn("Ofertas pendientes", doctor)
        initialization = (SUITE / "faro-inicializacion" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("si está desactualizada, preguntar si se actualiza", initialization)


if __name__ == "__main__":
    unittest.main()
