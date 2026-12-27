"""Piezas declaradas que no son diagramas: controles, pruebas, matrices, avisos salientes, marca y tutorial.

Se registran en `piezas_tecnicas` y se usan igual: datos en `piezas.json`, `<div data-pieza="id"></div>` en el contenido.
Sólo biblioteca estándar.
"""
from __future__ import annotations

from html import escape
from pathlib import Path
import re

import piezas_tecnicas as base
from piezas_tecnicas import _claves, _lista, _texto, rico, tabla

HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")
PILLS = ("ok", "info", "espera", "no", "neutro")
RESULTADOS = {"paso": ("ok", "Pasó"), "fallo": ("no", "Falló"), "bloqueado": ("espera", "Bloqueado"), "no-ejecutado": ("neutro", "No ejecutado")}
ORDEN = {"critica": 0, "alta": 1, "media": 2, "baja": 3}

base.TABLAS.update({
    "preguntas": (("pregunta", "Pregunta", "38%", True), ("respuesta", "Respuesta", "", True)),
    "glosario": (("palabra", "Palabra", "26%", True), ("significado", "Qué quiere decir", "", True)),
    "versiones": (("version", "Versión", "14%", True), ("cambio", "Cambio", "28%", True), ("detalle", "Qué cambió", "", True)),
    "datos": (("elemento", "Elemento", "28%", True), ("detalle", "Detalle", "", True)),
    "valores": (("valor", "Valor", "26%", True), ("significado", "Significado", "", True)),
    "contactos": (("para_que", "Para qué", "34%", True), ("quien", "Quién", "30%", True), ("canal", "Canal", "", True)),
    "tamanos": (("version", "Versión", "30%", True), ("pantalla", "Pantalla", "", True), ("impreso", "Impreso", "", True)),
    "mejoras": (("tema", "Tema", "22%", True), ("suma", "Qué suma", "", True), ("falta", "Qué falta", "30%", True), ("origen", "Origen", "14%", False)),
    "riesgos": (("prioridad", "Prioridad", "13%", True), ("riesgo", "Riesgo", "", True), ("impacto", "Impacto", "26%", True), ("accion", "Qué hacer", "28%", True)),
    "hallazgos": (("gravedad", "Gravedad", "13%", True), ("hallazgo", "Qué pasa", "", True), ("reproduccion", "Cómo se reproduce", "26%", False), ("propuesta", "Qué se propone", "26%", True)),
    "proximos-pasos": (("prioridad", "Prioridad", "13%", True), ("paso", "Paso", "", True), ("por_que", "Por qué", "36%", True)),
})
base.PILLS_DE_COLUMNA.update({
    "prioridad": {"alta": ("no", "Alta"), "media": ("espera", "Media"), "baja": ("neutro", "Baja")},
    "gravedad": {"critica": ("no", "Crítica"), "alta": ("no", "Alta"), "media": ("espera", "Media"), "baja": ("neutro", "Baja")},
})
base.NUMERADAS.update({"hallazgos", "mejoras"})
base.EN_CODIGO.add("valor")


def _titulo(pieza: dict) -> str:
    return f'<h3>{escape(_texto(pieza, "titulo"))}</h3>' if _texto(pieza, "titulo") else ""


def _otras(tipo: str) -> list[tuple[str, dict]]:
    return [(clave, pieza) for clave, pieza in base.CONTEXTO.get("piezas", {}).items() if isinstance(pieza, dict) and pieza.get("tipo") == tipo]


def _pill(clase: str, texto: str) -> str:
    return f'<span class="pill {clase}">{escape(texto)}</span>'


def _puntos(valores: list) -> str:
    return "<ul>" + "".join(f"<li>{rico(valor)}</li>" for valor in valores) + "</ul>"


def _textos(errores: list[str], donde: str, pieza: dict, clave: str, minimo: int = 1) -> None:
    valores = pieza.get(clave)
    if not isinstance(valores, list) or len(valores) < minimo or any(not isinstance(valor, str) or not valor.strip() for valor in valores):
        errores.append(f"{donde}: «{clave}» es una lista de textos" + (f" con al menos {minimo}" if minimo else ""))


# --------------------------------------------------------------------------- controles y pruebas

