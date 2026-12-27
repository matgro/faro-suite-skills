#!/usr/bin/env python3
"""Arma y controla los PDF de un workspace FARO con una estructura fija.

Sólo biblioteca estándar para revisar y generar; `pypdf` es opcional al generar
(números de página del índice y propiedades del archivo) y obligatorio para verificar.
"""
from __future__ import annotations

import argparse
from datetime import date
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import piezas_tecnicas  # noqa: E402
import piezas_documento  # noqa: E402,F401  registra sus piezas en piezas_tecnicas

SKILL = Path(__file__).resolve().parents[1]
CSS = SKILL / "assets" / "plantilla.css"
TIPOS = {
    "tecnico": "a4", "funcional": "a4", "negocio": "a4",
    "tutorial": "a4", "informe": "a4", "pruebas": "a4", "ficha": "a4",
    "marca": "apaisado", "comparacion": "apaisado",
}
TAMANOS = {"a4": (595.0, 842.0), "a4-horizontal": (842.0, 595.0), "apaisado": (960.0, 540.0)}
VARIANTES = {("tecnico", "integracion")}
SOLO_TECNICAS = {"endpoint", "credenciales", "webhook", "comandos", "interfaces"}
PILLS = {"ok", "info", "espera", "no", "neutro"}
AVISOS = {"nota", "regla", "importante", "riesgo", "cambio", "listo"}
NOMBRE_CANONICO = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}_(?:general|(?:RM|BUG|TEC|INC)-[0-9]{4}|(?:DF|ADR|RFC)-[0-9]{3})"
    r"_[a-z0-9]+(?:-[a-z0-9]+)*_v[0-9]{2,}\.pdf"
)
HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")
PIEZA = re.compile(r"<div\s+data-pieza=\"([^\"]*)\"\s*>\s*</div\s*>", re.IGNORECASE)
SECCION = re.compile(r"<section\b([^>]*)>", re.IGNORECASE)
ATRIBUTO = re.compile(r"([\w-]+)\s*=\s*\"([^\"]*)\"")
CHROME_ENV = "FARO_CHROME"
CHROME_RUTAS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
)
CHROME_NOMBRES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome")


class Problema(Exception):
    """Error de uso o de contenido que impide generar."""


def leer_json(ruta: Path) -> dict:
    try:
        dato = json.loads(ruta.read_text(encoding="utf-8"))
    except OSError as error:
        raise Problema(f"no se puede leer {ruta}: {error}") from error
    except json.JSONDecodeError as error:
        raise Problema(f"{ruta.name} no es JSON válido: {error}") from error
    if not isinstance(dato, dict):
        raise Problema(f"{ruta.name} debe ser un objeto JSON")
    return dato


def texto(dato: dict, clave: str) -> str:
    valor = dato.get(clave)
    return valor.strip() if isinstance(valor, str) else ""


def es_fecha(valor: str) -> bool:
    try:
        date.fromisoformat(valor)
    except ValueError:
        return False
    return True


def fecha_larga(valor: str) -> str:
    meses = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
    dia = date.fromisoformat(valor)
    return f"{dia.day} de {meses[dia.month - 1]} de {dia.year}"


def mezclar(color: str, proporcion: float) -> str:
    """Mezcla un color con blanco; proporcion es la parte del color."""
    canales = [int(color[indice:indice + 2], 16) for indice in (1, 3, 5)]
    return "#" + "".join(f"{round(255 - (255 - canal) * proporcion):02X}" for canal in canales)


def sobre(color: str) -> str:
    """Color de texto legible sobre un fondo."""
    canales = [int(color[indice:indice + 2], 16) / 255 for indice in (1, 3, 5)]
    lineal = [canal / 12.92 if canal <= 0.03928 else ((canal + 0.055) / 1.055) ** 2.4 for canal in canales]
    luminancia = 0.2126 * lineal[0] + 0.7152 * lineal[1] + 0.0722 * lineal[2]
    return "#111111" if luminancia > 0.45 else "#FFFFFF"


