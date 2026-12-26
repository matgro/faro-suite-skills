"""Project files policy, its read-only checks and the readable work-item list."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_doctor_v2 as doctor_fixture

ROOT = Path(__file__).resolve().parents[1]
FARO = ROOT / "faro"
HELPER = FARO / "scripts/work_item_contract.py"
GOOD = "2026-12-15_DF-003_manual-ventas_v02.pdf"


class ProjectFilesTests(unittest.TestCase):
    setUp = doctor_fixture.DoctorV2Tests.setUp
    snapshot = doctor_fixture.DoctorV2Tests.snapshot
    run_doctor = doctor_fixture.DoctorV2Tests.run_doctor
    materialize_current = doctor_fixture.DoctorV2Tests.materialize_current

    def store(self, relative: str, content: bytes = b"contenido") -> None:
        path = self.root / "context" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def index(self, *rows: str) -> None:
        template = (FARO / "templates/project-files.md").read_text(encoding="utf-8")
        (self.root / "context/archivos.md").write_text(
            template + "".join(row + "\n" for row in rows), encoding="utf-8"
        )

    def diagnose(self) -> str:
        output = self.run_doctor("--strict").stdout
        self.assertIn("Clasificación del workspace: current", output)
        return output

    def test_paths_are_conditional_and_the_contract_is_unchanged(self) -> None:
        config = json.loads((FARO / "templates/faro-workspace-config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["contractVersion"], "2.0.0")
        self.assertNotIn("context/archivos.md", config["requiredFiles"])
        self.assertIn("context/archivos.md", [item["path"] for item in config["conditionalFiles"]])
        self.assertFalse(set(config["projectFiles"]["directories"]) & set(config["requiredDirectories"]))
        self.assertTrue((ROOT / config["templateSources"]["filesIndex"]).is_file())
        self.assertTrue((ROOT / config["projectFiles"]["policy"]).is_file())

    def test_workspace_without_files_has_no_warnings(self) -> None:
        self.materialize_current()
        self.assertNotIn("archivos: ", self.diagnose())

    def test_indexed_files_have_no_warnings(self) -> None:
        self.materialize_current()
        self.store(f"entregables/{GOOD}")
        self.store("media/2026-12-15_general_demo_v01.mp4", b"video")
        self.index(
            f"| 2026-12-15 | entregables/{GOOD} | DF-003 | Manual de ventas | Cliente |",
            "| 2026-12-15 | `media/2026-12-15_general_demo_v01.mp4` | general | Demo | Equipo |",
        )
        self.assertNotIn("archivos: ", self.diagnose())

    def test_disorder_is_reported_without_failing_strict(self) -> None:
        self.materialize_current()
        self.store(f"entregables/{GOOD}", b"igual")
        self.store("entregables/propuesta (1).pdf", b"igual")
        self.store("entregables/2026-02-31_general_fecha-falsa_v01.pdf", b"otra")
        self.store("entregables/2026/2026-12-15_general_anidado_v01.pdf", b"anidado")
        self.store("suelto.PDF", b"suelto")
        self.index(
            f"| 2026-12-14 | entregables/{GOOD} | DF-003 | Manual | Cliente |",
            "| 2026-01-01 | fuentes/2026-01-01_general_perdido_v01.pdf | general | Contrato | Cliente |",
        )
        output = self.diagnose()
        for expected in (
            f"fecha o ID del índice no coincide con el nombre: entregables/{GOOD}",
            "nombre fuera de formato: entregables/propuesta (1).pdf",
            "archivo sin fila en el índice: entregables/propuesta (1).pdf",
            "nombre fuera de formato: entregables/2026-02-31_general_fecha-falsa_v01.pdf",
            "archivo en una subcarpeta: entregables/2026/2026-12-15_general_anidado_v01.pdf",
            "archivo fuera de lugar: context/suelto.PDF",
            "fila del índice sin archivo: fuentes/2026-01-01_general_perdido_v01.pdf",
            f"archivos duplicados: entregables/{GOOD}, entregables/propuesta (1).pdf",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, output)

    def test_unreadable_index_is_reported_once(self) -> None:
        self.materialize_current()
        self.store(f"entregables/{GOOD}")
        (self.root / "context/archivos.md").write_text("# Sin tabla\n", encoding="utf-8")
        output = self.diagnose()
        self.assertIn("índice de archivos ilegible", output)
        self.assertNotIn("archivo sin fila", output)

    def test_incident_evidence_stays_in_place(self) -> None:
        self.materialize_current()
        self.store("incidents/captura.png")
        self.assertNotIn("archivo fuera de lugar", self.diagnose())

    def publish(self, identifier: str, front_matter: str, heading: str) -> None:
        kind = identifier.split("-")[0]
        self.helper("reserve", "--kind", kind, "--source", f"origen-{identifier}", "--id", identifier, "--apply")
        folder = self.root / f"context/requirements/work-items/{identifier}"
        folder.mkdir()
        primary = folder / f"{identifier}.md"
        primary.write_text(
            f'---\nwork_item_id: "{identifier}"\nartifact_type: "REQUIREMENT_SPEC"\n'
            f'document_version: "1.0"\n{front_matter}---\n{heading}\n', encoding="utf-8",
        )
        number = identifier[-1]
        self.helper(
            "register", "--id", identifier, "--primary", primary.relative_to(self.root).as_posix(),
            "--reservation-source", f"origen-{identifier}", "--external-provider", "JIRA",
            "--external-id", f"LPK-{number}", "--external-url", f"https://example.atlassian.net/browse/LPK-{number}",
            "--apply",
        )

    def helper(self, command: str, *arguments: str, expect: int = 0) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, "-B", str(HELPER), command, "--root", str(self.root), *arguments],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        return result

    def test_list_shows_titles_from_front_matter_or_heading(self) -> None:
        self.materialize_current()
        self.assertIn("Sin expedientes publicados", self.helper("list").stdout)
        self.publish("RM-0001", 'title: "Checkout en un paso"\n', "# RM-0001 — Otro")
        self.publish("BUG-0002", "", "# BUG-0002 — Pago rechazado")
        self.publish("TEC-0003", 'title: "<Título>"\n', "# TEC-0003 — <Título>")
        before = self.snapshot()
        output = self.helper("list").stdout
        self.assertIn("RM-0001 | Checkout en un paso | https://example.atlassian.net/browse/LPK-1", output)
        self.assertIn("BUG-0002 | Pago rechazado |", output)
        self.assertIn("TEC-0003 | sin título |", output)
        payload = json.loads(self.helper("list", "--json").stdout)
        self.assertEqual([item["id"] for item in payload["workItems"]], ["BUG-0002", "RM-0001", "TEC-0003"])
        self.assertEqual(payload["errors"], [])
        self.assertEqual(self.snapshot(), before)
        legacy = self.root / "context/requirements/work-items/BUG-0002/BUG-0002.md"
        legacy.write_text("# BUG-RM011-001 — Foto restaurada\n\nSin front matter.\n", encoding="utf-8")
        listed = subprocess.run(
            [sys.executable, "-B", str(HELPER), "list", "--root", str(self.root)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertIn("BUG-0002 | Foto restaurada |", listed.stdout)

    def test_list_reports_a_broken_contract(self) -> None:
        self.materialize_current()
        self.publish("RM-0001", 'title: "Checkout"\n', "# RM-0001 — Checkout")
        (self.root / "context/requirements/work-items/RM-0001/RM-0001.md").unlink()
        result = self.helper("list", expect=1)
        self.assertIn("RM-0001 | sin título |", result.stdout)
        self.assertIn("ejecutar validate", result.stderr)

    def test_previous_versions_live_in_their_subfolder(self) -> None:
        self.materialize_current()
        newer = "2026-12-20_DF-003_manual-ventas_v03.pdf"
        self.store(f"entregables/{newer}", b"nueva")
        self.store(f"entregables/versiones-anteriores/{GOOD}", b"anterior")
        self.index(
            f"| 2026-12-20 | entregables/{newer} | DF-003 | Manual de ventas | NO DEFINIDO |",
            f"| 2026-12-15 | entregables/versiones-anteriores/{GOOD} | DF-003 | Manual de ventas | NO DEFINIDO |",
        )
        self.assertNotIn("archivos: ", self.diagnose())

    def test_stale_versions_and_documents_in_dossiers_are_reported(self) -> None:
        self.materialize_current()
        newer = "2026-12-20_DF-003_manual-ventas_v03.pdf"
        self.store(f"entregables/{GOOD}", b"anterior")
        self.store(f"entregables/{newer}", b"nueva")
        self.store("entregables/2026-12-20_DF-003_otro-manual_v01.pdf", b"otro")
        self.store("incidents/informe.pdf", b"informe")
        self.store("incidents/captura.png", b"captura")
        self.store("requirements/evidence/RM-001/captura.png", b"heredada")
        self.store("requirements/evidence/RM-002/captura.png", b"heredada")
        output = self.diagnose()
        self.assertIn(f"versión anterior fuera de versiones-anteriores: entregables/{GOOD}", output)
        self.assertNotIn(f"versión anterior fuera de versiones-anteriores: entregables/{newer}", output)
        self.assertNotIn("versiones-anteriores: entregables/2026-12-20_DF-003_otro-manual_v01.pdf", output)
        self.assertIn("documento dentro de un expediente: context/incidents/informe.pdf", output)
        self.assertNotIn("captura.png", output)

    def test_sources_keep_their_original_name(self) -> None:
        self.materialize_current()
        self.store("fuentes/Planilla Cliente (1).xlsx", b"recibida")
        self.store("media/demo.mp4", b"video")
        self.index("| 2026-12-15 | fuentes/Planilla Cliente (1).xlsx | DF-005 | Planilla del cliente | Cliente |")
        output = self.diagnose()
        self.assertNotIn("nombre fuera de formato: fuentes/", output)
        self.assertIn("nombre fuera de formato: media/demo.mp4", output)
        self.store("fuentes/sin-fila.xlsx", b"otra")
        self.assertIn("sin fila en el índice: fuentes/sin-fila.xlsx", self.diagnose())

    def test_pdf_sources_are_kept_without_index_or_canonical_name(self) -> None:
        self.materialize_current()
        self.store(f"entregables/{GOOD}")
        self.store("entregables/origen/marca.json", b"{}")
        self.store("entregables/origen/manual-ventas/contenido.html", b"<section></section>")
        self.store("entregables/origen/assets/logo.png", b"png")
        self.index(f"| 2026-12-15 | entregables/{GOOD} | DF-003 | Manual | Cliente |")
        self.assertNotIn("archivos: ", self.diagnose())
        self.store("entregables/otra/suelto.pdf", b"otro")
        self.assertIn("archivo en una subcarpeta: entregables/otra/suelto.pdf", self.diagnose())

    def test_functional_pdf_rule_versions_the_pdf(self) -> None:
        text = (FARO / "faro-documentacion-funcional/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("context/entregables/", text)
        self.assertIn("versiones-anteriores/", text)
        self.assertIn("El DF sigue siendo el original", text)
        policy = (FARO / "references/project-files.md").read_text(encoding="utf-8")
        self.assertIn("se haya enviado o no", policy)
        self.assertIn("nunca se guarda dentro de un expediente", policy)
        self.assertNotIn("Copia exportada que no se entregó", policy)


if __name__ == "__main__":
    unittest.main()