def _revisar_lista(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "items"), ("titulo", "registro"))
    for item in _lista(pieza, "items"):
        _claves(errores, f"{donde}, ítem", item, ("control",), ("momento", "esperado"))


def _dibujar_lista(identificador, pieza, numero) -> str:
    items = pieza["items"]
    con_momento = any(_texto(item, "momento") for item in items)
    con_esperado = any(_texto(item, "esperado") for item in items)
    encabezados = [("N.º", "8%")] + ([("Momento", "15%")] if con_momento else []) + [("Control", "")]
    encabezados += ([("Resultado esperado", "30%")] if con_esperado else []) + ([("Hecho", "10%")] if pieza.get("registro") else [])
    filas = []
    for orden, item in enumerate(items, start=1):
        fila = [str(orden)] + ([escape(_texto(item, "momento")) or "—"] if con_momento else []) + [rico(_texto(item, "control"))]
        fila += ([rico(_texto(item, "esperado")) or "—"] if con_esperado else []) + (['<span class="casilla"></span>'] if pieza.get("registro") else [])
        filas.append(fila)
    return _titulo(pieza) + tabla(encabezados, filas, "control")


def _revisar_casos(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "casos"), ("titulo", "registro"))
    vistos = [str(caso.get("id")) for _, otra in _otras("casos-de-prueba") for caso in _lista(otra, "casos") if isinstance(caso, dict)]
    for caso in _lista(pieza, "casos"):
        if _claves(errores, f"{donde}, caso", caso, ("id", "accion", "esperado"), ("precondicion", "resultado", "evidencia", "nota")):
            if caso.get("resultado") is not None and caso.get("resultado") not in RESULTADOS:
                errores.append(f"{donde}: resultado inválido en {caso.get('id')}; usar {', '.join(RESULTADOS)}")
            if vistos.count(str(caso.get("id"))) > 1:
                errores.append(f"{donde}: el identificador {caso.get('id')} se repite en el documento")
            if caso.get("resultado") == "fallo" and not _texto(caso, "nota"):
                avisos.append(f"{donde}: {caso.get('id')} falló y no dice qué pasó («nota»)")


def _dibujar_casos(identificador, pieza, numero) -> str:
    casos = pieza["casos"]
    ejecutado = any(caso.get("resultado") for caso in casos)
    registro = bool(pieza.get("registro")) and not ejecutado
    con_evidencia = registro or any(_texto(caso, "evidencia") or _texto(caso, "nota") for caso in casos)
    encabezados = [("ID", "11%"), ("Acción", ""), ("Resultado esperado", "30%")]
    if ejecutado or registro:
        encabezados.append(("Resultado", "17%" if registro else "13%"))
    if con_evidencia:
        encabezados.append(("Evidencia o nota", "17%"))
    filas = []
    for caso in casos:
        accion = rico(_texto(caso, "accion"))
        if _texto(caso, "precondicion"):
            accion = f'<span class="fino">Antes: {rico(_texto(caso, "precondicion"))}</span><br>{accion}'
        fila = [f"<code>{escape(_texto(caso, 'id'))}</code>", accion, rico(_texto(caso, "esperado"))]
        if ejecutado:
            fila.append(_pill(*RESULTADOS[caso.get("resultado") or "no-ejecutado"]))
        elif registro:
            fila.append("".join(f'<span class="opcion"><span class="casilla"></span>{nombre}</span>' for _, nombre in RESULTADOS.values()))
        if con_evidencia:
            fila.append(" ".join(parte for parte in (rico(_texto(caso, "nota")), rico(_texto(caso, "evidencia"))) if parte))
        filas.append(fila)
    return _titulo(pieza) + tabla(encabezados, filas, "control")


