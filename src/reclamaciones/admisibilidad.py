"""Admisibilidad a partir de los campos ya extraídos: reglas generales, antes del dictamen.

Derivadas de la Orden ECC/2502/2012 (BOE-A-2012-14363), no de ningún caso:
- art. 7.1: para admitir la reclamación es imprescindible acreditar que se formuló antes a la
  entidad (salvo las excepciones de los apartados 2 y 4, que el extractor refleja con `true`);
- art. 10.1.a y 10.4: no se tramitan reclamaciones sobre una materia pendiente de litigio
  judicial, arbitral o administrativo;
- art. 10.2.a: tampoco las que omiten datos esenciales (no se concreta el motivo ni la
  pretensión).

Los campos son tri-estado (true/false/None = desconocido): solo un «no» o un «en curso»
EXPLÍCITOS activan la abstención; el dato ausente nunca la provoca. Los motivos son fijos
(sin texto libre del modelo).
"""

from reclamaciones.schemas import Campos

MOTIVOS = {
    "sin_reclamacion_previa": (
        "Inadmisión: no consta reclamación previa a la entidad (Orden ECC/2502/2012, art. 7.1)"
    ),
    "via_judicial": (
        "Inadmisión: la materia está pendiente de procedimiento judicial, arbitral o "
        "administrativo (Orden ECC/2502/2012, art. 10.1.a y 10.4)"
    ),
    "datos_esenciales": (
        "Inadmisión: no se concreta el motivo ni la pretensión de la reclamación "
        "(Orden ECC/2502/2012, art. 10.2.a)"
    ),
}


def regla_inadmision(campos: Campos) -> str | None:
    """Clave de la regla que se activa, o None si la reclamación es admisible a trámite."""
    if campos.reclamado_previamente_a_la_entidad is False:
        return "sin_reclamacion_previa"
    if campos.via_judicial_en_curso is True:
        return "via_judicial"
    if not campos.pretension and not campos.producto and campos.importe_eur is None:
        return "datos_esenciales"
    return None


def motivo_inadmision(campos: Campos) -> str | None:
    regla = regla_inadmision(campos)
    return MOTIVOS[regla] if regla else None
