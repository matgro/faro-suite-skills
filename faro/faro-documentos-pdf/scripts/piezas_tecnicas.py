"""Piezas técnicas declaradas: se describen con datos en `piezas.json` y el generador las dibuja.

Cada pieza tiene un `tipo`. El contenido la ubica con `<div data-pieza="id"></div>`.
Sólo biblioteca estándar. Los diagramas usan 1 unidad = 1 pt al ancho útil de A4.
"""
from __future__ import annotations

from html import escape
import re

ANCHO = 493.0
LETRA = 9.0
CHICA = 8.0
ALTO_MAXIMO = 530.0
METODOS = {"GET": "info", "POST": "ok", "PUT": "espera", "PATCH": "espera", "DELETE": "no"}
UBICACIONES = ("ruta", "consulta", "encabezado", "cuerpo")
CLASES_DATO = {
    "publico": ("neutro", "Público"), "interno": ("info", "Interno"), "personal": ("espera", "Personal"),
    "confidencial": ("no", "Confidencial"), "secreto": ("no", "Secreto"),
}
PASOS = ("llamada", "respuesta", "destacado")
NODOS = ("inicio", "normal", "foco", "final", "decision", "externo", "datos")
ETIQUETA_CORTA = 14
# clase de tabla -> (clave, encabezado, ancho, obligatoria)
TABLAS = {
    "catalogo": (("pieza", "Pieza", "24%", True), ("ubicacion", "Ubicación", "34%", True), ("responsabilidad", "Responsabilidad", "", True)),
    "ambientes": (("ambiente", "Ambiente", "22%", True), ("url", "Dirección", "40%", True), ("uso", "Uso", "", True)),
    "modelo-datos": (("tabla", "Tabla", "26%", True), ("guarda", "Guarda", "", True), ("clave", "Clave única", "28%", False)),
    "configuracion": (("variable", "Variable", "28%", True), ("para_que", "Para qué", "", True), ("ejemplo", "Valor de ejemplo", "28%", False)),
    "errores": (("http", "HTTP", "9%", True), ("codigo", "Código", "22%", False), ("motivo", "Motivo", "", True), ("accion", "Qué hacer", "30%", True)),
    "permisos": (("accion", "Acción", "30%", True), ("quien", "Quién puede", "26%", True), ("control", "Control", "", True)),
    "diagnostico": (("sintoma", "Síntoma", "30%", True), ("revisar", "Revisar", "34%", True), ("causa", "Causa probable", "", True)),
    "pendientes": (("tema", "Tema", "24%", True), ("falta", "Qué falta", "", True), ("origen", "Origen", "20%", True)),
}
# columna -> valor -> (pill, texto); clases de tabla que se numeran; columnas que van como código
PILLS_DE_COLUMNA: dict = {}
NUMERADAS = {"pendientes"}
EN_CODIGO = {"variable", "codigo", "tabla"}
# Lo que una pieza necesita saber del documento: las demás piezas y la carpeta de las imágenes.
CONTEXTO: dict = {}
SECRETOS = (
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY"), "una clave privada"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}"), "un token firmado"),
    (re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{8,}"), "una clave de pago en producción"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "una clave de nube"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"), "un token de repositorio"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), "un token de mensajería"),
)


def posibles_secretos(texto: str) -> list[str]:
    return [nombre for patron, nombre in SECRETOS if patron.search(texto)]