def _revisar_resumen(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo",), ())
    if not _otras("casos-de-prueba"):
        errores.append(f"{donde}: el resumen cuenta los casos de prueba y el documento no declara ninguno")


def _dibujar_resumen(identificador, pieza, numero) -> str:
    resultados = [caso.get("resultado") or "no-ejecutado" for _, otra in _otras("casos-de-prueba") for caso in otra["casos"]]
    cifras = [("", len(resultados), "casos"), ("ok", resultados.count("paso"), "pasaron"), ("no", resultados.count("fallo"), "fallaron"),
              ("espera", resultados.count("bloqueado"), "bloqueados"), ("", resultados.count("no-ejecutado"), "sin ejecutar")]
    return '<div class="cifras">' + "".join(f'<div class="cifra {clase}"><b>{valor}</b><span>{nombre}</span></div>' for clase, valor, nombre in cifras) + "</div>"


def _revisar_caso_de_uso(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "id", "titulo", "actor", "precondicion", "flujo", "resultado"), ("alternativas", "pendiente"))
    _textos(errores, donde, pieza, "flujo")
    if "alternativas" in pieza:
        _textos(errores, donde, pieza, "alternativas")


def _dibujar_caso_de_uso(identificador, pieza, numero) -> str:
    filas = [["Quién", rico(_texto(pieza, "actor"))], ["Antes", rico(_texto(pieza, "precondicion"))],
             ["Pasos", "<ol>" + "".join(f"<li>{rico(paso)}</li>" for paso in pieza["flujo"]) + "</ol>"], ["Resultado", rico(_texto(pieza, "resultado"))]]
    if pieza.get("alternativas"):
        filas.append(["Si no", _puntos(pieza["alternativas"])])
    if _texto(pieza, "pendiente"):
        filas.append([_pill("espera", "A definir"), rico(_texto(pieza, "pendiente"))])
    cuerpo = "".join(f"<tr><th>{nombre}</th><td>{valor}</td></tr>" for nombre, valor in filas)
    return (f'<div class="caso"><div class="caso-cab"><code>{escape(_texto(pieza, "id"))}</code><b>{escape(_texto(pieza, "titulo"))}</b></div>'
            f"<table><tbody>{cuerpo}</tbody></table></div>")


def _revisar_aceptacion(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "texto", "firmantes"), ("titulo",))
    if not 1 <= len(_lista(pieza, "firmantes")) <= 4:
        errores.append(f"{donde}: lleva de 1 a 4 firmantes")
    for firmante in _lista(pieza, "firmantes"):
        _claves(errores, f"{donde}, firmante", firmante, ("rol",), ("organizacion",))


def _dibujar_aceptacion(identificador, pieza, numero) -> str:
    cajas = "".join(
        f'<div class="firmante"><b>{escape(_texto(f, "rol"))}</b><span>{escape(_texto(f, "organizacion"))}</span>'
        + "".join(f'<div class="renglon"><span>{campo}</span></div>' for campo in ("Nombre", "Cargo", "Fecha", "Firma")) + "</div>"
        for f in pieza["firmantes"])
    return f'{_titulo(pieza)}<div class="aceptacion"><p>{rico(_texto(pieza, "texto"))}</p><div class="firmantes">{cajas}</div></div>'


# --------------------------------------------------------------------------- funcional

def _revisar_matriz(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "columnas", "niveles", "filas"), ("titulo", "primera"))
    columnas = _lista(pieza, "columnas")
    if not 2 <= len(columnas) <= 8:
        errores.append(f"{donde}: una matriz lleva de 2 a 8 columnas")
    validos = {""}
    for nivel in _lista(pieza, "niveles"):
        if _claves(errores, f"{donde}, nivel", nivel, ("valor", "pill", "significado")):
            validos.add(str(nivel.get("valor")))
            if nivel.get("pill") not in PILLS:
                errores.append(f"{donde}: pill inválida en un nivel; usar {', '.join(PILLS)}")
    for fila in _lista(pieza, "filas"):
        if _claves(errores, f"{donde}, fila", fila, ("nombre", "valores")):
            valores = _lista(fila, "valores")
            if len(valores) != len(columnas):
                errores.append(f"{donde}: «{fila.get('nombre')}» lleva un valor por columna ({len(columnas)})")
            if any(str(valor) not in validos for valor in valores):
                errores.append(f"{donde}: «{fila.get('nombre')}» usa un valor que no está en «niveles»")


