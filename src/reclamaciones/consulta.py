"""Consulta de recuperación: el texto de la reclamación sin ruido ESTRUCTURAL.

Heurística general (no depende de ningún caso). Solo se quita lo que no describe la situación:
saludo de apertura (hasta el primer signo de puntuación), despedida y firma (buscadas solo en
las últimas líneas) e identificadores (DNI/NIE, IBAN, correos, URL, teléfonos, referencias de
6 o más cifras). Se conservan MAYÚSCULAS y siglas (IRPH, TAE), cifras, plazos, importes,
entidades y referencias legales («art. 33 ter», «Ley 16/2011»): son señal de recuperación.
Si la consulta limpia queda vacía se usa el original. Los textos largos no se truncan: se
parten en segmentos que se fusionan por RRF (véase `segmentar`).
Además, una consulta fija de admisibilidad que se fusiona con la principal.
"""

import re

CONSULTA_ADMISIBILIDAD = (
    "reclamación previa presentada a la entidad antes de acudir al Banco de España, plazo "
    "para reclamar y vía judicial o procedimiento alternativo, admisión de la reclamación"
)

_PUNT = r"[,.:;!?]"
# «Estimado/a...» solo es saludo si es una fórmula corta que termina en puntuación o salto de
# línea («Estimados señores:»); «Estimada entidad me han cobrado...» es cuerpo y no se toca.
_SALUDO = re.compile(
    r"^\s*(?:"
    r"estimad[oa]s?(?:\s+(?:se[ñn]or(?:es|a|as)?|entidad|equipo|cliente))?"
    r"(?=[ \t]*(?:[,.:;!?]|\n|$))"
    r"|muy\s+se[ñn]or(?:es|a|as)?(?:\s+m[ií]os?)?"
    r"|a\s+quien\s+(?:corresponda|pueda\s+interesar)"
    r"|hola|buen[oa]s(?:\s+(?:d[ií]as|tardes|noches))?"
    rf")(?:\s*{_PUNT})?",
    re.IGNORECASE,
)
# Despedida: la línea entera es la fórmula, o empieza por «Gracias por/de antemano».
_DESPEDIDA = re.compile(
    r"^\s*(?:(?:atentamente|un\s+saludo|saludos|cordialmente|reciba\s+un\s+(?:cordial\s+)?saludo|"
    r"quedo\s+a\s+la\s+espera(?:\s+de\s+su\s+respuesta)?|a\s+la\s+espera|gracias)"
    r"[\s,.:;!]*$|(?:fdo|firmado)\b.*$|gracias\s+(?:por|de\s+antemano)\b.*$)",
    re.IGNORECASE,
)
_LINEAS_FIRMA = 4  # la despedida solo se busca en las últimas líneas
_IDENTIFICADORES = re.compile(
    r"\b[A-Za-z]{2}\d{2}(?:\s?\d{4}){3,}\b"  # IBAN
    r"|\b[XYZxyz]?\d{7,8}[A-Za-z]\b"  # DNI / NIE
    r"|[\w.+-]+@[\w-]+\.[\w.-]+"  # correo
    r"|https?://\S+|www\.\S+"  # URL
    r"|\b(?:\+34\s?)?[6789]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}\b"  # teléfono
    r"|\b\d{6,}\b(?!\s*(?:€|(?i:eur)))",  # referencias largas; un importe no se borra
)


def _quitar_saludo(texto: str) -> str:
    for _ in range(2):  # «Hola, buenas tardes.»
        nuevo = _SALUDO.sub("", texto, count=1)
        if nuevo == texto:
            break
        texto = nuevo.lstrip()
    return texto


def _quitar_despedida(texto: str) -> str:
    lineas = texto.splitlines()
    for i in range(max(1, len(lineas) - _LINEAS_FIRMA), len(lineas)):
        ln = lineas[i]
        if _DESPEDIDA.match(ln):
            return "\n".join(lineas[:i])
    return texto


def limpiar_consulta(texto: str) -> str:
    t = _quitar_despedida(_quitar_saludo(texto))
    t = _IDENTIFICADORES.sub(" ", t)
    limpio = re.sub(r"\s+", " ", t).strip()
    return limpio or texto


def segmentar(texto: str, max_chars: int = 600, max_segmentos: int = 3) -> list[str]:
    """Parte el texto en ventanas por frases de hasta `max_chars` (no recorta el final).

    Si salen más de `max_segmentos`, se eligen repartidas incluyendo la primera y la última.
    """
    frases = [f for f in re.split(r"(?<=[.!?;])\s+|\n+", texto) if f.strip()]
    ventanas: list[str] = []
    actual = ""
    for f in frases:
        while len(f) > max_chars:  # frase sin puntuación más larga que la ventana
            corte = f.rfind(" ", 0, max_chars)
            corte = corte if corte > 0 else max_chars
            if actual:
                ventanas.append(actual)
                actual = ""
            ventanas.append(f[:corte].strip())
            f = f[corte:].strip()
        if actual and len(actual) + 1 + len(f) > max_chars:
            ventanas.append(actual)
            actual = f
        else:
            actual = f"{actual} {f}".strip()
    if actual:
        ventanas.append(actual)
    if not ventanas:
        return [texto]
    if len(ventanas) > max_segmentos:
        n = len(ventanas) - 1
        idx = sorted({round(i * n / (max_segmentos - 1)) for i in range(max_segmentos)})
        ventanas = [ventanas[i] for i in idx]
    return ventanas
