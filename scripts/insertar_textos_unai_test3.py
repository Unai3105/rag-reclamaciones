# ruff: noqa: E501
"""Inserta los 7 textos escritos por Unai en el borrador de test3 (texto literal)."""

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BORRADOR = RAIZ / "data" / "casos_test3_borrador.jsonl"

TEXTOS_UNAI = {
    "S3-14": "Tenía una línea de crédito de 40 000 euros que son para el taller. Parece que no me la han renovado, pero no sé, no me han avisado. He reclamado, pero no me contestan.",
    "S3-19": "Tengo un problema, en 2019 firmé un aval de 12 000 euros, pero he perdido el documento original. Me dicen que sigue vigente, pero no sé en qué ha quedado el tema.",
    "S3-23": "He hecho una reclamación de 210 euros que me cobraron en abril de 2025 porque no sé de dónde me han cobrado eso. Ya lo he reclamado, pero todavía no me han contestado.",
    "S3-27": "He visto que me han subido la comisión de 2 euros a 5 al mes. Sí que es verdad que me han avisado por correo y por la app.",
    "S3-30": "Tengo una demanda en el juzgado por intereses de un préstamo, fui a reclamar al banco, pero me lo han denegado.",
    "S3-36": "Estoy reclamando un cargo de 250 euros que no sé de dónde viene, pero creo que me he contradicho o que me contradigo con quién tenía realmente mi tarjeta o quién la usó.",
    "S3-38": "Me han cobrado una comisión de 45 euros por descubierto y quiero ir directo al Banco de España. Todavía no he reclamado nada.",
}


def main():
    filas = [json.loads(x) for x in BORRADOR.read_text(encoding="utf-8").splitlines() if x]
    for f in filas:
        if f["spec_id"] in TEXTOS_UNAI:
            f["texto"] = TEXTOS_UNAI[f["spec_id"]]
            f["generador"] = "unai"
            f.pop("pendiente_unai", None)
    BORRADOR.write_text(
        "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas),
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