class Documento:
    def __init__(self, ruta_documento: Path, ruta_marca: Path | None = None) -> None:
        self.ruta = ruta_documento.resolve()
        self.carpeta = self.ruta.parent
        self.dato = leer_json(self.ruta)
        self.ruta_marca = self._ubicar_marca(ruta_marca)
        self.marca = leer_json(self.ruta_marca)
        self.ruta_contenido = self.carpeta / (texto(self.dato, "contenido") or "contenido.html")
        try:
            crudo = self.ruta_contenido.read_text(encoding="utf-8")
        except OSError as error:
            raise Problema(f"no se puede leer el contenido {self.ruta_contenido}: {error}") from error
        # Los comentarios son notas de quien redacta: no se revisan ni se imprimen.
        self.contenido = re.sub(r"<!--.*?-->", "", crudo, flags=re.DOTALL)
        self.ruta_piezas = self.carpeta / (texto(self.dato, "piezas") or "piezas.json")
        self.piezas = leer_json(self.ruta_piezas) if self.ruta_piezas.is_file() else {}
        self.tipo = texto(self.dato, "tipo")
        self.formato = TIPOS.get(self.tipo, "a4")
        self.ficha = self.tipo == "ficha"
        self.horizontal = self.formato == "a4" and self.dato.get("orientacion") == "horizontal"
        self.tamano = "a4-horizontal" if self.horizontal else self.formato
        self.capitulos: list[dict] = []
        self.errores: list[str] = []
        self.avisos: list[str] = []

    def _ubicar_marca(self, indicada: Path | None) -> Path:
        candidatas = [indicada] if indicada else []
        if texto(self.dato, "marca"):
            candidatas.append(self.carpeta / texto(self.dato, "marca"))
        candidatas += [self.carpeta / "marca.json", self.carpeta.parent / "marca.json"]
        for candidata in candidatas:
            if candidata and candidata.is_file():
                return candidata.resolve()
        raise Problema("falta marca.json: indicarlo con --marca o guardarlo junto a la carpeta del documento")

    # ------------------------------------------------------------ revisión
    def revisar(self) -> None:
        dato, marca = self.dato, self.marca
        if self.tipo not in TIPOS:
            self.errores.append(f"tipo inválido: usar uno de {', '.join(TIPOS)}")
        if "orientacion" in dato and (dato["orientacion"] not in ("vertical", "horizontal") or self.formato != "a4" or self.ficha):
            self.errores.append("documento.json: «orientacion» es vertical u horizontal, y sólo vale en los documentos A4 con portada")
        serie = dato.get("serie")
        if serie is not None:
            if self.tipo != "tutorial":
                self.errores.append("documento.json: «serie» sólo vale en un tutorial")
            elif (not isinstance(serie, dict) or not texto(serie, "nombre") or not isinstance(serie.get("numero"), int) or isinstance(serie.get("numero"), bool)
                  or set(serie) - {"nombre", "numero", "total", "anterior", "siguiente"}
                  or ("total" in serie and (not isinstance(serie["total"], int) or serie["total"] < serie["numero"]))):
                self.errores.append("documento.json: «serie» lleva nombre y numero; total, anterior y siguiente son opcionales")
        for clave in ("titulo", "bajada", "version", "fecha", "audiencia") + (() if self.ficha else ("proposito",)):
            if not texto(dato, clave):
                self.errores.append(f"documento.json: falta «{clave}»")
        if texto(dato, "fecha") and not es_fecha(texto(dato, "fecha")):
            self.errores.append("documento.json: «fecha» debe ser AAAA-MM-DD")
        historial = dato.get("historial")
        if self.ficha and historial is None:
            pass
        elif not isinstance(historial, list) or not historial:
            self.errores.append("documento.json: «historial» necesita al menos una versión")
        else:
            for fila in historial:
                if not isinstance(fila, dict) or not all(texto(fila, clave) for clave in ("version", "fecha", "cambios")):
                    self.errores.append("documento.json: cada fila de «historial» lleva version, fecha y cambios")
                    break
                if not es_fecha(texto(fila, "fecha")):
                    self.errores.append(f"documento.json: fecha inválida en el historial ({texto(fila, 'fecha')})")
            else:
                if texto(historial[-1], "version") != texto(dato, "version"):
                    self.errores.append("documento.json: la última fila del historial debe ser la versión del documento")
        fuentes = dato.get("fuentes", [])
        if not isinstance(fuentes, list) or any(not isinstance(fila, dict) or not texto(fila, "fuente") for fila in fuentes):
            self.errores.append("documento.json: «fuentes» es una lista de objetos con fuente y alcance")

        if not texto(marca, "nombre"):
            self.errores.append("marca.json: falta «nombre»")
        colores = marca.get("colores") if isinstance(marca.get("colores"), dict) else {}
        if not HEX.match(str(colores.get("principal", ""))):
            self.errores.append("marca.json: «colores.principal» debe ser un color #RRGGBB")
        for clave in ("secundario", "tinta"):
            if clave in colores and not HEX.match(str(colores[clave])):
                self.errores.append(f"marca.json: «colores.{clave}» debe ser un color #RRGGBB")
        for clave in ("logo", "logo_sobre_oscuro"):
            if texto(marca, clave) and not (self.ruta_marca.parent / texto(marca, clave)).is_file():
                self.errores.append(f"marca.json: no existe el archivo de «{clave}»")
        firma = marca.get("firma")
        if firma is not None and (not isinstance(firma, dict) or not texto(firma, "nombre")):
            self.errores.append("marca.json: «firma» necesita al menos «nombre»")
        if isinstance(firma, dict) and texto(firma, "logo") and not (self.ruta_marca.parent / texto(firma, "logo")).is_file():
            self.errores.append("marca.json: no existe el archivo de «firma.logo»")
        fuente = marca.get("fuente")
        if fuente is not None:
            archivos = fuente.get("archivos") if isinstance(fuente, dict) else None
            if not isinstance(fuente, dict) or not texto(fuente, "familia") or not isinstance(archivos, list) or not archivos:
                self.errores.append("marca.json: «fuente» lleva familia y archivos")
            else:
                for archivo in archivos:
                    ruta = self.ruta_marca.parent / str(archivo.get("ruta", "")) if isinstance(archivo, dict) else None
                    if ruta is None or not ruta.is_file():
                        self.errores.append("marca.json: no existe un archivo de «fuente.archivos»")
                self.avisos.append("fuente propia: usar archivos de un solo peso; una fuente variable rompe la búsqueda de texto")
        self._revisar_contenido()
        self._revisar_piezas()

    def _revisar_piezas(self) -> None:
        confidencial = "confidencial" in texto(self.dato, "confidencialidad").casefold()
        errores, avisos = piezas_tecnicas.revisar(self.piezas, confidencial, self.carpeta)
        self.errores += errores
        self.avisos += avisos
        usadas = PIEZA.findall(self.contenido)
        for identificador in usadas:
            if identificador not in self.piezas:
                self.errores.append(f"contenido: la pieza «{identificador}» no está en {self.ruta_piezas.name}")
        for identificador in sorted(set(usadas)):
            if usadas.count(identificador) > 1:
                self.errores.append(f"contenido: la pieza «{identificador}» se usa más de una vez")
        for identificador in self.piezas:
            if identificador not in usadas:
                self.avisos.append(f"pieza «{identificador}» declarada y sin usar en el contenido")
        if re.search(r"data-pieza", PIEZA.sub("", self.contenido)):
            self.errores.append('contenido: una pieza se ubica con <div data-pieza="id"></div>, vacío y sin otros atributos')
        for hallazgo in piezas_tecnicas.posibles_secretos(self.contenido):
            self.errores.append(f"contenido: parece contener {hallazgo} real; usar un valor de ejemplo")
        tipos = {pieza.get("tipo") for pieza in self.piezas.values() if isinstance(pieza, dict)}
        if self.tipo == "negocio" and tipos & SOLO_TECNICAS:
            self.errores.append("un documento de negocio no lleva endpoints ni credenciales, avisos salientes ni comandos")
        if self.tipo == "negocio" and any(isinstance(p, dict) and (p.get("codigo") or p.get("detalle")) for pieza in self.piezas.values() if isinstance(pieza, dict)
                                          for p in [*piezas_tecnicas._lista(pieza, "estados"), *piezas_tecnicas._lista(pieza, "nodos")]):
            self.errores.append("un documento de negocio no lleva nombres técnicos en sus diagramas («codigo», «detalle»)")
        if len([1 for p in self.piezas.values() if isinstance(p, dict) and p.get("tipo") in ("endpoint", "webhook")]) >= 3 and "interfaces" not in tipos:
            self.avisos.append("el documento declara tres o más operaciones y ningún resumen de interfaces (pieza «interfaces»)")
        if self.tipo == "pruebas" and "casos-de-prueba" not in tipos:
            self.avisos.append("un plan de pruebas lleva sus casos declarados (pieza «casos-de-prueba»)")
        if self.tipo == "comparacion" and "opciones" not in tipos:
            self.avisos.append("una comparación lleva sus opciones declaradas (pieza «opciones»)")
        if self.tipo == "funcional" and "funcionalidades" not in tipos and "matriz" not in tipos:
            self.avisos.append("un documento funcional declara sus funcionalidades o su matriz de permisos (piezas «funcionalidades», «matriz»)")
        if "endpoint" in tipos and "datos-sensibles" not in tipos:
            self.avisos.append("el documento declara una API y ninguna pieza de datos sensibles")
        if "endpoint" in tipos and not any(p.get("tipo") == "tabla" and p.get("clase") == "ambientes" for p in self.piezas.values() if isinstance(p, dict)):
            self.avisos.append("el documento declara una API y ninguna tabla de ambientes")

    def _revisar_contenido(self) -> None:
        html = self.contenido
        secciones = SECCION.findall(html)
        if not secciones:
            self.errores.append("contenido: no hay capítulos; cada uno es un <section data-titulo=\"…\">")
        if len(secciones) != len(re.findall(r"</section\s*>", html, re.IGNORECASE)):
            self.errores.append("contenido: hay un <section> sin cerrar o de más")
        for atributos in secciones:
            if not dict(ATRIBUTO.findall(atributos)).get("data-titulo", "").strip():
                self.errores.append("contenido: un <section> no tiene data-titulo")
        fuera_de_capitulo = re.sub(r"<section\b.*?</section\s*>", "", html, flags=re.IGNORECASE | re.DOTALL)
        if fuera_de_capitulo.strip():
            self.errores.append("contenido: hay texto fuera de los capítulos")
        sin_svg = re.sub(r"<svg\b.*?</svg\s*>", "", html, flags=re.IGNORECASE | re.DOTALL)
        for etiqueta, motivo in (("h1", "los títulos de capítulo los arma el generador"), ("style", "el estilo es el de la plantilla"), ("script", "no se admite código")):
            if re.search(rf"<{etiqueta}\b", sin_svg, re.IGNORECASE):
                self.errores.append(f"contenido: no usar <{etiqueta}>; {motivo}")
        if re.search(r"font-(?:size|family)\s*:", sin_svg, re.IGNORECASE):
            self.errores.append("contenido: no cambiar tamaño ni fuente; los fija la plantilla")
        for clases in re.findall(r"class=\"([^\"]*)\"", sin_svg):
            partes = clases.split()
            if "pill" in partes and (set(partes) - {"pill"}) - PILLS:
                self.errores.append(f"contenido: pill fuera del juego permitido ({clases}); usar {', '.join(sorted(PILLS))}")
            if "aviso" in partes and (set(partes) - {"aviso"}) - AVISOS:
                self.errores.append(f"contenido: aviso fuera del juego permitido ({clases}); usar {', '.join(sorted(AVISOS))}")
        if len(re.findall(r"class=\"[^\"]*\baviso\b", sin_svg)) > len(re.findall(r"class=\"etiqueta\"", sin_svg)):
            self.errores.append("contenido: cada aviso lleva su <span class=\"etiqueta\">")
        for imagen in re.findall(r"<img\b[^>]*>", html, re.IGNORECASE):
            atributos = dict(ATRIBUTO.findall(imagen))
            origen = atributos.get("src", "")
            if re.match(r"(?:https?:)?//", origen):
                self.errores.append(f"contenido: imagen remota ({origen}); guardarla junto al documento")
            elif not origen.startswith("data:") and not (self.carpeta / origen).is_file():
                self.errores.append(f"contenido: no existe la imagen {origen}")
            if not atributos.get("alt", "").strip():
                self.errores.append(f"contenido: imagen sin texto alternativo ({origen})")
        if len(re.findall(r"<figure\b", html, re.IGNORECASE)) > len(re.findall(r"<figcaption\b", html, re.IGNORECASE)):
            self.avisos.append("contenido: hay figuras sin epígrafe")
        for tamano in re.findall(r"font-size=\"([0-9.]+)", html):
            if float(tamano) < 8:
                self.avisos.append("contenido: un diagrama tiene texto de menos de 8; comprobar que se lea al tamaño final")
                break
        if self.tipo == "negocio" and re.search(r"<(?:pre|code)\b", html, re.IGNORECASE):
            self.errores.append("contenido: un documento de negocio no lleva código")
        if self.ficha and len(re.sub(r"<[^>]+>", " ", html)) > 5200:
            self.avisos.append("contenido: una ficha entra en una o dos páginas; si es más larga, usar otro tipo")
        if self.tipo == "tutorial" and "pasos-lista" not in html:
            self.avisos.append("contenido: un tutorial lleva pasos numerados (ol.pasos-lista)")
        con_resumen = any(isinstance(pieza, dict) and pieza.get("tipo") == "resumen-pruebas" for pieza in self.piezas.values())
        if self.tipo == "informe" and "cifras" not in html and not con_resumen:
            self.avisos.append("contenido: un informe abre con sus números (div.cifras)")

    # ------------------------------------------------------------ armado
    def _uri(self, base: Path, relativa: str) -> str:
        return (base / relativa).resolve().as_uri()

    def _logo(self, clave: str = "logo") -> str:
        marca = self.marca
        archivo = texto(marca, clave) or texto(marca, "logo")
        nombre = escape(texto(marca, "nombre"))
        if not archivo:
            return nombre
        imagen = f'<img src="{self._uri(self.ruta_marca.parent, archivo)}" alt="{nombre}">'
        return imagen if marca.get("logo_incluye_nombre") else f"{imagen}<span>{nombre}</span>"

    def _variables(self) -> str:
        marca = self.marca
        colores = marca.get("colores", {})
        principal = colores["principal"]
        secundario = colores.get("secundario", "#111111")
        tinta = colores.get("tinta", "#111111")
        fuente = marca.get("fuente") or {}
        familia = f'"{fuente["familia"]}", ' if fuente else ""
        caras = "".join(
            f'@font-face{{ font-family:"{fuente["familia"]}"; src:url("{self._uri(self.ruta_marca.parent, archivo["ruta"])}");'
            f' font-weight:{archivo.get("peso", 400)}; font-style:{archivo.get("estilo", "normal")}; }}\n'
            for archivo in fuente.get("archivos", [])
        )
        self.familia = f"{familia}Helvetica, Arial, sans-serif"
        return (
            f"{caras}:root{{ --marca:{principal}; --marca-2:{secundario}; --tinta:{tinta}; --oscuro:{secundario};"
            f" --sobre-marca:{sobre(principal)}; --marca-suave:{mezclar(principal, .08)}; --marca-linea:{mezclar(principal, .32)};"
            f" --gris:#5B6470; --linea:#DCDFE4; --suave:#F6F7F8; --fuente:{self.familia};"
            f" --mono:Menlo, Consolas, \"Courier New\", monospace; }}\n"
        )

    def _paginas(self) -> str:
        pie = f"{texto(self.marca, 'nombre')} · {self.titulo_corto}".replace("\\", "").replace('"', "'")
        caja = f"font-family:{self.familia}; font-size:8pt; color:#6B7280;"
        if self.formato == "a4":
            return (
                f"@page{{ size:A4{' landscape' if self.horizontal else ''}; margin:0 0 {15 if self.horizontal else 17}mm 0;\n"
                f' @bottom-left{{ content:"{pie}"; {caja} margin-left:18mm; }}\n'
                f' @bottom-right{{ content:counter(page) " / " counter(pages); {caja} margin-right:18mm; }} }}\n'
                "@page portada{ margin:0; @bottom-left{ content:none; } @bottom-right{ content:none; } }\n"
            )
        return (
            "@page{ size:338.67mm 190.5mm; margin:14mm 18mm 13mm 18mm;\n"
            f' @bottom-left{{ content:"{pie}"; {caja} }}\n'
            f' @bottom-right{{ content:counter(page); {caja} }} }}\n'
            "@page portada{ margin:0; @bottom-left{ content:none; } @bottom-right{ content:none; } }\n"
        )

    def _capitulos(self) -> str:
        self.capitulos = []
        apaisado = self.formato == "apaisado"

        def abrir(coincidencia: re.Match) -> str:
            atributos = dict(ATRIBUTO.findall(coincidencia.group(1)))
            numero = len(self.capitulos) + 1
            titulo = atributos.get("data-titulo", "").strip()
            identificador = f"cap-{numero:02d}"
            self.capitulos.append({"n": numero, "id": identificador, "titulo": titulo})
            clases = " ".join(["capitulo", *atributos.get("class", "").split(), *(["lamina-pagina"] if apaisado else [])])
            bajada = atributos.get("data-bajada", "").strip()
            bajada_html = f'<p class="bajada">{escape(bajada)}</p>' if bajada else ""
            if self.ficha:
                cabeza = f'<h1 class="ficha-titulo">{escape(titulo)}</h1>{bajada_html}'
            elif apaisado:
                etiqueta = atributos.get("data-etiqueta", "").strip()
                etiqueta_html = f'<span class="pill-cap">{escape(etiqueta)}</span>' if etiqueta else ""
                cabeza = (
                    f'<div class="enc"><div class="num">{numero:02d}</div><div>{etiqueta_html}'
                    f"<h1>{escape(titulo)}</h1>{bajada_html}</div></div>"
                )
            else:
                cabeza = f'<h1><span class="n">{numero:02d}.</span> {escape(titulo)}</h1>{bajada_html}'
            return f'<section id="{identificador}" class="{clases}">{cabeza}'

        figuras = iter(range(1, 1000))

        def ubicar(coincidencia: re.Match) -> str:
            identificador = coincidencia.group(1)
            pieza = self.piezas[identificador]
            piezas_tecnicas.CONTEXTO.update({"piezas": self.piezas, "carpeta": self.carpeta})
            numero = next(figuras) if pieza["tipo"] in piezas_tecnicas.CON_FIGURA else 0
            return piezas_tecnicas.dibujar(identificador, pieza, numero)

        return PIEZA.sub(ubicar, SECCION.sub(abrir, self.contenido))

    def _indice(self, paginas: dict[str, int]) -> str:
        filas = "".join(
            f'<li><a href="#{capitulo["id"]}"><span class="n">{capitulo["n"]:02d}</span>'
            f'<span class="t">{escape(capitulo["titulo"])}</span>'
            f'<span class="p">{paginas.get(capitulo["id"], "")}</span></a></li>'
            for capitulo in self.capitulos
        )
        return f"<ol>{filas}</ol>"

    def _final(self) -> str:
        dato, marca = self.dato, self.marca
        partes = []
        if dato.get("fuentes"):
            filas = "".join(
                f"<tr><td>{escape(texto(fila, 'fuente'))}</td><td>{escape(texto(fila, 'alcance'))}</td></tr>" for fila in dato["fuentes"]
            )
            partes.append(f'<h2>Fuentes</h2><table class="plana"><thead><tr><th>Fuente</th><th>Versión o alcance</th></tr></thead><tbody>{filas}</tbody></table>')
        serie = dato.get("serie") or {}
        if texto(serie, "siguiente") or texto(serie, "anterior"):
            lineas = [f"<b>{nombre}:</b> {escape(texto(serie, clave))}" for clave, nombre in (("anterior", "Anterior"), ("siguiente", "Sigue")) if texto(serie, clave)]
            partes.insert(0, f'<div class="aviso nota"><span class="etiqueta">{escape(texto(serie, "nombre"))}</span><div>{"<br>".join(lineas)}</div></div>')
        cierre = ""
        if dato.get("historial"):
            filas = "".join(
                f"<tr><td>{escape(texto(fila, 'version'))}</td><td>{fecha_larga(texto(fila, 'fecha'))}</td><td>{escape(texto(fila, 'cambios'))}</td></tr>"
                for fila in dato["historial"]
            )
            cierre = (
                '<h2>Historial de versiones</h2><table class="plana"><thead><tr><th style="width:16%">Versión</th>'
                f'<th style="width:26%">Fecha</th><th>Cambios</th></tr></thead><tbody>{filas}</tbody></table>'
            )
        rubro = f" · {escape(texto(marca, 'rubro'))}" if texto(marca, "rubro") else ""
        firma = marca.get("firma") or {}
        autor = ""
        if firma:
            logo = f'<img src="{self._uri(self.ruta_marca.parent, texto(firma, "logo"))}" alt="">' if texto(firma, "logo") else ""
            url = f'<span class="url">{escape(texto(firma, "url"))}</span>' if texto(firma, "url") else ""
            autor = f'<div class="autor">{logo}<span>{escape(texto(firma, "texto") or "Desarrollado por")} <b>{escape(texto(firma, "nombre"))}</b>{url}</span></div>'
        partes.append(
            f'<div class="cierre">{cierre}<div class="firma"><div class="t1">{escape(texto(marca, "nombre"))}{rubro}</div>'
            f'<div>{escape(texto(dato, "titulo"))}. Versión {escape(texto(dato, "version"))}.</div>{autor}</div></div>'
        )
        return "".join(partes)

    def html(self, paginas: dict[str, int] | None = None) -> str:
        dato, marca = self.dato, self.marca
        paginas = paginas or {}
        self.titulo_corto = texto(dato, "titulo_corto") or texto(dato, "titulo")
        variables = self._variables()
        estilo = variables + self._paginas() + CSS.read_text(encoding="utf-8")
        cuerpo = self._capitulos()
        nombre = escape(texto(marca, "nombre"))
        rubro = escape(texto(marca, "rubro"))
        version, fecha = escape(texto(dato, "version")), fecha_larga(texto(dato, "fecha"))
        confidencial = escape(texto(dato, "confidencialidad") or "Uso interno")
        con_indice = dato.get("indice", len(self.capitulos) >= 3) is not False and len(self.capitulos) >= 2 and not self.ficha
        serie = dato.get("serie") or {}
        if serie:
            de = f" de {serie['total']}" if serie.get("total") else ""
            rubro = escape(f"{texto(serie, 'nombre')} · Tutorial {serie['numero']}{de}")
        self.con_indice = bool(con_indice)
        indice = self._indice(paginas) if con_indice else ""
        antetitulo = " · ".join(parte for parte in (nombre, rubro) if parte)
        cabeza = (
            f'<!doctype html>\n<html lang="{escape(texto(dato, "idioma") or "es")}"><head><meta charset="utf-8">'
            f"<title>{nombre} · {escape(texto(dato, 'titulo'))}</title>"
            f'<meta name="description" content="{escape(texto(dato, "bajada"))}">'
            f"<style>\n{estilo}</style></head>\n"
        )
        if self.formato == "a4":
            segundo = dato.get("dato") if isinstance(dato.get("dato"), dict) else {}
            segundo_html = f"<div><b>{escape(texto(segundo, 'etiqueta'))}</b>{escape(texto(segundo, 'valor'))}</div>" if texto(segundo, "etiqueta") else "<div></div>"
            pill = escape(texto(dato, "pill") or f"{texto(marca, 'nombre')} · v{texto(dato, 'version')}")
            indice_html = f'<nav class="indice"><h2>Contenido</h2>{indice}</nav>' if con_indice else ""
            def hoja(inicio: str) -> str:
                return (
                    f'<table class="hoja"><thead><tr><td><div class="cabecera"><div class="marca">{self._logo()}</div>'
                    f'<div class="doc"><span class="t">{escape(self.titulo_corto)}</span><span class="pill-doc">{pill}</span></div></div></td></tr></thead>\n'
                    f'<tbody><tr><td><div class="cuerpo">{inicio}\n{cuerpo}\n<div class="final">{self._final()}</div></div></td></tr></tbody></table>\n'
                    "</body></html>\n"
                )

            if self.ficha:
                return (
                    f'{cabeza}<body class="a4 ficha tipo-ficha">\n' + hoja(
                        f'<div class="ficha-cab"><p class="antetitulo">{antetitulo}</p><p class="titulo">{escape(texto(dato, "titulo"))}</p>'
                        f'<p class="subtitulo">{escape(texto(dato, "bajada"))}</p><p class="datos"><span>Versión {version} · {fecha}</span>'
                        f'<span>Audiencia: {escape(texto(dato, "audiencia"))}</span><span>{confidencial}</span></p></div>')
                )
            return (
                f'{cabeza}<body class="a4{" horizontal" if self.horizontal else ""} tipo-{self.tipo}">\n'
                f'<div class="portada"><div class="franja"></div><div class="logo">{self._logo()}</div><div class="bloque">'
                f'<p class="antetitulo">{antetitulo}</p><p class="titulo">{escape(texto(dato, "titulo"))}</p>'
                f'<p class="subtitulo">{escape(texto(dato, "bajada"))}</p>'
                f'<div class="datos"><div><b>Versión del documento</b>{version} · {fecha}</div>{segundo_html}</div>'
                f'<div class="aviso regla"><span class="etiqueta">Propósito</span><div>{escape(texto(dato, "proposito"))}</div></div></div>'
                f'<div class="pie"><span>Audiencia: {escape(texto(dato, "audiencia"))}</span><span>{confidencial}</span></div></div>\n'
                + hoja(indice_html)
            )
        contacto = escape(texto(marca, "contacto"))
        return (
            f'{cabeza}<body class="apaisado tipo-{self.tipo}">\n'
            f'<div class="lamina-pagina oscura tapa"><div class="logo">{self._logo("logo_sobre_oscuro")}</div>'
            f'<p class="antetitulo">{escape(self.titulo_corto)} · v{version}</p><p class="titulo">{escape(texto(dato, "titulo"))}</p>'
            f'<p class="subtitulo">{escape(texto(dato, "bajada"))}</p>'
            f'<div class="pie"><span>Audiencia: {escape(texto(dato, "audiencia"))}</span><span>{fecha} · {confidencial}</span></div></div>\n'
            f'<div class="lamina-pagina"><div class="indice"><div><p class="lema">{escape(texto(dato, "proposito"))}</p></div>'
            f'<nav><h2>Contenido</h2>{indice}</nav></div></div>\n'
            f'<div class="cuerpo">{cuerpo}\n<div class="lamina-pagina final">{self._final()}</div></div>\n'
            f'<div class="lamina-pagina oscura contratapa"><div class="logo">{self._logo("logo_sobre_oscuro")}</div>'
            f'<div class="contacto">{contacto}</div>'
            f'<div class="pie"><span>{escape(self.titulo_corto)} · v{version}</span><span>{fecha}</span></div></div>\n'
            "</body></html>\n"
        )


