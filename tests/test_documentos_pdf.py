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
piezas_tecnicas = documento_pdf.piezas_tecnicas
piezas_documento = documento_pdf.piezas_documento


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
        self.assertIn("example.com", (SKILL / "assets/piezas-tecnico.json").read_text(encoding="utf-8"))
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
        usados = set()
        for tipo, variante in [(tipo, None) for tipo in documento_pdf.TIPOS] + sorted(documento_pdf.VARIANTES):
            with self.subTest(tipo=tipo, variante=variante), tempfile.TemporaryDirectory() as temporary:
                carpeta = Path(temporary) / "origen" / "doc"
                extra = ("--variante", variante) if variante else ()
                self.assertEqual(run("iniciar", "--tipo", tipo, *extra, "--destino", str(carpeta)).returncode, 0)
                result = run("revisar", "--documento", str(carpeta / "documento.json"))
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("ERROR", result.stdout)
                self.assertNotIn("AVISO", result.stdout)
                piezas = json.loads((carpeta / "piezas.json").read_text(encoding="utf-8"))
                usados |= {pieza["tipo"] for pieza in piezas.values()}
                self.assertIn(f"piezas-{variante or tipo}.json", {path.name for path in (SKILL / "assets").iterdir()})
        self.assertEqual(set(piezas_tecnicas.REVISORES) - usados, {"credenciales", "captura"})
        result = run("iniciar", "--tipo", "negocio", "--variante", "integracion", "--destino", str(self.carpeta))
        self.assertEqual(result.returncode, 2)
        self.assertIn("variante inválida", result.stdout)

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

    def piezas(self, **piezas) -> None:
        (self.carpeta / "piezas.json").write_text(json.dumps(piezas, ensure_ascii=False), encoding="utf-8")
        self.contenido('<section data-titulo="A">' + "".join(f'<div data-pieza="{nombre}"></div>' for nombre in piezas) + "</section>")

    def test_technical_skeleton_declares_every_piece_type(self) -> None:
        documento = documento_pdf.Documento(self.iniciar("tecnico"))
        documento.revisar()
        self.assertEqual(documento.errores, [])
        self.assertEqual(documento.avisos, [])
        tipos = {pieza["tipo"] for pieza in documento.piezas.values()}
        self.assertEqual(tipos, {"tabla", "capas", "endpoint", "secuencia", "estados", "datos-sensibles", "comandos", "lista-control"})
        html = documento.html()
        for pieza in ('class="extremo"', "Figura 1.", "Figura 2.", "Figura 3.", 'class="leyenda"', 'class="capas"',
                      '<p class="rotulo">Transiciones</p>', '<span class="pill no">Secreto</span>', "No se documenta"):
            with self.subTest(pieza=pieza):
                self.assertIn(pieza, html)
        self.assertNotIn("data-pieza", html)
        capitulos = [capitulo["titulo"] for capitulo in documento.capitulos]
        self.assertEqual(capitulos, ["Panorama", "Arquitectura", "Interfaces", "Flujos y secuencias", "Estados",
                                     "Datos y seguridad", "Configuración y operación", "Pendientes y riesgos"])

    def test_technical_pieces_are_reviewed_before_printing(self) -> None:
        self.iniciar()
        base = json.loads((SKILL / "assets/piezas-tecnico.json").read_text(encoding="utf-8"))

        def con(nombre: str, **cambios) -> dict:
            pieza = json.loads(json.dumps(base[nombre]))
            pieza.update(cambios)
            return pieza

        casos = [
            ({"api": con("crear-pedido", ruta="https://api.example.com/pedidos")}, "la ruta empieza con /"),
            ({"api": con("crear-pedido", metodo="TRAER")}, "método inválido"),
            ({"api": con("crear-pedido", respuestas=[{"http": "422", "significado": "x"}])}, "falta la respuesta correcta"),
            ({"api": con("crear-pedido", invento=1)}, "claves que la pieza no admite: invento"),
            ({"sec": con("secuencia-alta", pasos=[{"de": "cliente", "a": "nadie", "texto": "x"}])}, "participante que no existe"),
            ({"sec": con("secuencia-alta", pasos=[{"condicion": "x"}, {"de": "cliente", "a": "api", "texto": "x"}])}, "falta «fin»"),
            ({"sec": con("secuencia-alta", pasos=[{"de": "cliente", "a": "api", "texto": "paso"}] * 40)}, "no entra en una página"),
            ({"est": con("estados-pedido", estados=[{"id": "a", "nombre": "A", "significado": "x"}, {"id": "b", "nombre": "B", "significado": "x"}],
                         transiciones=[{"de": "a", "a": "b", "cuando": "x"}])}, "falta un elemento de tipo inicio"),
            ({"dat": con("datos-sensibles", datos=[{"dato": "Clave", "clase": "secreto", "donde": "x", "tratamiento": "x", "ejemplo": "abc"}])}, "no lleva ejemplo"),
            ({"cfg": con("configuracion", filas=[{"variable": "CLAVE", "para_que": "x", "ejemplo": "abc", "sensible": True}])}, "no lleva valor de ejemplo"),
            ({"tab": {"tipo": "tabla", "clase": "inventada", "filas": []}}, "clase de tabla inválida"),
            ({"otra": {"tipo": "dibujo"}}, "tipo inválido"),
            ({"cre": {"tipo": "credenciales", "ambiente": "Demo", "autorizado_por": "x", "accesos": [{"nombre": "Usuario", "valor": "demo"}]}}, "debe decir Confidencial"),
            ({"cre": {"tipo": "credenciales", "ambiente": "Producción", "autorizado_por": "x", "accesos": [{"nombre": "Usuario", "valor": "real"}]}}, "de producción no se imprime"),
            ({"api": con("crear-pedido", solicitud="Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc")}, "parece contener un token firmado real"),
        ]
        for piezas, esperado in casos:
            with self.subTest(esperado=esperado):
                self.piezas(**piezas)
                result = self.revisar()
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(esperado, result.stdout)

    def test_pieces_and_content_must_match(self) -> None:
        self.iniciar()
        self.contenido('<section data-titulo="A"><div data-pieza="falta"></div></section>')
        self.assertIn("la pieza «falta» no está en piezas.json", self.revisar().stdout)
        self.cambiar("documento.json", tipo="negocio")
        base = json.loads((SKILL / "assets/piezas-tecnico.json").read_text(encoding="utf-8"))
        self.piezas(api=base["crear-pedido"])
        self.assertIn("un documento de negocio no lleva endpoints ni credenciales", self.revisar().stdout)

    def test_state_diagram_numbers_long_conditions_and_marks_returns(self) -> None:
        pieza = {"tipo": "estados", "titulo": "T", "descripcion": "D",
                 "estados": [{"id": "a", "nombre": "A", "significado": "x", "tipo": "inicio"}, {"id": "b", "nombre": "B", "codigo": "UN_CODIGO_MUY_LARGO_DE_ESTADO", "significado": "x"}],
                 "transiciones": [{"de": "a", "a": "b", "cuando": "corto"}, {"de": "b", "a": "a", "cuando": "Una condición larga que no entra sobre la flecha."}]}
        errores, avisos = piezas_tecnicas.revisar({"e": pieza}, False)
        self.assertEqual(errores, [])
        html = piezas_tecnicas.dibujar("e", pieza, 7)
        self.assertIn("Figura 7.", html)
        self.assertIn("stroke-dasharray", html)
        self.assertIn("Vuelve atrás", html)
        self.assertIn("<td>1</td><td>B</td><td>A</td>", html)
        self.assertIn("UN_CODIGO_MUY_", html)
        tamanos = [float(valor) for valor in __import__("re").findall(r'font-size="([0-9.]+)"', html)]
        self.assertGreaterEqual(min(tamanos), 8)

    def base(self, tipo: str) -> dict:
        return json.loads((SKILL / f"assets/piezas-{tipo}.json").read_text(encoding="utf-8"))

    def test_document_pieces_are_reviewed_before_printing(self) -> None:
        funcional, informe, integracion, marca = self.base("funcional"), self.base("informe"), self.base("integracion"), self.base("marca")
        comparacion, tecnico = self.base("comparacion"), self.base("tecnico")

        def con(origen: dict, nombre: str, **cambios) -> dict:
            pieza = json.loads(json.dumps(origen[nombre]))
            pieza.update(cambios)
            return pieza

        fila = funcional["permisos"]["filas"][0]
        caso = informe["casos"]["casos"][0]
        color = marca["paleta"]["colores"][0]
        opcion = comparacion["opciones"]["opciones"][0]
        casos = [
            ({"m": con(funcional, "permisos", filas=[dict(fila, valores=["Inventado"] * len(fila["valores"]))])}, "usa un valor que no está en «niveles»"),
            ({"m": con(funcional, "permisos", filas=[dict(fila, valores=fila["valores"][:1])])}, "lleva un valor por columna"),
            ({"m": con(funcional, "permisos", columnas=["Una"])}, "de 2 a 8 columnas"),
            ({"f": funcional["pedidos"]}, "falta la pieza «avance»"),
            ({"a": funcional["avance"], "f": con(funcional, "pedidos", filas=[{"funcionalidad": "X", "que_hace": "x", "estado": "Otra"}])}, "no está en la pieza de avance"),
            ({"a": funcional["avance"], "b": funcional["avance"]}, "una sola pieza de avance"),
            ({"c": con(informe, "casos", casos=[caso, caso])}, "se repite en el documento"),
            ({"c": con(informe, "casos", casos=[dict(caso, resultado="quizás")])}, "resultado inválido"),
            ({"r": {"tipo": "resumen-pruebas"}}, "no declara ninguno"),
            ({"i": {"tipo": "interfaces"}}, "no declara ninguno"),
            ({"w": con(integracion, "aviso-estado", metodo="AVISAR")}, "método inválido"),
            ({"w": {"tipo": "webhook", "evento": "x"}}, "falta «destino»"),
            ({"k": con(tecnico, "despliegue", modo="libre")}, "«modo» es secuencia o referencia"),
            ({"k": con(tecnico, "despliegue", modo="referencia", comandos=[{"comando": "ls"}])}, "para_que"),
            ({"o": con(comparacion, "opciones", opciones=[opcion])}, "de 2 a 4 opciones"),
            ({"o": con(comparacion, "opciones", opciones=[dict(opcion, recomendada=True), dict(opcion, recomendada=True)])}, "se recomienda una sola opción"),
            ({"p": con(marca, "paleta", colores=[dict(color, hex="rojo")])}, "debe ser #RRGGBB"),
            ({"p": con(marca, "paleta", colores=[dict(color, proporcion=40)])}, "suma 100"),
            ({"x": con(marca, "combinaciones", combinaciones=[{"nombre": "N", "texto": "negro", "fondo": "#FFFFFF", "uso": "x"}])}, "son colores #RRGGBB"),
            ({"g": {"tipo": "captura", "imagen": "no-existe.png", "alt": "x", "epigrafe": "x"}}, "no existe la imagen no-existe.png"),
            ({"g": {"tipo": "captura", "imagen": "https://example.com/a.png", "alt": "x", "epigrafe": "x"}}, "imagen remota"),
            ({"s": {"tipo": "aceptacion", "texto": "x", "firmantes": []}}, "de 1 a 4 firmantes"),
            ({"t": {"tipo": "tabla", "clase": "riesgos", "filas": [{"prioridad": "urgente", "riesgo": "x", "impacto": "x", "accion": "x"}]}}, "prioridad"),
        ]
        for piezas, esperado in casos:
            with self.subTest(esperado=esperado):
                errores, _ = piezas_tecnicas.revisar(piezas, False, self.carpeta)
                self.assertTrue(any(esperado in error for error in errores), errores)

    def test_document_pieces_warn_about_what_a_reader_will_miss(self) -> None:
        informe, marca, comparacion, integracion = self.base("informe"), self.base("marca"), self.base("comparacion"), self.base("integracion")
        caso = dict(informe["casos"]["casos"][0], resultado="fallo")
        caso.pop("nota", None)
        opciones = [{clave: valor for clave, valor in opcion.items() if clave != "recomendada"} for opcion in comparacion["opciones"]["opciones"]]
        aviso = {clave: valor for clave, valor in integracion["aviso-estado"].items() if clave != "reintentos"}
        casos = [
            ({"c": dict(informe["casos"], casos=[caso])}, "falló y no dice qué pasó"),
            ({"o": dict(comparacion["opciones"], opciones=opciones)}, "ninguna opción está recomendada"),
            ({"w": aviso}, "no dice qué pasa si el destino no responde"),
            ({"x": {"tipo": "combinaciones", "combinaciones": [{"nombre": "Gris", "texto": "#CCCCCC", "fondo": "#FFFFFF", "uso": "x"}]}}, "contraste menor que 3 a 1"),
            ({"p": {"tipo": "colores", "colores": [{"nombre": "N", "hex": "#111111", "uso": "x"}]}}, "sin valor de imprenta"),
            ({"t": {"tipo": "tabla", "clase": "hallazgos", "filas": [{"gravedad": "baja", "hallazgo": "a", "propuesta": "x"}, {"gravedad": "critica", "hallazgo": "b", "propuesta": "x"}]}},
             "ordenar las filas por gravedad"),
        ]
        for piezas, esperado in casos:
            with self.subTest(esperado=esperado):
                errores, avisos = piezas_tecnicas.revisar(piezas, False, self.carpeta)
                self.assertEqual(errores, [])
                self.assertTrue(any(esperado in texto for texto in avisos), avisos)

    def test_counted_numbers_come_from_the_pieces(self) -> None:
        self.assertEqual(round(piezas_documento.contraste("#000000", "#FFFFFF")), 21)
        self.assertEqual(piezas_documento.contraste("#C8371F", "#C8371F"), 1)
        informe = documento_pdf.Documento(self.iniciar("informe"))
        informe.revisar()
        html = informe.html()
        self.assertRegex(html, r"<b>2</b><span>casos</span>")
        self.assertRegex(html, r"<b>1</b><span>pasaron</span>")
        self.assertRegex(html, r"<b>1</b><span>fallaron</span>")
        self.assertIn('<span class="pill no">Alta</span>', html)
        marca = piezas_tecnicas.dibujar("p", self.base("marca")["paleta"], 1)
        self.assertIn("RGB 200 55 31", marca)
        self.assertIn('class="proporcion"', marca)
        combinaciones = piezas_tecnicas.dibujar("x", self.base("marca")["combinaciones"], 1)
        self.assertIn("Contraste 17,6 a 1", combinaciones)

    def test_functional_and_integration_skeletons_summarise_themselves(self) -> None:
        funcional = documento_pdf.Documento(self.iniciar("funcional"))
        funcional.revisar()
        html = funcional.html()
        self.assertIn("«Filas» cuenta renglones", html)
        self.assertIn('class="matriz"', html)
        self.assertNotIn("<th>Código</th>", html.replace(' style="width:22%"', ""))
        self.carpeta = self.origen / "guia"
        result = run("iniciar", "--tipo", "tecnico", "--variante", "integracion", "--destino", str(self.carpeta))
        self.assertEqual(result.returncode, 0, result.stdout)
        guia = documento_pdf.Documento(self.carpeta / "documento.json")
        guia.revisar()
        self.assertEqual(guia.errores, [])
        html = guia.html()
        for pieza in ('class="casilla"', 'class="firmante"', "aviso cambio", "Respuesta esperada"):
            with self.subTest(pieza=pieza):
                self.assertIn(pieza, html)

    def test_page_formats_follow_the_type(self) -> None:
        pruebas = documento_pdf.Documento(self.iniciar("pruebas"))
        self.assertEqual(pruebas.tamano, "a4-horizontal")
        self.assertIn("size:A4 landscape", pruebas.html())
        self.cambiar("documento.json", orientacion="diagonal")
        self.assertIn("«orientacion» es vertical u horizontal", self.revisar().stdout)
        for tipo, tamano in (("comparacion", "apaisado"), ("ficha", "a4")):
            with self.subTest(tipo=tipo):
                self.carpeta = self.origen / tipo
                documento = documento_pdf.Documento(self.iniciar(tipo))
                self.assertEqual(documento.tamano, tamano)
        ficha = documento_pdf.Documento(self.carpeta / "documento.json")
        ficha.revisar()
        self.assertEqual(ficha.errores, [])
        html = ficha.html()
        self.assertIn('class="ficha-cab"', html)
        self.assertNotIn('class="portada"', html)
        self.assertNotIn("Historial de versiones", html)
        self.assertIn('class="firma"', html)
        self.cambiar("documento.json", orientacion="horizontal")
        self.assertIn("sólo vale en los documentos A4 con portada", self.revisar().stdout)

    def test_tutorial_series_links_its_neighbours(self) -> None:
        ruta = self.iniciar("tutorial")
        self.cambiar("documento.json", serie={"nombre": "Panel", "numero": 3, "total": 16, "anterior": "Tutorial 2", "siguiente": "Tutorial 4"})
        documento = documento_pdf.Documento(ruta)
        documento.revisar()
        self.assertEqual(documento.errores, [])
        html = documento.html()
        self.assertIn("Panel · Tutorial 3 de 16", html)
        self.assertIn("<b>Sigue:</b> Tutorial 4", html)
        self.assertIn('<div class="cierre"><h2>Historial de versiones</h2>', html)
        self.cambiar("documento.json", serie={"nombre": "Panel", "numero": 5, "total": 2})
        self.assertIn("«serie» lleva nombre y numero", self.revisar().stdout)
        self.cambiar("documento.json", tipo="informe", serie={"nombre": "Panel", "numero": 1})
        self.assertIn("«serie» sólo vale en un tutorial", self.revisar().stdout)

    def test_business_documents_carry_no_outgoing_notices_or_commands(self) -> None:
        self.iniciar("negocio")
        for origen, nombre in (("integracion", "aviso-estado"), ("tecnico", "despliegue")):
            with self.subTest(pieza=nombre):
                self.piezas(pieza=self.base(origen)[nombre])
                self.assertIn("un documento de negocio no lleva endpoints ni credenciales, avisos salientes ni comandos", self.revisar().stdout)

    def test_closed_notice_set_includes_change_and_done(self) -> None:
        self.iniciar()
        self.contenido('<section data-titulo="A"><div class="aviso cambio"><span class="etiqueta">Cambio</span><div>x</div></div>'
                       '<div class="aviso listo"><span class="etiqueta">Listo</span><div>x</div></div></section>')
        (self.carpeta / "piezas.json").write_text("{}", encoding="utf-8")
        self.assertNotIn("ERROR", self.revisar().stdout)
        self.contenido('<section data-titulo="A"><div class="aviso urgente"><span class="etiqueta">X</span><div>x</div></div></section>')
        self.assertIn("aviso fuera del juego permitido", self.revisar().stdout)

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