def _dibujar_matriz(identificador, pieza, numero) -> str:
    pills = {str(nivel["valor"]): nivel["pill"] for nivel in pieza["niveles"]}
    cabeza = f'<th>{escape(_texto(pieza, "primera") or "Función")}</th>' + "".join(f'<th class="col">{escape(str(c))}</th>' for c in pieza["columnas"])
    cuerpo = "".join(
        f"<tr><td>{rico(_texto(fila, 'nombre'))}</td>" + "".join(f'<td class="col">{_pill(pills[str(v)], str(v)) if str(v) else "—"}</td>' for v in fila["valores"]) + "</tr>"
        for fila in pieza["filas"])
    niveles = tabla([("Nivel", "22%"), ("Qué significa", "")], [[_pill(n["pill"], str(n["valor"])), rico(_texto(n, "significado"))] for n in pieza["niveles"]])
    return f'{_titulo(pieza)}<table class="matriz"><thead><tr>{cabeza}</tr></thead><tbody>{cuerpo}</tbody></table>{niveles}'


def _estados_de_avance() -> dict:
    return {str(estado.get("estado")): estado for _, pieza in _otras("avance") for estado in _lista(pieza, "estados") if isinstance(estado, dict)}


def _revisar_avance(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "estados"), ("titulo", "nota"))
    for estado in _lista(pieza, "estados"):
        if _claves(errores, f"{donde}, estado", estado, ("estado", "pill", "significado")) and estado.get("pill") not in PILLS:
            errores.append(f"{donde}: pill inválida en un estado; usar {', '.join(PILLS)}")
    if len(_otras("avance")) > 1:
        errores.append(f"{donde}: el documento lleva una sola pieza de avance")


def _dibujar_avance(identificador, pieza, numero) -> str:
    usados = [str(fila.get("estado")) for _, otra in _otras("funcionalidades") for fila in otra["filas"]]
    filas = [[_pill(e["pill"], str(e["estado"])), rico(_texto(e, "significado")), str(usados.count(str(e["estado"])))] for e in pieza["estados"]]
    nota = f'<p class="fino">{rico(_texto(pieza, "nota"))}</p>' if _texto(pieza, "nota") else ""
    return _titulo(pieza) + tabla([("Estado", "20%"), ("Qué significa", ""), ("Filas", "10%")], filas) + nota


def _revisar_funcionalidades(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "filas"), ("titulo",))
    estados = _estados_de_avance()
    if not estados:
        errores.append(f"{donde}: falta la pieza «avance» que define los estados")
    for fila in _lista(pieza, "filas"):
        if _claves(errores, f"{donde}, fila", fila, ("funcionalidad", "que_hace", "estado"), ("origen", "tambien")):
            if estados and str(fila.get("estado")) not in estados:
                errores.append(f"{donde}: «{fila.get('funcionalidad')}» usa un estado que no está en la pieza de avance")


def _dibujar_funcionalidades(identificador, pieza, numero) -> str:
    estados = _estados_de_avance()
    filas = pieza["filas"]
    con_origen = any(_texto(fila, "origen") for fila in filas)
    con_tambien = any(_texto(fila, "tambien") for fila in filas)
    encabezados = [("Funcionalidad", "24%"), ("Qué hace", ""), ("Estado", "15%")] + ([("Origen", "13%")] if con_origen else []) + ([("También en", "13%")] if con_tambien else [])
    cuerpo = [[f"<b>{rico(_texto(f, 'funcionalidad'))}</b>", rico(_texto(f, "que_hace")), _pill(estados[str(f["estado"])]["pill"], str(f["estado"]))]
              + ([rico(_texto(f, "origen")) or "—"] if con_origen else []) + ([rico(_texto(f, "tambien")) or "—"] if con_tambien else []) for f in filas]
    return _titulo(pieza) + tabla(encabezados, cuerpo)


# --------------------------------------------------------------------------- técnico

def _revisar_webhook(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "evento", "cuando", "destino", "autenticacion", "respuesta_esperada"),
            ("titulo", "metodo", "campos", "cuerpo", "reintentos", "notas"))
    if "metodo" in pieza and _texto(pieza, "metodo").upper() not in base.METODOS:
        errores.append(f"{donde}: método inválido; usar {', '.join(base.METODOS)}")
    for campo in _lista(pieza, "campos"):
        _claves(errores, f"{donde}, campo", campo, ("campo", "tipo", "regla"))
    if not _texto(pieza, "reintentos"):
        avisos.append(f"{donde}: no dice qué pasa si el destino no responde («reintentos»)")