def buscar_chrome() -> str:
    indicado = os.environ.get(CHROME_ENV)
    if indicado:
        if Path(indicado).is_file():
            return indicado
        raise Problema(f"{CHROME_ENV} apunta a un archivo que no existe")
    for ruta in CHROME_RUTAS:
        if Path(ruta).is_file():
            return ruta
    for nombre in CHROME_NOMBRES:
        encontrado = shutil.which(nombre)
        if encontrado:
            return encontrado
    raise Problema(f"no se encontró Chrome, Chromium ni Edge: instalarlo o indicar su ruta en {CHROME_ENV}")


def imprimir(chrome: str, origen: Path, destino: Path) -> None:
    orden = [
        chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
        "--allow-file-access-from-files", "--virtual-time-budget=8000", f"--print-to-pdf={destino}", origen.as_uri(),
    ]
    try:
        resultado = subprocess.run(orden, capture_output=True, text=True, timeout=240)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Problema(f"Chrome no pudo imprimir el documento: {error}") from error
    if resultado.returncode != 0 or not destino.is_file() or destino.stat().st_size == 0:
        raise Problema("Chrome no generó el PDF: " + resultado.stderr.strip()[-400:])


def con_pypdf():
    try:
        import pypdf  # type: ignore
    except ImportError:
        return None
    return pypdf


