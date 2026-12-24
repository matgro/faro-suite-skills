"""Contract checks for surveying existing code into a functional document."""
from pathlib import Path
import unittest

FARO = Path(__file__).resolve().parents[1] / "faro"
SKILL = FARO / "faro-documentacion-funcional"
REFERENCE = "references/levantamiento-desde-codigo.md"


class CodeSurveyTests(unittest.TestCase):
    def test_skill_loads_the_reference_and_blocks_unruled_findings(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"]({REFERENCE})", skill)
        self.assertIn("sin dictamen humano `REGLA` nunca se escribe como regla", skill)

    def test_reference_keeps_the_human_ruling_and_reports_silence(self):
        text = (SKILL / REFERENCE).read_text(encoding="utf-8")
        for ruling in ("`REGLA`", "`DEFECTO`", "`ACCIDENTE`", "`PENDIENTE`"):
            self.assertIn(f"| {ruling} |", text)
        self.assertIn("nunca «la regla es X»", text)
        self.assertIn("El silencio no dictamina", text)
        self.assertIn("no autoriza crearlo ni corregirlo", text)
        self.assertIn("no autoriza a modificarlo", text)

    def test_origin_lives_in_the_internal_note_not_in_the_deliverable(self):
        note = (SKILL / "assets/functional-investigation.md").read_text(encoding="utf-8")
        deliverable = (SKILL / "assets/functional-document.md").read_text(encoding="utf-8")
        self.assertIn("## Hallazgos desde código", note)
        self.assertIn("## Origen de las reglas", note)
        for result in ("SIN_DECISIONES", "NO_REVISADA", "INDETERMINADA"):
            self.assertIn(result, note)
        self.assertNotIn("HC-", deliverable)
        self.assertNotIn("Origen de las reglas", deliverable)

    def test_router_sends_existing_behavior_to_the_functional_route(self):
        router = (FARO / "SKILL.md").read_text(encoding="utf-8")
        row = next(line for line in router.splitlines() if "sacar sus reglas del código" in line)
        self.assertIn("| `faro-documentacion-funcional` |", row)
        self.assertIn("sin RM ni cambios de código", row)


if __name__ == "__main__":
    unittest.main()
