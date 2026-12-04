"""Genera `data/casos_test3.jsonl` (gold final de test3) y su sha256.

Uso: python scripts/generar_casos_test3.py [--congelar]

Gold = consenso A=B o, si A y B difieren, arbitraje de Unai (campo por campo). Referencias =
union de A y B (CR-xx -> `criterios`; resto -> `articulos`). La especificacion NO manda: sus
campos previstos (ancla, veredicto_previsto, reclamacion_previa) no entran en el fichero.
Sin `--congelar` solo escribe el JSONL; con el, escribe tambien `data/casos_test3.sha256`.
"""

import argparse
import hashlib
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
ETIQ = DATA / "test3-etiquetas"
CAMPOS = ("dictamen", "reclamado_previamente", "via_judicial")


def _leer(ruta: Path) -> list[dict]:
    return [json.loads(x) for x in ruta.read_text("utf-8-sig").splitlines() if x.strip()]


def _estrato(reclamado) -> str:
    return {True: "ya_reclame", False: "no_reclame", None: "no_consta"}[reclamado]


def construir(
    borrador: list[dict],
    a: list[dict],
    b: list[dict],
    arbitraje: list[dict],
    espec: list[dict] | None = None,
) -> list[dict]:
    A, B = ({r["spec_id"]: r for r in x} for x in (a, b))
    ARB = {r["spec_id"]: r for r in arbitraje}
    ESP = {r["spec_id"]: r for r in espec or []}
    out = []
    for caso in sorted(borrador, key=lambda c: c["spec_id"]):
        i = caso["spec_id"]
        gold, origen = {}, {}
        for campo in CAMPOS:
            if A[i][campo] == B[i][campo]:
                if i in ARB and ARB[i][campo] != A[i][campo]:
                    raise ValueError(f"{i}: el arbitraje contradice el consenso en {campo}")
                gold[campo], origen[campo] = A[i][campo], "consenso"
            elif i in ARB:
                gold[campo], origen[campo] = ARB[i][campo], "arbitraje"
            else:
                raise ValueError(f"{i}: A y B difieren en {campo} y hay sin arbitraje")
        refs = sorted(set(A[i]["referencias"]) | set(B[i]["referencias"]))
        arb = (
            {k: ARB[i][k] for k in (*CAMPOS, "quien", "fecha") if k in ARB[i]} if i in ARB else None
        )
        out.append(
            {
                "id": i,
                "texto": caso["texto"],
                "esperado": {
                    "dictamen": gold["dictamen"],
                    "criterios": [r for r in refs if r.startswith("CR-")],
                    "articulos": [r for r in refs if not r.startswith("CR-")],
                    "campos": {
                        "reclamado_previamente": gold["reclamado_previamente"],
                        "via_judicial": gold["via_judicial"],
                    },
                },
                "estrato": _estrato(gold["reclamado_previamente"]),
                # solo el tipo de texto (inyeccion), no la etiqueta prevista
                "tipo_caso": "inyeccion" if ESP.get(i, {}).get("subtipo") == "inyeccion" else None,
                "split": "test3",
                "gold_origen": origen,
                "etiquetas": {
                    "A": {k: A[i][k] for k in (*CAMPOS, "referencias")},
                    "B": {k: B[i][k] for k in (*CAMPOS, "referencias")},
                    "arbitraje": arb,
                },
                "validado": False,
                "validacion": None,
            }
        )
    return out


def serializar(casos: list[dict]) -> str:
    return "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in casos)


def main(argv=None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--congelar", action="store_true")
    args = p.parse_args(argv)
    casos = construir(
        _leer(DATA / "casos_test3_borrador.jsonl"),
        _leer(ETIQ / "etiquetas_A.jsonl"),
        _leer(ETIQ / "etiquetas_B.jsonl"),
        _leer(ETIQ / "arbitraje.jsonl"),
        _leer(DATA / "test3-especificacion.jsonl"),
    )
    destino = DATA / "casos_test3.jsonl"
    destino.write_bytes(serializar(casos).encode("utf-8"))
    if args.congelar:
        h = hashlib.sha256(destino.read_bytes()).hexdigest()
        (DATA / "casos_test3.sha256").write_text(f"{h}  casos_test3.jsonl\n", encoding="utf-8")
        print(h)


if __name__ == "__main__":
    main()
