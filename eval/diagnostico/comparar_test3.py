# ruff: noqa: E501
"""Comparacion pareada de dos variantes sobre test3 (solo lectura, sin LLM, reproducible).

    python eval/diagnostico/comparar_test3.py            # Markdown por stdout
    python eval/diagnostico/comparar_test3.py --json     # JSON
    python eval/diagnostico/comparar_test3.py --md docs/test3-comparacion.md

Lee el `por_caso` de las dos mediciones (eval/results_test3/variante-*/), el gold congelado
`data/casos_test3.jsonl` y `data/criterios.yaml`. Por caso y variante: dictamen correcto,
abstencion correcta/indebida, cita v1/v2 y acierto de `reclamado_previamente` en el estrato
«no consta» (gold null; error = salida True/False). McNemar exacto bilateral sobre dictamen,
diferencia pareada con IC bootstrap percentil 95 % (10 000 remuestreos de casos, semilla fija) y
la REGLA PRE-REGISTRADA: adoptar `con-prompt-a3` solo si mejora el dictamen con p < 0,10 Y no
aumenta los False espurios en el estrato «no consta». Con n=40 la potencia es baja.
"""

import argparse
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from abstenciones import DESCRIPCION, ORDEN, clasificar_motivo  # noqa: E402
from comun import wilson  # noqa: E402

from reclamaciones import evaluacion as ev  # noqa: E402

RES = RAIZ / "eval" / "results_test3"
FICHERO = "2026-12-04_hibrida_rerank_test3.json"
SEMILLA, N_BOOT, ALFA_REGLA = 20261204, 10_000, 0.10
VEREDICTOS = ("procede", "no_procede", "insuficiente")
ESTRATOS = ("no_consta", "no_reclame", "ya_reclame")