def _dibujar_webhook(identificador, pieza, numero) -> str:
    datos = [["Destino", rico(_texto(pieza, "destino"))], ["Método", f"<code>{escape(_texto(pieza, 'metodo').upper() or 'POST')}</code>"],
             ["Respuesta esperada", rico(_texto(pieza, "respuesta_esperada"))]]
    if _texto(pieza, "reintentos"):
        datos.append(["Si no responde", rico(_texto(pieza, "reintentos"))])
    partes = [
        _titulo(pieza),
        f'<div class="extremo"><div class="extremo-cab"><span class="pill info metodo">AVISO</span><code>{escape(_texto(pieza, "evento"))}</code>'
        f'<span class="acceso">Acceso: {escape(_texto(pieza, "autenticacion"))}</span></div><p>{rico(_texto(pieza, "cuando"))}</p></div>',
        tabla([("Dato", "26%"), ("Detalle", "")], datos),
    ]
    if pieza.get("campos"):
        partes.append(tabla([("Campo", "28%"), ("Tipo", "16%"), ("Regla", "")],
                            [[f"<code>{escape(_texto(c, 'campo'))}</code>", escape(_texto(c, "tipo")), rico(_texto(c, "regla"))] for c in pieza["campos"]]))
    if pieza.get("cuerpo"):
        partes.append(f'<p class="rotulo">Cuerpo de ejemplo</p><pre>{escape(str(pieza["cuerpo"]))}</pre>')
    if _texto(pieza, "notas"):
        partes.append(f"<p>{rico(_texto(pieza, 'notas'))}</p>")
    return "".join(partes)


def _revisar_interfaces(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo",), ("titulo",))
    if not _otras("endpoint") and not _otras("webhook"):
        errores.append(f"{donde}: el resumen lista operaciones y avisos, y el documento no declara ninguno")


def _dibujar_interfaces(identificador, pieza, numero) -> str:
    filas = []
    for _, otra in base.CONTEXTO.get("piezas", {}).items():
        if otra.get("tipo") == "endpoint":
            filas.append([_pill("ok", "Entra"), f"<code>{escape(_texto(otra, 'metodo').upper())} {escape(_texto(otra, 'ruta'))}</code>",
                          rico(_texto(otra, "titulo") or _texto(otra, "uso")), escape(_texto(otra, "autenticacion"))])
        elif otra.get("tipo") == "webhook":
            filas.append([_pill("info", "Sale"), f"<code>{escape(_texto(otra, 'evento'))}</code>",
                          rico(_texto(otra, "titulo") or _texto(otra, "cuando")), escape(_texto(otra, "autenticacion"))])
    for orden, fila in enumerate(filas, start=1):
        fila.insert(0, str(orden))
    return _titulo(pieza) + tabla([("N.º", "7%"), ("Sentido", "11%"), ("Operación o aviso", "34%"), ("Para qué", ""), ("Acceso", "14%")], filas, "control")


def _revisar_comandos(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "donde", "modo", "comandos"), ("titulo", "nota"))
    if pieza.get("modo") not in ("secuencia", "referencia"):
        errores.append(f"{donde}: «modo» es secuencia o referencia")
    for comando in _lista(pieza, "comandos"):
        obligatorias = ("comando", "para_que") if pieza.get("modo") == "referencia" else ("comando",)
        _claves(errores, f"{donde}, comando", comando, obligatorias, ("para_que",))


def _dibujar_comandos(identificador, pieza, numero) -> str:
    nota = f"<p>{rico(_texto(pieza, 'nota'))}</p>" if _texto(pieza, "nota") else ""
    donde = f'<p class="fino">Dónde se ejecuta: {rico(_texto(pieza, "donde"))}</p>'
    if pieza["modo"] == "referencia":
        filas = [[f"<code>{escape(_texto(c, 'comando'))}</code>", rico(_texto(c, "para_que"))] for c in pieza["comandos"]]
        return _titulo(pieza) + donde + tabla([("Comando", "46%"), ("Para qué", "")], filas, "") + nota
    largo = max(len(_texto(c, "comando")) for c in pieza["comandos"])
    lineas = [_texto(c, "comando").ljust(largo) + (f"   # {_texto(c, 'para_que')}" if _texto(c, "para_que") else "") for c in pieza["comandos"]]
    return f'<div class="comandos">{_titulo(pieza)}{donde}<pre>{escape(chr(10).join(linea.rstrip() for linea in lineas))}</pre></div>' + nota