def paginas_de_capitulos(pypdf, ruta: Path) -> dict[str, int]:
    lector = pypdf.PdfReader(str(ruta))
    paginas: dict[str, int] = {}
    for nombre, destino in lector.named_destinations.items():
        clave = nombre.lstrip("/")
        if clave.startswith("cap-"):
            try:
                paginas[clave] = lector.get_destination_page_number(destino) + 1
            except Exception:  # un destino ilegible sólo deja ese renglón sin número
                continue
    return paginas


def anotar_propiedades(pypdf, ruta: Path, documento: Documento) -> None:
    marca, dato = documento.marca, documento.dato
    firma = marca.get("firma") or {}
    escritor = pypdf.PdfWriter(clone_from=str(ruta))
    escritor.add_metadata({
        "/Title": f"{texto(marca, 'nombre')} · {texto(dato, 'titulo')}",
        "/Author": texto(firma, "nombre") or texto(marca, "nombre"),
        "/Subject": texto(dato, "bajada"),
        "/Keywords": f"{documento.tipo}, versión {texto(dato, 'version')}",
        "/Creator": "FARO · faro-documentos-pdf",
    })
    temporal = ruta.with_suffix(".tmp.pdf")
    with temporal.open("wb") as salida:
        escritor.write(salida)
    temporal.replace(ruta)