def mcnemar_exacto(b: int, c: int) -> float:
    """p bilateral exacta (binomial 0,5) sobre los b+c casos discordantes."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    cola = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * cola)


def diff_pareada_ic(
    ok_sin: list[bool], ok_con: list[bool], seed: int = SEMILLA, n_boot: int = N_BOOT
) -> tuple[float, float, float]:
    """(diferencia con-sin, IC95 bootstrap percentil) remuestreando casos."""
    d = [int(c) - int(s) for s, c in zip(ok_sin, ok_con, strict=True)]
    n = len(d)
    obs = sum(d) / n
    rng = random.Random(seed)
    medias = sorted(sum(rng.choices(d, k=n)) / n for _ in range(n_boot))
    return obs, medias[int(0.025 * n_boot)], medias[int(0.975 * n_boot) - 1]


def metricas_caso(caso: dict, pc: dict, por_criterio: dict) -> dict:
    e = caso["esperado"]
    abst = pc["obtenido"] == "insuficiente"
    emitido = not abst
    citados = [ev.articulo_de(f) for f in pc["citas"]]
    cita_v1 = cita_v2 = None
    if emitido:
        cita_v1 = bool(citados) and all(x in ev.permitidos(caso, por_criterio) for x in citados)
        gold = ev.gold_v2(caso, por_criterio)
        cita_v2 = bool(citados) and all(ev._expandir(x, por_criterio) & gold for x in citados)
    rec = (pc.get("campos_obtenidos") or {}).get("reclamado_previamente_a_la_entidad")
    gold_rec = e["campos"]["reclamado_previamente"]
    return {
        "id": caso["id"],
        "gold": e["dictamen"],
        "obtenido": pc["obtenido"],
        "estrato": caso.get("estrato"),
        "dictamen_ok": pc["obtenido"] == e["dictamen"],
        "abstencion": abst,
        "abstencion_correcta": abst and e["dictamen"] == "insuficiente",
        "abstencion_indebida": abst and e["dictamen"] != "insuficiente",
        "cita_v1": cita_v1,
        "cita_v2": cita_v2,
        "reclamado_gold": gold_rec,
        "reclamado_obtenido": rec,
        "no_consta_ok": (rec is None) if gold_rec is None else None,
        "false_espurio": rec is False and gold_rec is None,
        "true_espurio": rec is True and gold_rec is None,
        "motivo": clasificar_motivo(pc) if abst else None,
    }


def _bloque(ms: list[dict], mc: list[dict]) -> dict:
    n = len(ms)
    ok_s, ok_c = [m["dictamen_ok"] for m in ms], [m["dictamen_ok"] for m in mc]
    b = sum(s and not c for s, c in zip(ok_s, ok_c, strict=True))
    c = sum(c and not s for s, c in zip(ok_s, ok_c, strict=True))
    out = {"n": n, "b": b, "c": c, "mcnemar_p": mcnemar_exacto(b, c)}
    for nombre, ok in (("sin", ok_s), ("con", ok_c)):
        k = sum(ok)
        out[f"acierto_{nombre}"] = k / n if n else None
        out[f"k_{nombre}"] = k
        out[f"wilson_{nombre}"] = wilson(k, n) if n else None
    if n:
        out["diff"], out["diff_ic_lo"], out["diff_ic_hi"] = diff_pareada_ic(ok_s, ok_c)
    return out


def _resumen_variante(ms: list[dict]) -> dict:
    n = len(ms)
    tasa = lambda xs: sum(xs) / len(xs) if xs else None  # noqa: E731
    nc = [m for m in ms if m["reclamado_gold"] is None]
    return {
        "n": n,
        "dictamen": tasa([m["dictamen_ok"] for m in ms]),
        "abstenciones": sum(m["abstencion"] for m in ms),
        "abstencion_correcta": sum(m["abstencion_correcta"] for m in ms),
        "abstencion_indebida": sum(m["abstencion_indebida"] for m in ms),
        "n_gold_insuficiente": sum(m["gold"] == "insuficiente" for m in ms),
        "n_gold_con_veredicto": sum(m["gold"] != "insuficiente" for m in ms),
        "cita_v1": tasa([m["cita_v1"] for m in ms if m["cita_v1"] is not None]),
        "cita_v2": tasa([m["cita_v2"] for m in ms if m["cita_v2"] is not None]),
        "n_dictamen_emitido": sum(m["cita_v1"] is not None for m in ms),
        "no_consta_n": len(nc),
        "no_consta_acierto": sum(m["no_consta_ok"] for m in nc),
        "false_espurios": sum(m["false_espurio"] for m in nc),
        "true_espurios": sum(m["true_espurio"] for m in nc),
    }


def _motivos(ms: list[dict]) -> dict:
    cnt: dict[str, dict] = {}
    for m in ms:
        if m["motivo"] is None:
            continue
        x = cnt.setdefault(m["motivo"], {"n": 0, "correctas": 0, "indebidas": 0})
        x["n"] += 1
        x["correctas" if m["abstencion_correcta"] else "indebidas"] += 1
    return cnt


def comparar(
    casos: list[dict], por_caso_sin: list[dict], por_caso_con: list[dict], por_criterio: dict
) -> dict:
    det_s, det_c = ({d["id"]: d for d in x} for x in (por_caso_sin, por_caso_con))
    ms = [metricas_caso(c, det_s[c["id"]], por_criterio) for c in casos]
    mc = [metricas_caso(c, det_c[c["id"]], por_criterio) for c in casos]
    glob = _bloque(ms, mc)
    disc = []
    for s, c in zip(ms, mc, strict=True):
        if s["dictamen_ok"] != c["dictamen_ok"]:
            disc.append(
                {
                    "id": s["id"], "gold": s["gold"], "sin": s["obtenido"], "con": c["obtenido"],
                    "direccion": "solo_con" if c["dictamen_ok"] else "solo_sin",
                }
            )  # fmt: skip
    por_veredicto = {
        v: _bloque([m for m in ms if m["gold"] == v], [m for m in mc if m["gold"] == v])
        for v in VEREDICTOS
    }
    por_estrato = {
        e: _bloque([m for m in ms if m["estrato"] == e], [m for m in mc if m["estrato"] == e])
        for e in ESTRATOS
    }
    cuentas = Counter(c["esperado"]["dictamen"] for c in casos)
    res = {
        "n": len(casos),
        "global": glob,
        "por_veredicto": por_veredicto,
        "por_estrato": por_estrato,
        "discordantes": disc,
        "variantes": {"sin": _resumen_variante(ms), "con": _resumen_variante(mc)},
        "baseline_mayoritaria": max(cuentas.values()) / len(casos),
        "clase_mayoritaria": cuentas.most_common(1)[0][0],
        "reparto_gold": dict(cuentas),
        "motivos_abstencion": {"sin": _motivos(ms), "con": _motivos(mc)},
        "no_consta": {
            "false_sin": sum(m["false_espurio"] for m in ms),
            "false_con": sum(m["false_espurio"] for m in mc),
        },
        "por_caso": {"sin": ms, "con": mc},
    }
    res["regla"] = aplicar_regla(res)
    return res


def aplicar_regla(res: dict) -> dict:
    """Regla pre-registrada, aplicada mecanicamente."""
    g, nc = res["global"], res["no_consta"]
    mejora = g["c"] > g["b"]
    p_ok = g["mcnemar_p"] < ALFA_REGLA
    false_ok = nc["false_con"] <= nc["false_sin"]
    return {
        "mejora_dictamen": mejora,
        "p_menor_010": p_ok,
        "no_aumenta_false_espurios": false_ok,
        "adoptar_con_prompt": mejora and p_ok and false_ok,
    }


def _p(x):
    return "-" if x is None else f"{x:.3f}".replace(".", ",")


def _ic(w):
    return "-" if w is None else f"[{_p(w[0])}-{_p(w[1])}]"


def a_markdown(res: dict) -> str:
    v = res["variantes"]
    o = [
        f"# Comparación pareada test3 (n={res['n']}; potencia baja, una sola ejecución por variante)",
        "",
    ]
    o += ["## Resumen por variante", "",
          "| métrica | sin-prompt-a3 | con-prompt-a3 |", "|---|---|---|"]  # fmt: skip
    filas = [
        (
            "dictamen correcto",
            lambda x: f"{_p(x['dictamen'])} ({round(x['dictamen'] * x['n'])}/{x['n']})",
        ),
        ("abstenciones (total)", lambda x: str(x["abstenciones"])),
        ("abstención correcta", lambda x: f"{x['abstencion_correcta']}/{x['n_gold_insuficiente']}"),
        (
            "abstención indebida",
            lambda x: f"{x['abstencion_indebida']}/{x['n_gold_con_veredicto']}",
        ),
        ("cita v1 (sobre emitidos)", lambda x: f"{_p(x['cita_v1'])} (n={x['n_dictamen_emitido']})"),
        ("cita v2 (sobre emitidos)", lambda x: f"{_p(x['cita_v2'])} (n={x['n_dictamen_emitido']})"),
        (
            "«no consta»: reclamado_previamente null acertado",
            lambda x: f"{x['no_consta_acierto']}/{x['no_consta_n']}",
        ),
        ("«no consta»: False espurios", lambda x: str(x["false_espurios"])),
        ("«no consta»: True espurios", lambda x: str(x["true_espurios"])),
    ]
    for nombre, f in filas:
        o.append(f"| {nombre} | {f(v['sin'])} | {f(v['con'])} |")
    g = res["global"]
    o += ["", f"Baseline mayoritario (clase `{res['clase_mayoritaria']}`): {_p(res['baseline_mayoritaria'])} "
          f"({round(res['baseline_mayoritaria'] * res['n'])}/{res['n']}). Reparto gold: {res['reparto_gold']}.", ""]  # fmt: skip
    o += ["## Pareado global sobre dictamen", "",
          f"- Discordantes: b (solo sin acierta) = {g['b']}, c (solo con acierta) = {g['c']}.",
          f"- McNemar exacto bilateral: p = {_p(g['mcnemar_p'])}.",
          f"- Diferencia pareada con − sin = {_p(g['diff'])} puntos (IC95 bootstrap percentil, "
          f"{N_BOOT} remuestreos, semilla {SEMILLA}: [{_p(g['diff_ic_lo'])}, {_p(g['diff_ic_hi'])}]).",
          f"- Acierto con Wilson 95 %: sin {_p(g['acierto_sin'])} {_ic(g['wilson_sin'])}; con {_p(g['acierto_con'])} {_ic(g['wilson_con'])}.", ""]  # fmt: skip
    for tit, bloque in (
        ("veredicto del gold", res["por_veredicto"]),
        ("estrato de reclamación previa (gold)", res["por_estrato"]),
    ):
        o += [f"## Por {tit} (n pequeño, potencia baja)", "",
              "| grupo | n | acierto sin | acierto con | b | c | McNemar p | dif. [IC95 bootstrap] |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for k, x in bloque.items():
            dif = (
                f"{_p(x['diff'])} [{_p(x['diff_ic_lo'])}, {_p(x['diff_ic_hi'])}]" if x["n"] else "-"
            )
            o.append(
                f"| {k} | {x['n']} | {_p(x['acierto_sin'])} | {_p(x['acierto_con'])} | {x['b']} | {x['c']} | {_p(x['mcnemar_p'])} | {dif} |"
            )
        o.append("")
    o += [
        "## Casos discordantes en dictamen",
        "",
        "| caso | gold | sin | con | dirección |",
        "|---|---|---|---|---|",
    ]
    o += [
        f"| {d['id']} | {d['gold']} | {d['sin']} | {d['con']} | {d['direccion']} |"
        for d in res["discordantes"]
    ] or ["| (ninguno) | | | | |"]
    o += ["", "## Motivos de abstención (categorías de docs/diagnostico-abstencion.md)", "",
          "| motivo | sin: n (correctas/indebidas) | con: n (correctas/indebidas) |", "|---|---|---|"]  # fmt: skip
    ms, mc = res["motivos_abstencion"]["sin"], res["motivos_abstencion"]["con"]
    claves = [k for k in ORDEN if k in ms or k in mc] + sorted(
        k for k in set(ms) | set(mc) if k not in ORDEN
    )
    fmt = lambda x: f"{x['n']} ({x['correctas']}/{x['indebidas']})" if x else "0"  # noqa: E731
    o += [f"| {DESCRIPCION.get(k, k)} | {fmt(ms.get(k))} | {fmt(mc.get(k))} |" for k in claves]
    r = res["regla"]
    o += ["", "## Regla pre-registrada (aplicada mecánicamente)", "",
          "Adoptar `variante-con-prompt-a3` solo si mejora el dictamen con p < 0,10 y no aumenta los False espurios en «no consta».", "",
          f"- Mejora el dictamen (c > b): {'sí' if r['mejora_dictamen'] else 'no'} (b={g['b']}, c={g['c']}).",
          f"- McNemar p < 0,10: {'sí' if r['p_menor_010'] else 'no'} (p={_p(g['mcnemar_p'])}).",
          f"- No aumenta False espurios en «no consta»: {'sí' if r['no_aumenta_false_espurios'] else 'no'} (sin={res['no_consta']['false_sin']}, con={res['no_consta']['false_con']}).",
          f"- **Resultado: {'se adopta variante-con-prompt-a3' if r['adoptar_con_prompt'] else 'queda variante-sin-prompt-a3'}.**"]  # fmt: skip
    return "\n".join(o) + "\n"


def cargar(sin: Path, con: Path) -> dict:
    casos = ev.cargar_casos(RAIZ / "data" / "casos_test3.jsonl", "test3")
    crit = yaml.safe_load((RAIZ / "data" / "criterios.yaml").read_text("utf-8"))["criterios"]
    por_criterio = {
        c["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in c["articulos_boe"]} for c in crit
    }
    pc = lambda p: json.loads(p.read_text("utf-8"))["dictamen"]["por_caso"]  # noqa: E731
    return comparar(casos, pc(sin), pc(con), por_criterio)


def main(argv=None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sin", type=Path, default=RES / "variante-sin-prompt-a3" / FICHERO)
    p.add_argument("--con", type=Path, default=RES / "variante-con-prompt-a3" / FICHERO)
    p.add_argument("--json", action="store_true")
    p.add_argument("--md", type=Path, default=None)
    args = p.parse_args(argv)
    res = cargar(args.sin, args.con)
    salida = json.dumps(res, ensure_ascii=False, indent=1) if args.json else a_markdown(res)
    if args.md:
        args.md.write_text(salida, encoding="utf-8", newline="\n")
    else:
        sys.stdout.reconfigure(encoding="utf-8")  # también con --json (consola cp1252)
        print(salida)


if __name__ == "__main__":
    main()
