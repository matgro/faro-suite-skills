"""faro-documentos-pdf: registration, fixed structure and content review."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FARO = ROOT / "faro"
SKILL = FARO / "faro-documentos-pdf"
SCRIPT = SKILL / "scripts/documento_pdf.py"

spec = importlib.util.spec_from_file_location("documento_pdf", SCRIPT)
documento_pdf = importlib.util.module_from_spec(spec)
sys.modules["documento_pdf"] = documento_pdf
spec.loader.exec_module(documento_pdf)


def run(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *arguments], capture_output=True, text=True)


class DocumentosPdfTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.origen = Path(temporary.name) / "origen"
        self.carpeta = self.origen / "manual"

    def iniciar(self, tipo: str = "tecnico") -> Path:
        result = run("iniciar", "--tipo", tipo, "--destino", str(self.carpeta))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return self.carpeta / "documento.json"

    def cambiar(self, archivo: str, **valores) -> None:
        ruta = self.carpeta / archivo if archivo != "marca.json" else self.origen / archivo
        dato = json.loads(ruta.read_text(encoding="utf-8"))
        dato.update(valores)
        ruta.write_text(json.dumps(dato, ensure_ascii=False), encoding="utf-8")

    def contenido(self, html: str) -> None:
        (self.carpeta / "contenido.html").write_text(html, encoding="utf-8")

    def revisar(self) -> subprocess.CompletedProcess:
        return run("revisar", "--documento", str(self.carpeta / "documento.json"))

    def test_skill_is_registered_and_routed(self) -> None:
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertIn("faro-documentos-pdf", manifest["skills"])
        router = (FARO / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("| `faro-documentos-pdf`; si es el PDF de un DF", router)
        self.assertIn("`faro-documentos-pdf`", (FARO / "faro-documentacion-funcional/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("`faro-documentos-pdf`", (FARO / "references/project-files.md").read_text(encoding="utf-8"))
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for rule in (
            "la estructura la arma el generador",
            "No inventar colores ni logo",
            "no instalar sin un sí explícito",
            "nunca como verificado",
            "mirar todas las páginas",
            "Generar no autoriza enviar ni publicar",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, skill)

    def test_suite_ships_no_brand_and_does_not_bundle_the_pdf_skill(self) -> None:
        marca = json.loads((SKILL / "assets/marca.json").read_text(encoding="utf-8"))
        self.assertEqual(marca["firma"]["nombre"], "QUIEN FIRMA")
        self.assertEqual({path.suffix for path in (SKILL / "assets").iterdir()}, {".css", ".json", ".html"})
        capacidad = (SKILL / "references/capacidad-pdf.md").read_text(encoding="utf-8")
        self.assertIn("No forma parte de FARO ni se copia dentro de la suite", capacidad)
        self.assertIn("No se declara verificado un PDF cuando `verificar` devolvió el código 3", capacidad)

    def test_template_keeps_minimum_sizes(self) -> None:
        import re
        css = (SKILL / "assets/plantilla.css").read_text(encoding="utf-8")
        sizes = [float(value) for value in re.findall(r"font-size:([0-9.]+)pt", css)]
        self.assertGreaterEqual(min(sizes), 8)
        self.assertIn("font-size:10pt; line-height:1.5", css)

    def test_every_type_starts_from_a_valid_skeleton(self) -> None:
        for tipo in documento_pdf.TIPOS:
            with self.subTest(tipo=tipo), tempfile.TemporaryDirectory() as temporary:
                carpeta = Path(temporary) / "origen" / "doc"
                self.assertEqual(run("iniciar", "--tipo", tipo, "--destino", str(carpeta)).returncode, 0)
                result = run("revisar", "--documento", str(carpeta / "documento.json"))
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("ERROR", result.stdout)

    def test_init_keeps_existing_files(self) -> None:
        self.iniciar()
        self.cambiar("marca.json", nombre="ACME")
        self.contenido('<section data-titulo="Mío"><p>texto</p></section>')
        self.iniciar()
        self.assertEqual(json.loads((self.origen / "marca.json").read_text(encoding="utf-8"))["nombre"], "ACME")
        self.assertIn("Mío", (self.carpeta / "contenido.html").read_text(encoding="utf-8"))

    def test_review_rejects_what_breaks_the_structure(self) -> None:
        self.iniciar()
        casos = {
            '<section data-titulo="A"><h1>Otro</h1></section>': "no usar <h1>",
            '<section data-titulo="A"><style>p{}</style></section>': "no usar <style>",
            '<section data-titulo="A"><p style="font-size:6pt">x</p></section>': "no cambiar tamaño ni fuente",
            '<section data-titulo="A"><span class="pill violeta">x</span></section>': "pill fuera del juego permitido",
            '<section data-titulo="A"><div class="aviso alerta"><span class="etiqueta">x</span><div>y</div></div></section>': "aviso fuera del juego permitido",
            '<section data-titulo="A"><div class="aviso nota"><div>y</div></div></section>': "cada aviso lleva su",
            '<section><p>x</p></section>': "no tiene data-titulo",
            '<p>suelto</p><section data-titulo="A"><p>x</p></section>': "texto fuera de los capítulos",
            '<section data-titulo="A"><img src="https://example.com/a.png" alt="a"></section>': "imagen remota",
            '<section data-titulo="A"><img src="falta.png" alt="a"></section>': "no existe la imagen",
            '<section data-titulo="A"><p>x</p>': "sin cerrar",
        }
        for html, esperado in casos.items():
            with self.subTest(esperado=esperado):
                self.contenido(html)
                result = self.revisar()
                self.assertEqual(result.returncode, 2)
                self.assertIn(esperado, result.stdout)

    def test_review_requires_metadata_history_and_brand(self) -> None:
        self.iniciar()
        self.cambiar("documento.json", proposito="", version="0.2", fecha="15/12/2026")
        self.cambiar("marca.json", colores={"principal": "rojo"})
        result = self.revisar()
        self.assertEqual(result.returncode, 2)
        for esperado in (
            "falta «proposito»",
            "«fecha» debe ser AAAA-MM-DD",
            "la última fila del historial debe ser la versión del documento",
            "«colores.principal» debe ser un color #RRGGBB",
        ):
            with self.subTest(esperado=esperado):
                self.assertIn(esperado, result.stdout)

    def test_business_documents_carry_no_code(self) -> None:
        self.iniciar("negocio")
        self.contenido('<section data-titulo="A"><pre>php artisan</pre></section>')
        self.assertIn("un documento de negocio no lleva código", self.revisar().stdout)

    def test_structure_is_built_from_data(self) -> None:
        documento = documento_pdf.Documento(self.iniciar())
        documento.revisar()
        self.assertEqual(documento.errores, [])
        html = documento.html({"cap-01": 3})
        for pieza in (
            'class="portada"', 'class="cabecera"', 'class="pill-doc"', 'id="cap-01"', '<span class="n">01.</span>',
            "Historial de versiones", 'class="firma"', "QUIEN FIRMA", "@bottom-right", "counter(pages)",
        ):
            with self.subTest(pieza=pieza):
                self.assertIn(pieza, html)
        self.assertNotIn("<!--", html)

    def test_brand_manual_is_landscape_with_covers(self) -> None:
        documento = documento_pdf.Documento(self.iniciar("marca"))
        html = documento.html({"cap-02": 4})
        self.assertIn("size:338.67mm 190.5mm", html)
        self.assertIn("lamina-pagina oscura tapa", html)
        self.assertIn("lamina-pagina oscura contratapa", html)
        self.assertIn('<span class="p">4</span>', html)
        self.assertTrue(documento.con_indice)

    def test_generation_refuses_bad_names_and_overwrites_before_printing(self) -> None:
        ruta = self.iniciar()
        entregables = self.origen.parent / "entregables"
        entregables.mkdir()
        result = run("generar", "--documento", str(ruta), "--salida", str(entregables / "manual.pdf"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("nombre fuera de formato para entregables", result.stdout)
        existente = entregables / "2026-12-15_general_manual_v01.pdf"
        existente.write_bytes(b"entregado")
        result = run("generar", "--documento", str(ruta), "--salida", str(existente))
        self.assertEqual(result.returncode, 2)
        self.assertIn("una modificación lleva la versión siguiente", result.stdout)
        self.assertEqual(existente.read_bytes(), b"entregado")

    def test_missing_browser_is_reported(self) -> None:
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {documento_pdf.CHROME_ENV: "/no/existe/chrome"}):
            with self.assertRaises(documento_pdf.Problema):
                documento_pdf.buscar_chrome()

    def test_readable_text_colour_follows_the_brand_colour(self) -> None:
        self.assertEqual(documento_pdf.sobre("#C8371F"), "#FFFFFF")
        self.assertEqual(documento_pdf.sobre("#FFD54A"), "#111111")
        self.assertEqual(documento_pdf.mezclar("#000000", 0), "#FFFFFF")


if __name__ == "__main__":
    unittest.main()