def rico(valor) -> str:
    """Texto de una celda: escapa y convierte `así` en código."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(str(valor)))


def partir(valor: str, maximo: int) -> list[str]:
    lineas, actual = [], ""
    for palabra in str(valor).split():
        if actual and len(actual) + 1 + len(palabra) > maximo:
            lineas.append(actual)
            actual = palabra
        else:
            actual = f"{actual} {palabra}".strip()
    return lineas + [actual] if actual else lineas or [""]


def partir_codigo(valor: str, maximo: int) -> list[str]:
    """Un nombre técnico se corta en un separador, en dos renglones como mucho."""
    if len(valor) <= maximo:
        return [valor] if valor else []
    cortes = [posicion + 1 for posicion, letra in enumerate(valor[:maximo]) if letra in "_/.-\\:"]
    corte = cortes[-1] if cortes else maximo
    resto = valor[corte:]
    return [valor[:corte], resto if len(resto) <= maximo else resto[: maximo - 1] + "…"]


def ancho(valor: str, tamano: float = LETRA, negrita: bool = False) -> float:
    return len(valor) * tamano * (0.57 if negrita else 0.51)


def letras(x: float, y: float, valor: str, tamano: float = LETRA, peso: int = 400, color: str = "var(--tinta)", ancla: str = "middle", mono: bool = False) -> str:
    familia = ' font-family="Menlo, Consolas, monospace"' if mono else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tamano:g}" font-weight="{peso}" fill="{color}" text-anchor="{ancla}"{familia}>{escape(valor)}</text>'


def acotar(valor: float, minimo: float, maximo: float) -> float:
    return max(minimo, min(valor, maximo))


def lienzo(identificador: str, alto: float, cuerpo: str, descripcion: str) -> str:
    puntas = "".join(
        f'<marker id="{identificador}-{clave}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
        f'<path d="M0 0L10 5L0 10z" fill="{color}"/></marker>'
        for clave, color in (("n", "var(--tinta)"), ("m", "var(--marca)"))
    )
    return (
        f'<svg viewBox="0 0 {ANCHO:g} {alto:.0f}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(descripcion)}" '
        f'font-family="Helvetica, Arial, sans-serif"><defs>{puntas}</defs>{cuerpo}</svg>'
    )


def leyenda(*claves: str) -> str:
    dibujos = {
        "llamada": ('<line x1="0" y1="5" x2="30" y2="5" stroke="var(--tinta)" stroke-width="1.4"/>', "Llamada"),
        "respuesta": ('<line x1="0" y1="5" x2="30" y2="5" stroke="var(--tinta)" stroke-width="1.4" stroke-dasharray="4 3"/>', "Respuesta o asíncrono"),
        "destacado": ('<line x1="0" y1="5" x2="30" y2="5" stroke="var(--marca)" stroke-width="1.8"/>', "Resultado que importa"),
        "interno": ('<rect x=".5" y=".5" width="29" height="9" rx="2" fill="var(--suave)" stroke="var(--gris)" stroke-width=".9"/>', "Paso interno"),
        "inicio": ('<rect x=".6" y=".6" width="28.8" height="8.8" rx="4.4" fill="#fff" stroke="var(--tinta)" stroke-width="1.2"/>', "Inicio"),
        "normal": ('<rect x=".5" y=".5" width="29" height="9" rx="2" fill="#fff" stroke="var(--tinta)" stroke-width=".9"/>', "Paso o estado"),
        "foco": ('<rect x="0" y="0" width="30" height="10" rx="2" fill="var(--marca)"/>', "Resultado buscado"),
        "final": ('<rect x="0" y="0" width="30" height="10" rx="2" fill="var(--oscuro)"/>', "Final"),
        "decision": ('<path d="M5 .6L25 .6L29.4 5L25 9.4L5 9.4L.6 5z" fill="var(--marca-suave)" stroke="var(--marca)"/>', "Decisión"),
        "externo": ('<rect x=".5" y=".5" width="29" height="9" rx="2" fill="#fff" stroke="var(--gris)" stroke-width=".9" stroke-dasharray="3 2"/>', "Sistema externo"),
        "datos": ('<rect x=".5" y=".5" width="29" height="9" rx="2" fill="var(--suave)" stroke="var(--gris)" stroke-width=".9"/>', "Datos"),
        "vuelta": ('<line x1="0" y1="5" x2="30" y2="5" stroke="var(--tinta)" stroke-width="1.3" stroke-dasharray="4 3"/>', "Vuelve atrás"),
    }
    partes = "".join(f'<span><svg width="30" height="10" aria-hidden="true">{dibujos[clave][0]}</svg>{dibujos[clave][1]}</span>' for clave in claves)
    return f'<div class="leyenda">{partes}</div>'


def tabla(encabezados: list[tuple[str, str]], filas: list[list[str]], clase: str = "plana") -> str:
    cabeza = "".join(f'<th style="width:{medida}">{escape(titulo)}</th>' if medida else f"<th>{escape(titulo)}</th>" for titulo, medida in encabezados)
    cuerpo = "".join("<tr>" + "".join(f"<td>{celda}</td>" for celda in fila) + "</tr>" for fila in filas)
    return f'<table class="{clase}"><thead><tr>{cabeza}</tr></thead><tbody>{cuerpo}</tbody></table>'


# --------------------------------------------------------------------------- revisión

def _lista(pieza: dict, clave: str) -> list:
    valor = pieza.get(clave)
    return valor if isinstance(valor, list) else []


def _texto(dato, clave: str) -> str:
    valor = dato.get(clave) if isinstance(dato, dict) else None
    return str(valor).strip() if isinstance(valor, (str, int, float)) and not isinstance(valor, bool) else ""


def _claves(errores: list[str], donde: str, dato, obligatorias: tuple, opcionales: tuple = ()) -> bool:
    if not isinstance(dato, dict):
        errores.append(f"{donde}: debe ser un objeto")
        return False
    for clave in obligatorias:
        if dato.get(clave) in (None, "", []):
            errores.append(f"{donde}: falta «{clave}»")
    sobran = sorted(set(dato) - set(obligatorias) - set(opcionales))
    if sobran:
        errores.append(f"{donde}: claves que la pieza no admite: {', '.join(sobran)}")
    return True


def revisar(piezas: dict, confidencial: bool, carpeta=None) -> tuple[list[str], list[str]]:
    CONTEXTO.clear()
    CONTEXTO.update({"piezas": piezas, "carpeta": carpeta})
    errores: list[str] = []
    avisos: list[str] = []
    for identificador, pieza in piezas.items():
        donde = f"pieza «{identificador}»"
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identificador):
            errores.append(f"{donde}: el identificador va en minúsculas, números y guiones")
        tipo = pieza.get("tipo") if isinstance(pieza, dict) else None
        if tipo not in REVISORES:
            errores.append(f"{donde}: tipo inválido; usar uno de {', '.join(REVISORES)}")
            continue
        antes = len(errores)
        REVISORES[tipo](donde, pieza, errores, avisos, confidencial)
        if tipo != "credenciales":
            for hallazgo in posibles_secretos(repr(pieza)):
                errores.append(f"{donde}: parece contener {hallazgo} real; usar un valor de ejemplo")
        if len(errores) == antes and tipo in ("secuencia", "estados", "flujo"):
            try:
                DIBUJANTES[tipo](identificador, pieza, 0)
            except ValueError as error:
                errores.append(f"{donde}: {error}")
    return errores, avisos


def _revisar_endpoint(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "metodo", "ruta", "uso", "autenticacion", "respuestas"),
            ("titulo", "campos", "solicitud", "respuesta", "notas"))
    if _texto(pieza, "metodo").upper() not in METODOS:
        errores.append(f"{donde}: método inválido; usar {', '.join(METODOS)}")
    if not _texto(pieza, "ruta").startswith("/"):
        errores.append(f"{donde}: la ruta empieza con / y no lleva el dominio; el dominio va en la tabla de ambientes")
    for campo in _lista(pieza, "campos"):
        if _claves(errores, f"{donde}, campo", campo, ("campo", "en", "tipo", "requerido", "regla")):
            if campo.get("en") not in UBICACIONES:
                errores.append(f"{donde}: «en» de un campo es {', '.join(UBICACIONES)}")
            if not isinstance(campo.get("requerido"), bool):
                errores.append(f"{donde}: «requerido» de un campo es true o false")
    codigos = []
    for respuesta in _lista(pieza, "respuestas"):
        if _claves(errores, f"{donde}, respuesta", respuesta, ("http", "significado"), ("codigo", "accion")):
            codigos.append(_texto(respuesta, "http"))
    if codigos and not any(codigo.startswith("2") for codigo in codigos):
        errores.append(f"{donde}: falta la respuesta correcta (2xx)")
    if codigos and not any(codigo[:1] in "45" for codigo in codigos):
        avisos.append(f"{donde}: no declara ninguna respuesta de error")
    if isinstance(pieza.get("respuesta"), dict):
        _claves(errores, f"{donde}, respuesta de ejemplo", pieza["respuesta"], ("http", "cuerpo"))
    elif "respuesta" in pieza:
        errores.append(f"{donde}: «respuesta» lleva http y cuerpo")
    if _texto(pieza, "autenticacion").lower() != "ninguna" and "solicitud" in pieza and "<" not in str(pieza["solicitud"]):
        avisos.append(f"{donde}: la solicitud de ejemplo no muestra la credencial como <marcador>")


def _revisar_secuencia(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "titulo", "descripcion", "participantes", "pasos"))
    participantes = _lista(pieza, "participantes")
    conocidos = set()
    for participante in participantes:
        if _claves(errores, f"{donde}, participante", participante, ("id", "nombre")):
            conocidos.add(participante.get("id"))
    if not 2 <= len(participantes) <= 6:
        errores.append(f"{donde}: una secuencia lleva de 2 a 6 participantes")
    abierto = False
    for paso in _lista(pieza, "pasos"):
        if not isinstance(paso, dict):
            errores.append(f"{donde}: cada paso es un objeto")
        elif "condicion" in paso or "sino" in paso or "fin" in paso:
            if "condicion" in paso and abierto or "condicion" not in paso and not abierto:
                errores.append(f"{donde}: los bloques «condicion» … «sino» … «fin» no se anidan y se cierran")
            abierto = "fin" not in paso
        elif _claves(errores, f"{donde}, paso", paso, ("de", "a", "texto"), ("tipo",)):
            if paso.get("de") not in conocidos or paso.get("a") not in conocidos:
                errores.append(f"{donde}: un paso nombra un participante que no existe")
            if paso.get("tipo", "llamada") not in PASOS:
                errores.append(f"{donde}: tipo de paso inválido; usar {', '.join(PASOS)}")
    if abierto:
        errores.append(f"{donde}: falta «fin» para cerrar un bloque")


def _revisar_grafo(donde, pieza, errores, avisos, nodos, aristas, clave_texto) -> None:
    conocidos, tipos = set(), {}
    for nodo in nodos:
        identificador = nodo.get("id") if isinstance(nodo, dict) else None
        if identificador in conocidos:
            errores.append(f"{donde}: identificador repetido ({identificador})")
        conocidos.add(identificador)
        tipos[identificador] = nodo.get("tipo", "normal") if isinstance(nodo, dict) else "normal"
        if tipos[identificador] not in NODOS:
            errores.append(f"{donde}: tipo inválido en «{identificador}»; usar {', '.join(NODOS)}")
    if not 2 <= len(nodos) <= 14:
        errores.append(f"{donde}: un diagrama lleva de 2 a 14 elementos; si hay más, partirlo")
    entran, salen = set(), set()
    for arista in aristas:
        if not isinstance(arista, dict):
            continue
        if arista.get("de") not in conocidos or arista.get("a") not in conocidos:
            errores.append(f"{donde}: una conexión nombra un elemento que no existe")
        salen.add(arista.get("de"))
        entran.add(arista.get("a"))
    if "inicio" not in tipos.values():
        errores.append(f"{donde}: falta un elemento de tipo inicio")
    for identificador, tipo in tipos.items():
        if tipo != "inicio" and identificador not in entran:
            avisos.append(f"{donde}: nada llega a «{identificador}»")
        if tipo == "final" and identificador in salen:
            avisos.append(f"{donde}: «{identificador}» es final y tiene una salida")


def _revisar_estados(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "titulo", "descripcion", "estados", "transiciones"))
    for estado in _lista(pieza, "estados"):
        _claves(errores, f"{donde}, estado", estado, ("id", "nombre", "significado"), ("codigo", "tipo"))
    for transicion in _lista(pieza, "transiciones"):
        _claves(errores, f"{donde}, transición", transicion, ("de", "a", "cuando"))
    _revisar_grafo(donde, pieza, errores, avisos, _lista(pieza, "estados"), _lista(pieza, "transiciones"), "cuando")


def _revisar_flujo(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "titulo", "descripcion", "nodos", "conexiones"))
    for nodo in _lista(pieza, "nodos"):
        _claves(errores, f"{donde}, nodo", nodo, ("id", "texto"), ("detalle", "tipo"))
    for conexion in _lista(pieza, "conexiones"):
        _claves(errores, f"{donde}, conexión", conexion, ("de", "a"), ("texto",))
    _revisar_grafo(donde, pieza, errores, avisos, _lista(pieza, "nodos"), _lista(pieza, "conexiones"), "texto")


def _revisar_capas(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "titulo", "descripcion", "capas"))
    for capa in _lista(pieza, "capas"):
        if _claves(errores, f"{donde}, capa", capa, ("nombre", "piezas"), ("detalle",)):
            if not 1 <= len(_lista(capa, "piezas")) <= 5:
                errores.append(f"{donde}: una capa lleva de 1 a 5 piezas")
            for parte in _lista(capa, "piezas"):
                _claves(errores, f"{donde}, pieza de capa", parte, ("nombre",), ("detalle",))


def _revisar_datos(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "datos"), ("titulo",))
    for dato in _lista(pieza, "datos"):
        if _claves(errores, f"{donde}, dato", dato, ("dato", "clase", "donde", "tratamiento"), ("ejemplo",)):
            if dato.get("clase") not in CLASES_DATO:
                errores.append(f"{donde}: clase inválida; usar {', '.join(CLASES_DATO)}")
            if dato.get("clase") in ("secreto", "personal", "confidencial") and dato.get("ejemplo"):
                errores.append(f"{donde}: un dato {dato.get('clase')} no lleva ejemplo")


def _revisar_credenciales(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "ambiente", "autorizado_por", "accesos"), ("titulo", "vigencia"))
    con_valor = False
    for acceso in _lista(pieza, "accesos"):
        if _claves(errores, f"{donde}, acceso", acceso, ("nombre",), ("valor", "nota")):
            con_valor = con_valor or bool(acceso.get("valor"))
    if re.search(r"producci[oó]n", _texto(pieza, "ambiente"), re.IGNORECASE) and con_valor:
        errores.append(f"{donde}: una credencial de producción no se imprime; dejar el acceso sin «valor»")
    if con_valor and not confidencial:
        errores.append(f"{donde}: imprime valores; «confidencialidad» de documento.json debe decir Confidencial")


def _revisar_tabla(donde, pieza, errores, avisos, confidencial) -> None:
    _claves(errores, donde, pieza, ("tipo", "clase", "filas"), ("titulo",))
    columnas = TABLAS.get(pieza.get("clase"))
    if columnas is None:
        errores.append(f"{donde}: clase de tabla inválida; usar {', '.join(TABLAS)}")
        return
    obligatorias = tuple(clave for clave, _, _, obligatoria in columnas if obligatoria)
    opcionales = tuple(clave for clave, _, _, obligatoria in columnas if not obligatoria)
    for fila in _lista(pieza, "filas"):
        extra = ("sensible",) if pieza["clase"] == "configuracion" else ()
        if _claves(errores, f"{donde}, fila", fila, obligatorias, opcionales + extra):
            if fila.get("sensible") and fila.get("ejemplo"):
                errores.append(f"{donde}: una variable sensible no lleva valor de ejemplo")
            for clave, valores in PILLS_DE_COLUMNA.items():
                if clave in obligatorias + opcionales and clave in fila and fila.get(clave) not in valores:
                    errores.append(f"{donde}: «{clave}» es {', '.join(valores)}")
    for clave, valores in PILLS_DE_COLUMNA.items():
        if clave in obligatorias:
            orden = [list(valores).index(fila.get(clave)) for fila in _lista(pieza, "filas") if isinstance(fila, dict) and fila.get(clave) in valores]
            if orden != sorted(orden):
                avisos.append(f"{donde}: ordenar las filas por {clave}, de mayor a menor")


# --------------------------------------------------------------------------- dibujo

def figura(numero: int, pieza: dict, cuerpo: str, despues: str = "") -> str:
    return (
        f'<figure class="diagrama ancha">{cuerpo}'
        f'<figcaption><b>Figura {numero}.</b> {escape(_texto(pieza, "titulo"))}. {escape(_texto(pieza, "descripcion"))}</figcaption></figure>{despues}'
    )


def _dibujar_endpoint(identificador, pieza, numero) -> str:
    metodo = _texto(pieza, "metodo").upper()
    titulo = f'<h3>{escape(_texto(pieza, "titulo"))}</h3>' if _texto(pieza, "titulo") else ""
    partes = [
        f'{titulo}<div class="extremo"><div class="extremo-cab"><span class="metodo pill {METODOS[metodo]}">{metodo}</span>'
        f'<code>{escape(_texto(pieza, "ruta"))}</code><span class="acceso">Acceso: {rico(_texto(pieza, "autenticacion"))}</span></div>'
        f'<p>{rico(_texto(pieza, "uso"))}</p></div>'
    ]
    if _lista(pieza, "campos"):
        filas = [[f'<code>{escape(_texto(c, "campo"))}</code>', escape(c["en"].capitalize()), rico(_texto(c, "tipo")),
                  '<span class="pill no">Sí</span>' if c["requerido"] else '<span class="pill neutro">No</span>', rico(_texto(c, "regla"))]
                 for c in pieza["campos"]]
        partes.append(tabla([("Campo", "24%"), ("Va en", "13%"), ("Tipo", "14%"), ("Requerido", "12%"), ("Regla", "")], filas))
    if pieza.get("solicitud"):
        partes.append(f'<p class="rotulo">Solicitud de ejemplo</p><pre>{escape(str(pieza["solicitud"]))}</pre>')
    if isinstance(pieza.get("respuesta"), dict):
        partes.append(f'<p class="rotulo">Respuesta de ejemplo · {escape(_texto(pieza["respuesta"], "http"))}</p><pre>{escape(str(pieza["respuesta"]["cuerpo"]))}</pre>')
    filas = [[f'<b>{escape(_texto(r, "http"))}</b>', f'<code>{escape(_texto(r, "codigo"))}</code>' if _texto(r, "codigo") else "—",
              rico(_texto(r, "significado")), rico(_texto(r, "accion")) or "—"] for r in pieza["respuestas"]]
    partes.append(tabla([("HTTP", "9%"), ("Código", "22%"), ("Significado", ""), ("Qué hacer", "30%")], filas))
    if _texto(pieza, "notas"):
        partes.append(f'<div class="aviso nota"><span class="etiqueta">Nota</span><div>{rico(_texto(pieza, "notas"))}</div></div>')
    return "".join(partes)


def _dibujar_secuencia(identificador, pieza, numero) -> str:
    participantes = pieza["participantes"]
    cantidad = len(participantes)
    margen = 54.0
    paso_x = (ANCHO - 2 * margen) / (cantidad - 1)
    centros = [margen + indice * paso_x for indice in range(cantidad)]
    posicion = {participante["id"]: indice for indice, participante in enumerate(participantes)}
    ancho_cabeza = min(104.0, paso_x - 8)
    alto_cabeza = 30.0
    y = alto_cabeza + 22
    trazos: list[str] = []
    marcos: list[list] = []
    abierto: list | None = None
    usados: set[str] = set()
    orden = 0
    for paso in pieza["pasos"]:
        if "condicion" in paso:
            abierto = [y - 8, str(paso["condicion"]), None, None]
            y += 20
            continue
        if "sino" in paso:
            abierto[2], abierto[3] = y - 8, str(paso["sino"])
            y += 20
            continue
        if "fin" in paso:
            marcos.append(abierto + [y - 6])
            abierto = None
            y += 10
            continue
        orden += 1
        rotulo = f"{orden}. {paso['texto']}"
        desde, hasta = posicion[paso["de"]], posicion[paso["a"]]
        tipo = paso.get("tipo", "llamada")
        if desde == hasta:
            usados.add("interno")
            lineas = partir(rotulo, 30)
            caja = max(ancho(linea, LETRA, True) for linea in lineas) + 16
            alto = 11 * len(lineas) + 9
            x = acotar(centros[desde], caja / 2 + 2, ANCHO - caja / 2 - 2)
            marca = tipo == "destacado"
            trazos.append(f'<rect x="{x - caja / 2:.1f}" y="{y - 4:.1f}" width="{caja:.1f}" height="{alto}" rx="4" '
                          f'fill="{"var(--marca-suave)" if marca else "var(--suave)"}" stroke="{"var(--marca)" if marca else "var(--gris)"}" stroke-width=".9"/>')
            trazos.extend(letras(x, y + 8 + 11 * indice, linea, LETRA, 600) for indice, linea in enumerate(lineas))
            y += alto + 14
            continue
        usados.add(tipo)
        x1, x2 = centros[desde], centros[hasta]
        lineas = partir(rotulo, int(max(abs(x2 - x1) - 14, 170) / (LETRA * 0.51)))
        bloque = max(ancho(linea) for linea in lineas) + 8
        medio = acotar((x1 + x2) / 2, bloque / 2 + 2, ANCHO - bloque / 2 - 2)
        color = "var(--marca)" if tipo == "destacado" else "var(--tinta)"
        trazos.append(f'<rect x="{medio - bloque / 2:.1f}" y="{y - 3:.1f}" width="{bloque:.1f}" height="{11 * len(lineas) + 2}" fill="#fff"/>')
        trazos.extend(letras(medio, y + 6 + 11 * indice, linea, LETRA, 700 if tipo == "destacado" else 400, color) for indice, linea in enumerate(lineas))
        y_flecha = y + 11 * len(lineas) + 3
        punteado = ' stroke-dasharray="4 3"' if tipo == "respuesta" else ""
        trazos.append(f'<line x1="{x1:.1f}" y1="{y_flecha:.1f}" x2="{x2 + (2 if x2 < x1 else -2):.1f}" y2="{y_flecha:.1f}" stroke="{color}" '
                      f'stroke-width="{1.7 if tipo == "destacado" else 1.3}"{punteado} marker-end="url(#{identificador}-{"m" if tipo == "destacado" else "n"})"/>')
        y = y_flecha + 17
    alto_total = y - 4
    if alto_total > ALTO_MAXIMO:
        raise ValueError("la secuencia no entra en una página: partirla en dos piezas")
    fondo: list[str] = []
    for arriba, condicion, corte, alternativa, abajo in marcos:
        fondo.append(f'<rect x="3" y="{arriba:.1f}" width="{ANCHO - 6:g}" height="{abajo - arriba:.1f}" rx="4" fill="none" stroke="var(--gris)" stroke-width=".8" stroke-dasharray="5 3"/>')
        for altura, rotulo in ((arriba, condicion), (corte, alternativa)):
            if altura is None:
                continue
            if altura != arriba:
                fondo.append(f'<line x1="6" y1="{altura:.1f}" x2="{ANCHO - 6:g}" y2="{altura:.1f}" stroke="var(--gris)" stroke-width=".8" stroke-dasharray="5 3"/>')
            texto_guarda = f"SI {rotulo}".upper()
            fondo.append(f'<rect x="9" y="{altura + 3:.1f}" width="{ancho(texto_guarda, CHICA, True) + 8:.1f}" height="11" fill="#fff"/>'
                         + letras(12, altura + 11.5, texto_guarda, CHICA, 700, "var(--gris)", "start"))
    for participante, x in zip(participantes, centros):
        fondo.append(f'<line x1="{x:.1f}" y1="{alto_cabeza:g}" x2="{x:.1f}" y2="{alto_total:.1f}" stroke="var(--linea)" stroke-width="1.2" stroke-dasharray="3 3"/>')
        lineas = partir(participante["nombre"], max(8, int((ancho_cabeza - 8) / (LETRA * 0.57))))[:2]
        fondo.append(f'<rect x="{x - ancho_cabeza / 2:.1f}" y="2" width="{ancho_cabeza:.1f}" height="{alto_cabeza - 2:g}" rx="5" fill="var(--oscuro)"/>')
        base = 2 + (alto_cabeza - 2) / 2 + 3.2 - 5.5 * (len(lineas) - 1)
        fondo.extend(letras(x, base + 11 * indice, linea, LETRA, 700, "#fff") for indice, linea in enumerate(lineas))
    dibujo = lienzo(identificador, alto_total + 4, "".join(fondo + trazos), _texto(pieza, "descripcion"))
    claves = [clave for clave in ("llamada", "respuesta", "destacado", "interno") if clave in usados]
    return figura(numero, pieza, dibujo + leyenda(*claves))


def _capas_de_grafo(nodos: list[dict], aristas: list[dict]) -> tuple[dict, set[int]]:
    salidas: dict = {nodo["id"]: [] for nodo in nodos}
    for indice, arista in enumerate(aristas):
        if arista["de"] != arista["a"]:
            salidas[arista["de"]].append((indice, arista["a"]))
    estado: dict = {}
    atras: set[int] = set()

    def recorrer(origen) -> None:
        estado[origen] = 1
        for indice, destino in salidas[origen]:
            if estado.get(destino) == 1:
                atras.add(indice)
            elif destino not in estado:
                recorrer(destino)
        estado[origen] = 2

    for nodo in sorted(nodos, key=lambda item: item.get("tipo", "normal") != "inicio"):
        if nodo["id"] not in estado:
            recorrer(nodo["id"])
    capa = {nodo["id"]: 0 for nodo in nodos}
    for _ in nodos:
        for indice, arista in enumerate(aristas):
            if indice not in atras and arista["de"] != arista["a"]:
                capa[arista["a"]] = max(capa[arista["a"]], capa[arista["de"]] + 1)
    return capa, atras


def _punto_medio(p0, p1, p2, p3) -> tuple[float, float]:
    return tuple((p0[eje] + 3 * p1[eje] + 3 * p2[eje] + p3[eje]) / 8 for eje in (0, 1))


def _dibujar_grafo(identificador, pieza, numero, nodos, aristas, clave_texto) -> tuple[str, list[tuple[int, dict]]]:
    capa, atras = _capas_de_grafo(nodos, aristas)
    niveles = max(capa.values()) + 1
    grupos: list[list[dict]] = [[] for _ in range(niveles)]
    for nodo in nodos:
        grupos[capa[nodo["id"]]].append(nodo)
    lugar: dict = {}
    for nivel, grupo in enumerate(grupos):
        if nivel:
            def peso(nodo) -> float:
                previos = [lugar[a["de"]] for a in aristas if a["a"] == nodo["id"] and a["de"] in lugar]
                return sum(previos) / len(previos) if previos else 0.0
            grupo.sort(key=peso)
        for indice, nodo in enumerate(grupo):
            lugar[nodo["id"]] = indice - (len(grupo) - 1) / 2
    mayor = max(len(grupo) for grupo in grupos)
    horizontal = niveles <= 4 and mayor <= 5
    if not horizontal and mayor > 4:
        raise ValueError("más de 4 elementos en una misma fila: partir el diagrama")
    saltos = [i for i, a in enumerate(aristas) if i not in atras and a["de"] != a["a"] and capa[a["a"]] - capa[a["de"]] > 1]
    hay_lazos = any(a["de"] == a["a"] for a in aristas)
    if horizontal:
        ancho_nodo = min(124.0, (ANCHO - (niveles - 1) * 52) / niveles)
        separacion = (ANCHO - niveles * ancho_nodo) / (niveles - 1) if niveles > 1 else 0
    else:
        util = ANCHO - 84
        ancho_nodo = min(132.0, (util - (mayor - 1) * 22) / mayor)
        separacion = 22.0
    caracteres = max(8, int((ancho_nodo - 12) / (LETRA * 0.57)))
    renglones: dict = {}
    for nodo in nodos:
        nombre = partir(_texto(nodo, "nombre") or _texto(nodo, "texto"), caracteres - (4 if nodo.get("tipo") == "decision" else 0))[:3]
        detalle = partir_codigo(_texto(nodo, "codigo") or _texto(nodo, "detalle"), int((ancho_nodo - 8) / (CHICA * 0.6)))
        renglones[nodo["id"]] = (nombre, detalle)
    alto_nodo = max(12 + 11 * len(nombre) + 9 * len(detalle) for nombre, detalle in renglones.values())
    # Un desvío (vuelta atrás o salto de nivel) va por fuera: abajo si sale de la mitad inferior, arriba si no.
    por_abajo = {indice: lugar[aristas[indice]["de"]] + lugar[aristas[indice]["a"]] > 0 or (indice in saltos and lugar[aristas[indice]["de"]] + lugar[aristas[indice]["a"]] == 0)
                 for indice in [*atras, *saltos]}
    arriba = 34.0 if hay_lazos or any(not valor for valor in por_abajo.values()) else 6.0
    abajo = 34.0 if any(por_abajo.values()) else 6.0
    cajas: dict = {}
    if horizontal:
        paso_y = alto_nodo + 26
        alto_total = arriba + mayor * paso_y - 26 + abajo
        centro_y = arriba + (mayor * paso_y - 26) / 2
        for nodo in nodos:
            x = capa[nodo["id"]] * (ancho_nodo + separacion)
            cy = centro_y + lugar[nodo["id"]] * paso_y
            cajas[nodo["id"]] = (x, cy - alto_nodo / 2, ancho_nodo, alto_nodo)
    else:
        paso_y = alto_nodo + 24
        alto_total = 6 + niveles * paso_y - 24 + 6
        for nodo in nodos:
            cx = ANCHO / 2 + lugar[nodo["id"]] * (ancho_nodo + separacion)
            cajas[nodo["id"]] = (cx - ancho_nodo / 2, 6 + capa[nodo["id"]] * paso_y, ancho_nodo, alto_nodo)
    if alto_total > ALTO_MAXIMO:
        raise ValueError("el diagrama no entra en una página: partirlo en dos piezas")
    trazos: list[str] = []
    rotulos: list[str] = []
    numeradas: list[tuple[int, dict]] = []
    contador = {"atras": 0, "salto": 0}
    for indice, arista in enumerate(aristas):
        x1, y1, w1, h1 = cajas[arista["de"]]
        x2, y2, w2, h2 = cajas[arista["a"]]
        es_atras, es_salto, lazo = indice in atras, indice in saltos, arista["de"] == arista["a"]
        if lazo:
            p0, p3 = (x1 + w1 * .42, y1), (x1 + w1 * .58, y1 - 2)
            p1, p2 = (p0[0] - 12, y1 - 32), (p3[0] + 12, y1 - 32)
        elif horizontal and not es_atras and not es_salto:
            p0, p3 = (x1 + w1, y1 + h1 / 2), (x2 - 2, y2 + h2 / 2)
            medio = (p0[0] + p3[0]) / 2
            p1, p2 = (medio, p0[1]), (medio, p3[1])
        elif horizontal:
            clave = "atras" if es_atras else "salto"
            contador[clave] += 1
            borde = 1 if por_abajo[indice] else 0
            desvio = (30 + 6 * (contador[clave] - 1)) * (1 if borde else -1)
            corrimiento = w1 * (.3 if es_atras else .7)
            p0, p3 = (x1 + corrimiento, y1 + h1 * borde), (x2 + w2 - corrimiento, y2 + h2 * borde + (2 if borde else -2))
            p1, p2 = (p0[0], p0[1] + desvio), (p3[0], p3[1] + desvio)
        elif not es_atras and not es_salto:
            p0, p3 = (x1 + w1 / 2, y1 + h1), (x2 + w2 / 2, y2 - 2)
            medio = (p0[1] + p3[1]) / 2
            p1, p2 = (p0[0], medio), (p3[0], medio)
        else:
            clave = "atras" if es_atras else "salto"
            contador[clave] += 1
            desvio = (34 + 6 * (contador[clave] - 1)) * (-1 if es_atras else 1)
            borde = 0 if es_atras else 1
            p0, p3 = (x1 + w1 * borde, y1 + h1 * (.7 if es_atras else .3)), (x2 + w2 * borde + (-2 if es_atras else 2), y2 + h2 * (.3 if es_atras else .7))
            p1, p2 = (p0[0] + desvio, p0[1]), (p3[0] + desvio, p3[1])
        punteado = ' stroke-dasharray="4 3"' if es_atras else ""
        trazos.append(f'<path d="M{p0[0]:.1f} {p0[1]:.1f}C{p1[0]:.1f} {p1[1]:.1f} {p2[0]:.1f} {p2[1]:.1f} {p3[0]:.1f} {p3[1]:.1f}" fill="none" '
                      f'stroke="var(--tinta)" stroke-width="1.2"{punteado} marker-end="url(#{identificador}-n)"/>')
        etiqueta = _texto(arista, clave_texto)
        if not etiqueta:
            continue
        mx, my = _punto_medio(p0, p1, p2, p3)
        if len(etiqueta) <= ETIQUETA_CORTA:
            caja = ancho(etiqueta, CHICA) + 6
            mx = acotar(mx, caja / 2 + 1, ANCHO - caja / 2 - 1)
            rotulos.append(f'<rect x="{mx - caja / 2:.1f}" y="{my - 6:.1f}" width="{caja:.1f}" height="11" rx="2" fill="#fff"/>' + letras(mx, my + 2.6, etiqueta, CHICA, 500, "var(--gris)"))
        else:
            numeradas.append((len(numeradas) + 1, arista))
            rotulos.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="6.5" fill="#fff" stroke="var(--tinta)" stroke-width=".9"/>' + letras(mx, my + 2.8, str(len(numeradas)), CHICA, 700))
    formas: list[str] = []
    usados: list[str] = []
    estilos = {
        "inicio": ("#fff", "var(--tinta)", "var(--tinta)", ""), "normal": ("#fff", "var(--tinta)", "var(--tinta)", ""),
        "foco": ("var(--marca)", "var(--marca)", "var(--sobre-marca)", ""), "final": ("var(--oscuro)", "var(--oscuro)", "#fff", ""),
        "externo": ("#fff", "var(--gris)", "var(--tinta)", ' stroke-dasharray="4 3"'), "datos": ("var(--suave)", "var(--gris)", "var(--tinta)", ""),
        "decision": ("var(--marca-suave)", "var(--marca)", "var(--tinta)", ""),
    }
    for nodo in nodos:
        tipo = nodo.get("tipo", "normal")
        if tipo not in usados:
            usados.append(tipo)
        x, y, w, h = cajas[nodo["id"]]
        relleno, borde, color, extra = estilos[tipo]
        if tipo == "decision":
            formas.append(f'<path d="M{x + 11:.1f} {y:.1f}L{x + w - 11:.1f} {y:.1f}L{x + w:.1f} {y + h / 2:.1f}L{x + w - 11:.1f} {y + h:.1f}L{x + 11:.1f} {y + h:.1f}L{x:.1f} {y + h / 2:.1f}z" fill="{relleno}" stroke="{borde}" stroke-width="1.2"/>')
        else:
            radio = h / 2 if tipo == "inicio" else 5
            formas.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radio:.1f}" fill="{relleno}" stroke="{borde}" stroke-width="1.2"{extra}/>')
        nombre, detalle = renglones[nodo["id"]]
        alto_texto = 11 * len(nombre) + 9 * len(detalle)
        base = y + (h - alto_texto) / 2 + 8.4
        formas.extend(letras(x + w / 2, base + 11 * indice, linea, LETRA, 400 if tipo == "decision" else 700, color) for indice, linea in enumerate(nombre))
        formas.extend(letras(x + w / 2, base + 11 * len(nombre) - 1 + 9 * indice, linea, CHICA, 400,
                             color if tipo in ("foco", "final") else "var(--gris)", mono=True) for indice, linea in enumerate(detalle))
    dibujo = lienzo(identificador, alto_total, "".join(trazos + formas + rotulos), _texto(pieza, "descripcion"))
    return dibujo + leyenda(*[tipo for tipo in NODOS if tipo in usados], *(["vuelta"] if atras else [])), numeradas


def _dibujar_estados(identificador, pieza, numero) -> str:
    dibujo, numeradas = _dibujar_grafo(identificador, pieza, numero, pieza["estados"], pieza["transiciones"], "cuando")
    nombres = {estado["id"]: _texto(estado, "nombre") for estado in pieza["estados"]}
    numero_de = {id(arista): orden for orden, arista in numeradas}
    con_codigo = any(_texto(e, "codigo") for e in pieza["estados"])
    estados = tabla([("Estado", "22%")] + ([("Código", "22%")] if con_codigo else []) + [("Significado", "")],
                    [[f"<b>{escape(_texto(e, 'nombre'))}</b>"] + ([f"<code>{escape(_texto(e, 'codigo'))}</code>" if _texto(e, "codigo") else "—"] if con_codigo else [])
                     + [rico(_texto(e, "significado"))] for e in pieza["estados"]])
    transiciones = tabla(([("N.º", "8%")] if numero_de else []) + [("De", "20%"), ("A", "20%"), ("Cuándo", "")],
                         [([str(numero_de.get(id(t), "")) or "—"] if numero_de else []) + [escape(nombres[t["de"]]), escape(nombres[t["a"]]), rico(_texto(t, "cuando"))]
                          for t in pieza["transiciones"]])
    return figura(numero, pieza, dibujo, f'<p class="rotulo">Estados</p>{estados}<p class="rotulo">Transiciones</p>{transiciones}')


def _dibujar_flujo(identificador, pieza, numero) -> str:
    dibujo, numeradas = _dibujar_grafo(identificador, pieza, numero, pieza["nodos"], pieza["conexiones"], "texto")
    despues = ""
    if numeradas:
        nombres = {nodo["id"]: _texto(nodo, "texto") for nodo in pieza["nodos"]}
        despues = '<p class="rotulo">Conexiones numeradas</p>' + tabla(
            [("N.º", "8%"), ("De", "24%"), ("A", "24%"), ("Condición o dato", "")],
            [[str(orden), escape(nombres[a["de"]]), escape(nombres[a["a"]]), rico(_texto(a, "texto"))] for orden, a in numeradas])
    return figura(numero, pieza, dibujo, despues)


def _dibujar_capas(identificador, pieza, numero) -> str:
    bandas = []
    for capa in pieza["capas"]:
        detalle = f'<span>{rico(_texto(capa, "detalle"))}</span>' if _texto(capa, "detalle") else ""
        partes = "".join(
            f'<div class="parte"><b>{rico(_texto(parte, "nombre"))}</b>' + (f'<span>{rico(_texto(parte, "detalle"))}</span>' if _texto(parte, "detalle") else "") + "</div>"
            for parte in capa["piezas"])
        bandas.append(f'<div class="capa"><div class="capa-nombre"><b>{escape(_texto(capa, "nombre"))}</b>{detalle}</div><div class="capa-partes">{partes}</div></div>')
    return figura(numero, pieza, f'<div class="capas">{"".join(bandas)}</div>')


def _dibujar_datos(identificador, pieza, numero) -> str:
    titulo = f'<h3>{escape(_texto(pieza, "titulo"))}</h3>' if _texto(pieza, "titulo") else ""
    filas = [[f"<b>{rico(_texto(d, 'dato'))}</b>", f'<span class="pill {CLASES_DATO[d["clase"]][0]}">{CLASES_DATO[d["clase"]][1]}</span>',
              rico(_texto(d, "donde")), rico(_texto(d, "tratamiento"))] for d in pieza["datos"]]
    return titulo + tabla([("Dato", "22%"), ("Clase", "15%"), ("Dónde vive", "26%"), ("Tratamiento", "")], filas)


def _dibujar_credenciales(identificador, pieza, numero) -> str:
    titulo = f'<h3>{escape(_texto(pieza, "titulo"))}</h3>' if _texto(pieza, "titulo") else ""
    filas = [[f"<b>{rico(_texto(a, 'nombre'))}</b>", f"<code>{escape(_texto(a, 'valor'))}</code>" if _texto(a, "valor") else "Se entrega por canal seguro",
              rico(_texto(a, "nota")) or "—"] for a in pieza["accesos"]]
    vigencia = f" Vigencia: {rico(_texto(pieza, 'vigencia'))}." if _texto(pieza, "vigencia") else ""
    return (
        f'{titulo}<div class="aviso riesgo"><span class="etiqueta">Confidencial</span><div>Accesos de <b>{rico(_texto(pieza, "ambiente"))}</b>. '
        f'Su impresión fue autorizada por {rico(_texto(pieza, "autorizado_por"))}.{vigencia} Guardarlos en un gestor de secretos; '
        f'no copiarlos en repositorios, tickets ni capturas.</div></div>'
        + tabla([("Acceso", "28%"), ("Valor", "36%"), ("Nota", "")], filas)
    )


def _dibujar_tabla(identificador, pieza, numero) -> str:
    columnas = TABLAS[pieza["clase"]]
    titulo = f'<h3>{escape(_texto(pieza, "titulo"))}</h3>' if _texto(pieza, "titulo") else ""
    encabezados = [(nombre, medida) for _, nombre, medida, _ in columnas]
    filas = []
    for orden, fila in enumerate(pieza["filas"], start=1):
        celdas = []
        for clave, _, _, _ in columnas:
            valor = _texto(fila, clave)
            if clave == "ejemplo" and fila.get("sensible"):
                celdas.append('<span class="pill no">Sensible</span> No se documenta')
            elif clave in PILLS_DE_COLUMNA and clave in fila:
                celdas.append('<span class="pill {}">{}</span>'.format(*PILLS_DE_COLUMNA[clave][fila[clave]]))
            elif clave in EN_CODIGO and valor:
                celdas.append(f"<code>{escape(valor)}</code>")
            else:
                celdas.append(rico(valor) or "—")
        filas.append(celdas)
        if pieza["clase"] in NUMERADAS:
            filas[-1].insert(0, str(orden))
    if pieza["clase"] in NUMERADAS:
        encabezados.insert(0, ("N.º", "8%"))
    return titulo + tabla(encabezados, filas, "")


REVISORES = {
    "endpoint": _revisar_endpoint, "secuencia": _revisar_secuencia, "estados": _revisar_estados, "flujo": _revisar_flujo,
    "capas": _revisar_capas, "datos-sensibles": _revisar_datos, "credenciales": _revisar_credenciales, "tabla": _revisar_tabla,
}
DIBUJANTES = {
    "endpoint": _dibujar_endpoint, "secuencia": _dibujar_secuencia, "estados": _dibujar_estados, "flujo": _dibujar_flujo,
    "capas": _dibujar_capas, "datos-sensibles": _dibujar_datos, "credenciales": _dibujar_credenciales, "tabla": _dibujar_tabla,
}
CON_FIGURA = ("secuencia", "estados", "flujo", "capas")


def dibujar(identificador: str, pieza: dict, numero: int) -> str:
    return f'<div class="pieza pieza-{pieza["tipo"]}" id="pieza-{identificador}">{DIBUJANTES[pieza["tipo"]](identificador, pieza, numero)}</div>'