def mostrar(documento: Documento) -> bool:
    for aviso in documento.avisos:
        print(f"AVISO: {aviso}")
    for error in documento.errores:
        print(f"ERROR: {error}")
    return not documento.errores


def orden_revisar(argumentos: argparse.Namespace) -> int:
    documento = Documento(argumentos.documento, argumentos.marca)
    documento.revisar()
    if not mostrar(documento):
        return 2
    print(f"OK: {documento.tipo}, {len(SECCION.findall(documento.contenido))} capítulos; se puede generar")
    return 0


def orden_generar(argumentos: argparse.Namespace) -> int:
    documento = Documento(argumentos.documento, argumentos.marca)
    documento.revisar()
    salida = argumentos.salida.resolve()
    if salida.suffix.lower() != ".pdf":
        documento.errores.append("la salida debe terminar en .pdf")
    if salida.parent.name == "entregables" and not NOMBRE_CANONICO.fullmatch(salida.name):
        documento.errores.append("nombre fuera de formato para entregables: <AAAA-MM-DD>_<ID|general>_<descripcion>_v<NN>.pdf")
    if salida.exists() and not argumentos.reemplazar:
        documento.errores.append(f"ya existe {salida.name}: una modificación lleva la versión siguiente; --reemplazar sólo para rehacer un PDF todavía no entregado")
    if not salida.parent.is_dir():
        documento.errores.append(f"no existe la carpeta de salida {salida.parent}")
    if not mostrar(documento):
        return 2
    chrome = buscar_chrome()
    origen = documento.carpeta / "index.html"
    origen.write_text(documento.html(), encoding="utf-8")
    temporal = salida.with_name(salida.stem + ".parcial.pdf")
    try:
        imprimir(chrome, origen, temporal)
        pypdf = con_pypdf()
        if pypdf is not None:
            if documento.con_indice:
                paginas = paginas_de_capitulos(pypdf, temporal)
                if paginas:
                    origen.write_text(documento.html(paginas), encoding="utf-8")
                    imprimir(chrome, origen, temporal)
            anotar_propiedades(pypdf, temporal, documento)
        temporal.replace(salida)
    finally:
        if temporal.exists():
            temporal.unlink()
    print(f"OK: {salida}")
    if pypdf is None:
        print("AVISO: sin pypdf el índice no lleva números de página ni el archivo sus propiedades; verificar no se puede ejecutar")
    print("Siguiente: verificar el PDF y mirar todas sus páginas antes de entregarlo")
    return 0


