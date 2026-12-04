"""Consulta de recuperación: texto de la reclamación sin ruido que no identifica la situación.

Heurística general (no depende de ningún caso): quita saludo, firma, cifras, nombres propios
(palabras en mayúscula inicial dentro de la frase) y la entidad que detectó el extractor.
Además, una consulta fija de admisibilidad que se fusiona con la principal.
"""

import re

CONSULTA_ADMISIBILIDAD = (
    "reclamación previa presentada a la entidad antes de acudir al Banco de España, plazo "
    "para reclamar y vía judicial o procedimiento alternativo, admisión de la reclamación"
)

_SALUDO = re.compile(
    r"^\s*(estimad[oa]s?|buen[oa]s?\s+(d[ií]as|tardes|noches)|hola|muy\s+se[ñn]or|a\s+quien)"
    r"[^\n]*\n?",
    re.IGNORECASE,
)
_FIRMA = re.compile(
    r"^\s*(atentamente|un\s+saludo|saludos|cordialmente|gracias|fdo|firmado|reciba|"
    r"quedo\s+a\s+la\s+espera)\b",
    re.IGNORECASE,
)
_FIN_FRASE = (".", "!", "?", ":", "\n")


def _quitar_firma(texto: str) -> str:
    lineas = texto.splitlines()
    for i, ln in enumerate(lineas):
        if _FIRMA.match(ln):
            return "\n".join(lineas[:i])
    return texto


def _quitar_nombres_propios(texto: str) -> str:
    out: list[str] = []
    inicio = True  # primera palabra de una frase: no se puede distinguir de un nombre
    for tok in re.split(r"(\s+)", texto):
        if tok.strip() and tok[0].isupper() and not inicio:
            tok = ""
        if tok.strip():
            inicio = tok.endswith(_FIN_FRASE)
        elif "\n" in tok:
            inicio = True
        out.append(tok)
    return "".join(out)


def limpiar_consulta(texto: str, entidad: str | None = None) -> str:
    t = _SALUDO.sub("", texto, count=1)
    t = _quitar_firma(t)
    if entidad and entidad.strip():
        t = re.sub(re.escape(entidad.strip()), " ", t, flags=re.IGNORECASE)
    t = _quitar_nombres_propios(t)
    t = " ".join(w for w in t.split() if not any(c.isdigit() for c in w) and w != "€")
    return re.sub(r"\s+", " ", t).strip()