# --------------------------------------------------------------------------- comparación y marca

def _imagen(errores: list[str], donde: str, dato: dict) -> None:
    carpeta = base.CONTEXTO.get("carpeta")
    origen = _texto(dato, "imagen")
    if origen:
        if re.match(r"(?:https?:)?//", origen):
            errores.append(f"{donde}: imagen remota; guardarla junto al documento")
        elif carpeta is not None and not (Path(carpeta) / origen).is_file():
            errores.append(f"{donde}: no existe la imagen {origen}")
        if not _texto(dato, "alt"):
            errores.append(f"{donde}: la imagen necesita texto alternativo («alt»)")


def _origen(relativa: str) -> str:
    carpeta = base.CONTEXTO.get("carpeta")
    return (Path(carpeta) / relativa).resolve().as_uri() if carpeta is not None else relativa


def _revisar_opciones(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "opciones"), ("titulo",))
    opciones = _lista(pieza, "opciones")
    if not 2 <= len(opciones) <= 4:
        errores.append(f"{donde}: se comparan de 2 a 4 opciones")
    for opcion in opciones:
        if _claves(errores, f"{donde}, opción", opcion, ("nombre", "a_favor", "en_contra"), ("resumen", "imagen", "alt", "recomendada")):
            _textos(errores, f"{donde}, opción", opcion, "a_favor")
            _textos(errores, f"{donde}, opción", opcion, "en_contra")
            _imagen(errores, f"{donde}, opción", opcion)
    recomendadas = sum(1 for opcion in opciones if isinstance(opcion, dict) and opcion.get("recomendada") is True)
    if recomendadas > 1:
        errores.append(f"{donde}: se recomienda una sola opción")
    if recomendadas == 0:
        avisos.append(f"{donde}: ninguna opción está recomendada")


def _dibujar_opciones(identificador, pieza, numero) -> str:
    tarjetas = []
    for opcion in pieza["opciones"]:
        elegida = opcion.get("recomendada") is True
        imagen = f'<div class="caja"><img src="{_origen(_texto(opcion, "imagen"))}" alt="{escape(_texto(opcion, "alt"))}"></div>' if _texto(opcion, "imagen") else ""
        resumen = f"<p>{rico(_texto(opcion, 'resumen'))}</p>" if _texto(opcion, "resumen") else ""
        tarjetas.append(
            f'<div class="opcion-tarjeta{" elegida" if elegida else ""}">{imagen}<h3>{escape(_texto(opcion, "nombre"))}'
            f'{" " + _pill("ok", "Recomendada") if elegida else ""}</h3>{resumen}'
            f'<p class="rotulo">A favor</p>{_puntos(opcion["a_favor"])}<p class="rotulo">En contra</p>{_puntos(opcion["en_contra"])}</div>')
    return f'{_titulo(pieza)}<div class="opciones n{len(tarjetas)}">{"".join(tarjetas)}</div>'


def _canales(color: str) -> list[int]:
    return [int(color[indice:indice + 2], 16) for indice in (1, 3, 5)]