def sin_espacios(valor: str) -> str:
    return re.sub(r"\s+", "", valor).casefold()


def orden_verificar(argumentos: argparse.Namespace) -> int:
    pypdf = con_pypdf()
    if pypdf is None:
        print("SIN VERIFICAR: falta pypdf. Cargar la skill «pdf» y su entorno, o pedir que se instale; no declarar el PDF como verificado")
        return 3
    documento = Documento(argumentos.documento, argumentos.marca)
    documento.revisar()
    documento.html()
    ruta = argumentos.pdf.resolve()
    try:
        lector = pypdf.PdfReader(str(ruta))
        paginas = list(lector.pages)
    except Exception as error:
        print(f"FALLA: no se puede abrir {ruta.name}: {error}")
        return 1
    fallas: list[str] = []
    avisos: list[str] = list(documento.avisos)
    bien: list[str] = []

    def controlar(condicion: bool, correcto: str, falla: str) -> None:
        (bien if condicion else fallas).append(correcto if condicion else falla)

    controlar(not documento.errores, "contenido y datos conformes a la plantilla", "el contenido ya no pasa la revisión: " + "; ".join(documento.errores))
    ancho, alto = TAMANOS[documento.tamano]
    caja = paginas[0].mediabox
    controlar(abs(float(caja.width) - ancho) < 3 and abs(float(caja.height) - alto) < 3,
              f"tamaño de página {documento.tamano}", f"tamaño de página distinto de {documento.tamano}: {float(caja.width):.0f} × {float(caja.height):.0f}")
    textos = [pagina.extract_text() or "" for pagina in paginas]
    letras = sum(len(sin_espacios(pagina)) for pagina in textos)
    palabras = sum(len(pagina.split()) for pagina in textos)
    controlar(letras == 0 or letras / max(palabras, 1) < 12, "el texto conserva los espacios entre palabras",
              "el texto sale con las palabras pegadas: no se puede buscar ni copiar bien; revisar la fuente y regenerar")
    if documento.ficha:
        controlar(len(paginas) <= 2, "la ficha entra en dos páginas o menos", f"la ficha ocupa {len(paginas)} páginas: usar otro tipo de documento")
    if documento.formato == "apaisado":
        esperadas = len(documento.capitulos) + 4
        controlar(len(paginas) == esperadas, "cada lámina entra en su página",
                  f"una lámina no entra en su página ({len(paginas)} páginas, se esperaban {esperadas}): partirla en dos capítulos")
    todo = sin_espacios(" ".join(textos))
    controlar(sin_espacios(texto(documento.dato, "titulo")) in sin_espacios(textos[0]), "el título se puede buscar en la portada", "el título no aparece como texto en la portada")
    perdidos = [capitulo["titulo"] for capitulo in documento.capitulos if sin_espacios(capitulo["titulo"]) not in todo]
    controlar(not perdidos, f"los {len(documento.capitulos)} capítulos se pueden buscar", "capítulos que no aparecen como texto: " + ", ".join(perdidos))
    tipos_fuente = set()
    for pagina in paginas:
        recursos = pagina.get("/Resources")
        fuentes = recursos.get_object().get("/Font") if recursos is not None else None
        if fuentes is not None:
            for fuente in fuentes.get_object().values():
                tipos_fuente.add(str(fuente.get_object().get("/Subtype")))
    controlar("/Type3" not in tipos_fuente, "fuentes incrustadas como texto",
              "hay fuentes incrustadas como dibujo (Type3): el buscador de varios lectores no encuentra el texto; usar archivos de fuente de un solo peso o la fuente del sistema")
    marcadores = len(lector.outline)
    controlar(marcadores >= len(documento.capitulos), f"marcadores de PDF ({marcadores})", "faltan los marcadores de PDF: generar con este script")
    enlaces = sum(1 for pagina in paginas for nota in (pagina.get("/Annots") or []) if nota.get_object().get("/Subtype") == "/Link")
    if documento.con_indice:
        controlar(enlaces >= len(documento.capitulos), f"índice con {enlaces} enlaces", "el índice no tiene enlaces a los capítulos")
    else:
        controlar(len(paginas) < 8, "sin índice por ser corto", f"{len(paginas)} páginas sin índice: desde 8 páginas es obligatorio")
    propiedades = lector.metadata or {}
    controlar(bool(propiedades.get("/Title")) and bool(propiedades.get("/Author")), "título y autor en las propiedades", "faltan título o autor en las propiedades del archivo")
    final = sin_espacios(" ".join(textos[-2:]))
    if documento.dato.get("historial"):
        controlar(sin_espacios("Historial de versiones") in final, "historial de versiones al cierre", "el historial de versiones no está al cierre")
    firma = documento.marca.get("firma") or {}
    if firma:
        controlar(sin_espacios(texto(firma, "nombre")) in final, "firma al cierre", "la firma no está al cierre")
    for numero, pagina in enumerate(paginas[1:-1], start=2):
        recursos = pagina.get("/Resources")
        con_imagen = recursos is not None and recursos.get_object().get("/XObject") is not None
        if documento.formato == "a4" and len(textos[numero - 1].strip()) < 220 and not con_imagen:
            avisos.append(f"página {numero} casi vacía: revisar el corte")
    if ruta.parent.name == "entregables" and not NOMBRE_CANONICO.fullmatch(ruta.name):
        fallas.append("nombre fuera de formato para entregables")
    for linea in bien:
        print(f"OK: {linea}")
    for linea in avisos:
        print(f"AVISO: {linea}")
    for linea in fallas:
        print(f"FALLA: {linea}")
    print(f"{'NO VERIFICADO' if fallas else 'VERIFICADO'}: {ruta.name}, {len(paginas)} páginas. Falta la revisión visual de cada página, que este control no reemplaza")
    return 1 if fallas else 0


