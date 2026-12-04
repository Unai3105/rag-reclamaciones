"""Acuerdo entre etiquetadores del test3 (A, B) y con la especificación. Reproducible, sin red.

    python eval/diagnostico/kappa_test3.py            # informe en Markdown por stdout
    python eval/diagnostico/kappa_test3.py --json     # lo mismo en JSON

κ de Cohen = (po - pe) / (1 - pe). Con n=40 el intervalo es amplio: el que se da es una
aproximación normal (error típico simple, Cohen) y solo orienta. Con κ indefinido (pe=1) se
devuelve None. Los valores null cuentan como una clase más ("null").
"""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ETIQ = RAIZ / "data" / "test3-etiquetas"
ESPEC = RAIZ / "data" / "test3-especificacion.jsonl"

# campo comparado -> (campo en etiquetas, campo en la especificación)
CAMPOS = {
    "dictamen": ("dictamen", "veredicto_previsto"),
    "reclamado_previamente": ("reclamado_previamente", "reclamacion_previa"),
    "via_judicial": ("via_judicial", "via_judicial"),
}


def leer_jsonl(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        return [json.loads(x) for x in f if x.strip()]


def por_spec_id(filas):
    return {f["spec_id"]: f for f in filas}


def _clase(v):
    return "null" if v is None else str(v).lower() if isinstance(v, bool) else v


def acuerdo(a, b):
    return sum(x == y for x, y in zip(a, b, strict=True)) / len(a)


def kappa(a, b):
    """(κ, error típico aproximado). κ=None si es indefinido (una sola clase en ambos)."""
    n = len(a)
    po = acuerdo(a, b)
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n**2
    if pe >= 1:
        return None, None
    k = (po - pe) / (1 - pe)
    ee = math.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))
    return k, ee


def matriz(a, b, clases):
    c = Counter(zip(a, b, strict=True))
    return {x: {y: c[(x, y)] for y in clases} for x in clases}


def comparar(pares):
    """pares: lista de (valor_1, valor_2) -> dict con n, acuerdo, kappa, ic95."""
    a = [_clase(p[0]) for p in pares]
    b = [_clase(p[1]) for p in pares]
    k, ee = kappa(a, b)
    ic = None if k is None else (round(k - 1.96 * ee, 3), round(min(1.0, k + 1.96 * ee), 3))
    return {
        "n": len(a),
        "acuerdo": round(acuerdo(a, b), 3),
        "kappa": None if k is None else round(k, 3),
        "ic95_aprox": ic,
    }


def calcular(a_filas, b_filas, espec_filas):
    A, B, E = por_spec_id(a_filas), por_spec_id(b_filas), por_spec_id(espec_filas)
    ids = sorted(set(A) & set(B) & set(E))
    res = {"n": len(ids), "A_vs_B": {}, "A_vs_espec": {}, "B_vs_espec": {}}
    for campo, (ce, cs) in CAMPOS.items():
        res["A_vs_B"][campo] = comparar([(A[i][ce], B[i][ce]) for i in ids])
        res["A_vs_espec"][campo] = comparar([(A[i][ce], E[i][cs]) for i in ids])
        res["B_vs_espec"][campo] = comparar([(B[i][ce], E[i][cs]) for i in ids])
    clases = ["procede", "no_procede", "insuficiente"]
    res["matriz_dictamen_A_filas_B_columnas"] = matriz(
        [A[i]["dictamen"] for i in ids], [B[i]["dictamen"] for i in ids], clases
    )
    return res


def a_markdown(res):
    out = [f"# κ test3 (n={res['n']}; con n tan pequeño κ es impreciso, ver IC aprox.)", ""]
    for sec, tit in (
        ("A_vs_B", "A vs B"),
        ("A_vs_espec", "A vs especificación"),
        ("B_vs_espec", "B vs especificación"),
    ):
        out += [f"## {tit}", "", "| campo | acuerdo | κ | IC95 aprox. |", "|---|---|---|---|"]
        for campo, r in res[sec].items():
            out.append(f"| {campo} | {r['acuerdo']} | {r['kappa']} | {r['ic95_aprox']} |")
        out.append("")
    m = res["matriz_dictamen_A_filas_B_columnas"]
    cl = list(m)
    out += [
        "## Matriz de dictamen (filas A, columnas B)",
        "",
        "| A \\ B | " + " | ".join(cl) + " |",
        "|---|" + "---|" * len(cl),
    ]
    out += [f"| {x} | " + " | ".join(str(m[x][y]) for y in cl) + " |" for x in cl]
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    res = calcular(
        leer_jsonl(ETIQ / "etiquetas_A.jsonl"),
        leer_jsonl(ETIQ / "etiquetas_B.jsonl"),
        leer_jsonl(ESPEC),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else a_markdown(res))


if __name__ == "__main__":
    main()