def contraste(primero: str, segundo: str) -> float:
    def luminancia(color: str) -> float:
        lineal = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (canal / 255 for canal in _canales(color))]
        return 0.2126 * lineal[0] + 0.7152 * lineal[1] + 0.0722 * lineal[2]
    claro, oscuro = sorted((luminancia(primero), luminancia(segundo)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


def _revisar_colores(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "colores"), ("titulo", "nota"))
    colores = _lista(pieza, "colores")
    if not 1 <= len(colores) <= 6:
        errores.append(f"{donde}: lleva de 1 a 6 colores; si hay más, usar otra pieza")
    for color in colores:
        if _claves(errores, f"{donde}, color", color, ("nombre", "hex", "uso"), ("cmyk", "pantone", "proporcion")):
            if not HEX.match(str(color.get("hex"))):
                errores.append(f"{donde}: «hex» de {color.get('nombre')} debe ser #RRGGBB")
    partes = [color.get("proporcion") for color in colores if isinstance(color, dict) and "proporcion" in color]
    if partes and (len(partes) != len(colores) or any(not isinstance(p, (int, float)) or isinstance(p, bool) for p in partes) or sum(partes) != 100):
        errores.append(f"{donde}: «proporcion» va en todos los colores y suma 100")
    if any(isinstance(color, dict) and not color.get("cmyk") for color in colores):
        avisos.append(f"{donde}: hay colores sin valor de imprenta («cmyk»); cargarlo si la marca se imprime")


def _dibujar_colores(identificador, pieza, numero) -> str:
    muestras = []
    for color in pieza["colores"]:
        valores = [f"<span>{escape(color['hex'].upper())}</span>", f"<span>RGB {' '.join(str(canal) for canal in _canales(color['hex']))}</span>"]
        valores += [f"<span>CMYK {escape(_texto(color, 'cmyk'))}</span>"] if _texto(color, "cmyk") else []
        valores += [f"<span>Pantone {escape(_texto(color, 'pantone'))}</span>"] if _texto(color, "pantone") else []
        muestras.append(f'<div class="muestra" style="--c:{color["hex"]}"><b>{escape(_texto(color, "nombre"))}</b>'
                        f'<span class="uso">{rico(_texto(color, "uso"))}</span>{"".join(valores)}</div>')
    barra = ""
    if all("proporcion" in color for color in pieza["colores"]):
        barra = '<div class="proporcion">' + "".join(
            f'<span style="flex:{color["proporcion"]}; background:{color["hex"]}; color:{"#111111" if contraste(color["hex"], "#111111") > contraste(color["hex"], "#FFFFFF") else "#FFFFFF"}">'
            f'{escape(_texto(color, "nombre"))} {color["proporcion"]:g} %</span>' for color in pieza["colores"]) + "</div>"
    nota = f'<p class="fino">{rico(_texto(pieza, "nota"))}</p>' if _texto(pieza, "nota") else ""
    return f'{_titulo(pieza)}<div class="muestras">{"".join(muestras)}</div>{barra}{nota}'


def _nivel(valor: float) -> tuple[str, str]:
    if valor >= 7:
        return "ok", "Todo texto"
    if valor >= 4.5:
        return "ok", "Texto normal"
    if valor >= 3:
        return "espera", "Sólo títulos grandes"
    return "no", "No usar para texto"


def _revisar_combinaciones(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "combinaciones"), ("titulo",))
    if not 1 <= len(_lista(pieza, "combinaciones")) <= 6:
        errores.append(f"{donde}: lleva de 1 a 6 combinaciones")
    for combinacion in _lista(pieza, "combinaciones"):
        if _claves(errores, f"{donde}, combinación", combinacion, ("nombre", "texto", "fondo", "uso")):
            if not HEX.match(str(combinacion.get("texto"))) or not HEX.match(str(combinacion.get("fondo"))):
                errores.append(f"{donde}: «texto» y «fondo» son colores #RRGGBB")
            elif contraste(combinacion["texto"], combinacion["fondo"]) < 3:
                avisos.append(f"{donde}: «{combinacion.get('nombre')}» tiene contraste menor que 3 a 1; no sirve para texto")


def _dibujar_combinaciones(identificador, pieza, numero) -> str:
    tarjetas = []
    for combinacion in pieza["combinaciones"]:
        valor = contraste(combinacion["texto"], combinacion["fondo"])
        tarjetas.append(
            f'<div class="combinacion"><div class="aa" style="background:{combinacion["fondo"]}; color:{combinacion["texto"]}">Aa</div>'
            f'<b>{escape(_texto(combinacion, "nombre"))}</b><span>Contraste {f"{valor:.1f}".replace(".", ",")} a 1 {_pill(*_nivel(valor))}</span>'
            f'<span>{rico(_texto(combinacion, "uso"))}</span></div>')
    return f'{_titulo(pieza)}<div class="combinaciones">{"".join(tarjetas)}</div>'


def _revisar_voz(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "pares"), ("titulo",))
    for par in _lista(pieza, "pares"):
        _claves(errores, f"{donde}, par", par, ("decimos", "no_decimos"), ("porque",))