def orden_iniciar(argumentos: argparse.Namespace) -> int:
    if argumentos.tipo not in TIPOS:
        raise Problema(f"tipo inválido: usar uno de {', '.join(TIPOS)}")
    destino = argumentos.destino.resolve()
    destino.mkdir(parents=True, exist_ok=True)
    base = SKILL / "assets"
    documento = json.loads((base / "documento.json").read_text(encoding="utf-8"))
    documento["tipo"] = argumentos.tipo
    documento["fecha"] = documento["historial"][0]["fecha"] = date.today().isoformat()
    variante = argumentos.variante or argumentos.tipo
    if argumentos.variante and (argumentos.tipo, argumentos.variante) not in VARIANTES:
        raise Problema("variante inválida: usar " + ", ".join(f"--tipo {tipo} --variante {nombre}" for tipo, nombre in VARIANTES))
    if argumentos.tipo == "pruebas":
        documento["orientacion"] = "horizontal"
    if argumentos.tipo == "ficha":
        del documento["historial"], documento["proposito"], documento["dato"]
    copias = {
        destino / "documento.json": json.dumps(documento, ensure_ascii=False, indent=2) + "\n",
        destino / "contenido.html": (base / f"contenido-{variante}.html").read_text(encoding="utf-8"),
        destino / "piezas.json": (base / f"piezas-{variante}.json").read_text(encoding="utf-8"),
        destino.parent / "marca.json": (base / "marca.json").read_text(encoding="utf-8"),
    }
    for ruta, contenido in copias.items():
        if ruta.exists():
            print(f"Se conserva {ruta}")
        else:
            ruta.write_text(contenido, encoding="utf-8")
            print(f"Creado {ruta}")
    return 0


