"""Contract checks for recognizing and defining a new feature, module or change."""
from pathlib import Path
import unittest

FARO = Path(__file__).resolve().parents[1] / "faro"
REFERENCE = FARO / "references/definicion-funcionalidad.md"


class FeatureDefinitionTests(unittest.TestCase):
    def test_router_and_both_intake_skills_load_the_reference(self):
        for path in (
            "SKILL.md",
            "faro-documentacion-funcional/SKILL.md",
            "faro-req-ingenieria/SKILL.md",
        ):
            with self.subTest(skill=path):
                text = (FARO / path).read_text(encoding="utf-8")
                self.assertIn("references/definicion-funcionalidad.md)", text)
                self.assertIn("si hay duda", text)

    def test_doubt_is_asked_before_reserving_or_writing(self):
        text = REFERENCE.read_text(encoding="utf-8")
        self.assertIn("preguntar antes de reservar un ID o escribir un artefacto", text)
        self.assertIn("La palabra abre la clasificación, no la decide", text)
        for kind in ("Funcionalidad nueva", "Cambio", "Módulo", "Existente sin documentar"):
            self.assertIn(f"| {kind} |", text)

    def test_definition_keeps_faro_authority_and_the_current_baseline(self):
        text = REFERENCE.read_text(encoding="utf-8")
        self.assertIn("La definición vive en el RM", text)
        self.assertIn("no presenta comportamiento futuro como vigente", text)
        self.assertIn("no reemplaza la aprobación de la versión exacta del RM", text)
        self.assertIn("nunca se completa con una suposición", text)


if __name__ == "__main__":
    unittest.main()