def _dibujar_voz(identificador, pieza, numero) -> str:
    con_motivo = any(_texto(par, "porque") for par in pieza["pares"])
    filas = [[f'{_pill("ok", "Sí")} {rico(_texto(par, "decimos"))}', f'{_pill("no", "No")} {rico(_texto(par, "no_decimos"))}']
             + ([rico(_texto(par, "porque")) or "—"] if con_motivo else []) for par in pieza["pares"]]
    return _titulo(pieza) + tabla([("Decimos", ""), ("No decimos", "")] + ([("Por qué", "30%")] if con_motivo else []), filas)


# --------------------------------------------------------------------------- tutorial

def _revisar_antes(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "logras", "necesitas"), ("tiempo",))
    _textos(errores, donde, pieza, "necesitas")


def _dibujar_antes(identificador, pieza, numero) -> str:
    tiempo = f'<p class="fino">Tiempo estimado: {rico(_texto(pieza, "tiempo"))}</p>' if _texto(pieza, "tiempo") else ""
    return (f'<div class="antes"><div><p class="rotulo">Qué vas a lograr</p><p>{rico(_texto(pieza, "logras"))}</p>{tiempo}</div>'
            f'<div><p class="rotulo">Antes de empezar</p>{_puntos(pieza["necesitas"])}</div></div>')


def _revisar_captura(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "imagen", "alt", "epigrafe"), ("movil", "marcas"))
    _imagen(errores, donde, pieza)
    for marca in _lista(pieza, "marcas"):
        if _claves(errores, f"{donde}, marca", marca, ("x", "y", "texto")):
            if any(not isinstance(marca.get(eje), (int, float)) or isinstance(marca.get(eje), bool) or not 0 <= marca.get(eje) <= 100 for eje in ("x", "y")):
                errores.append(f"{donde}: «x» e «y» de una marca van de 0 a 100, como porcentaje de la imagen")
    if len(_lista(pieza, "marcas")) > 9:
        errores.append(f"{donde}: una captura lleva hasta 9 marcas")


def _dibujar_captura(identificador, pieza, numero) -> str:
    marcas = pieza.get("marcas") or []
    puntos = "".join(f'<span class="marca-n" style="left:{m["x"]:g}%; top:{m["y"]:g}%">{orden}</span>' for orden, m in enumerate(marcas, start=1))
    lista = '<ol class="marcas">' + "".join(f"<li>{rico(_texto(m, 'texto'))}</li>" for m in marcas) + "</ol>" if marcas else ""
    return (f'<figure class="captura anotada{" movil" if pieza.get("movil") else ""}"><div class="lienzo"><img src="{_origen(_texto(pieza, "imagen"))}" '
            f'alt="{escape(_texto(pieza, "alt"))}">{puntos}</div><figcaption>{rico(_texto(pieza, "epigrafe"))}</figcaption>{lista}</figure>')


PIEZAS = {
    "lista-control": (_revisar_lista, _dibujar_lista), "casos-de-prueba": (_revisar_casos, _dibujar_casos),
    "resumen-pruebas": (_revisar_resumen, _dibujar_resumen), "caso-de-uso": (_revisar_caso_de_uso, _dibujar_caso_de_uso),
    "aceptacion": (_revisar_aceptacion, _dibujar_aceptacion), "matriz": (_revisar_matriz, _dibujar_matriz),
    "avance": (_revisar_avance, _dibujar_avance), "funcionalidades": (_revisar_funcionalidades, _dibujar_funcionalidades),
    "webhook": (_revisar_webhook, _dibujar_webhook), "interfaces": (_revisar_interfaces, _dibujar_interfaces),
    "comandos": (_revisar_comandos, _dibujar_comandos), "opciones": (_revisar_opciones, _dibujar_opciones),
    "colores": (_revisar_colores, _dibujar_colores), "combinaciones": (_revisar_combinaciones, _dibujar_combinaciones),
    "voz": (_revisar_voz, _dibujar_voz), "antes-de-empezar": (_revisar_antes, _dibujar_antes), "captura": (_revisar_captura, _dibujar_captura),
}
for _tipo, (_revisor, _dibujante) in PIEZAS.items():
    base.REVISORES[_tipo] = _revisor
    base.DIBUJANTES[_tipo] = _dibujante