def main() -> int:
    analizador = argparse.ArgumentParser(description=__doc__)
    ordenes = analizador.add_subparsers(dest="orden", required=True)
    iniciar = ordenes.add_parser("iniciar", help="Crea documento.json, contenido.html y marca.json sin pisar los existentes.")
    iniciar.add_argument("--tipo", required=True)
    iniciar.add_argument("--variante", help="Otro esqueleto del mismo tipo: integracion, para --tipo tecnico.")
    iniciar.add_argument("--destino", required=True, type=Path)
    iniciar.set_defaults(funcion=orden_iniciar)
    for nombre, funcion, ayuda in (
        ("revisar", orden_revisar, "Revisa datos y contenido sin generar."),
        ("generar", orden_generar, "Revisa, arma index.html e imprime el PDF."),
        ("verificar", orden_verificar, "Controla el PDF generado; requiere pypdf."),
    ):
        orden = ordenes.add_parser(nombre, help=ayuda)
        orden.add_argument("--documento", required=True, type=Path)
        orden.add_argument("--marca", type=Path)
        orden.set_defaults(funcion=funcion)
        if nombre == "generar":
            orden.add_argument("--salida", required=True, type=Path)
            orden.add_argument("--reemplazar", action="store_true")
        if nombre == "verificar":
            orden.add_argument("--pdf", required=True, type=Path)
    argumentos = analizador.parse_args()
    try:
        return argumentos.funcion(argumentos)
    except Problema as problema:
        print(f"ERROR: {problema}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
