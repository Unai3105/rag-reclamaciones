# ruff: noqa: E501
"""Compara la medición ANTES (código previo) y DESPUÉS (PASO A) del pipeline completo.

Solo lee JSON ya medidos y los casos gold de `desarrollo` y `test`; no ejecuta el sistema y
nunca lee test2. Uso (desde la raíz del repo):
    .\\.venv\\Scripts\\python.exe eval\\diagnostico\\arreglos_a.py
escribe `eval/results_arreglos_a/tablas.md` (y lo imprime).
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import abstenciones as ab  # noqa: E402
from comun import fila_ic  # noqa: E402

from reclamaciones import evaluacion as ev  # noqa: E402

FICHERO = "{fecha}_hibrida_rerank_{split}.json"


def _por_criterio() -> dict:
    crit = yaml.safe_load((RAIZ / "data" / "criterios.yaml").read_text("utf-8"))["criterios"]
    return {x["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in x["articulos_boe"]} for x in crit}


def _cargar(d: Path, fecha: str, split: str) -> dict:
    return json.loads((d / FICHERO.format(fecha=fecha, split=split)).read_text("utf-8"))


def metricas(res: dict, casos: list[dict], por_criterio: dict) -> dict:
    pc = {c["id"]: c for c in res["dictamen"]["por_caso"]}
    exp = {c["id"]: c["esperado"]["dictamen"] for c in casos}
    n = len(casos)
    ok = sum(pc[i]["obtenido"] == exp[i] for i in exp)
    gold_abst = [i for i in exp if exp[i] == "insuficiente"]
    gold_fondo = [i for i in exp if exp[i] != "insuficiente"]
    a_ok = sum(pc[i]["obtenido"] == "insuficiente" for i in gold_abst)
    a_mal = sum(pc[i]["obtenido"] == "insuficiente" for i in gold_fondo)
    v2 = ev.reanalizar_v2(casos, res["dictamen"]["por_caso"], por_criterio)
    emit = v2["n_con_dictamen_emitido"]
    return {
        "dictamen": (ok, n),
        "abst_correcta": (a_ok, len(gold_abst)),
        "abst_indebida": (a_mal, len(gold_fondo)),
        "cita_v1": (round((v2["cita_correcta"] or 0) * emit), emit),
        "cita_v2": (round((v2["cita_correcta_v2"] or 0) * emit), emit),
        "motivos": Counter(m for c in pc.values() if (m := ab.clasificar_motivo(c))),
    }


def atribuir(a: dict, d: dict) -> str:
    """Hipótesis de arreglo (no prueba: el LLM no es determinista) según el motivo antes/después."""
    ma, md = ab.clasificar_motivo(a), ab.clasificar_motivo(d)
    ca, cd = a["campos_obtenidos"] or {}, d["campos_obtenidos"] or {}
    if ma == "inadmision:sin_reclamacion_previa" and md != ma:
        return "A3 (extractor ya no pone reclamación previa=False)"
    previa = "reclamado_previamente_a_la_entidad"
    if ca.get(previa) is False and cd.get(previa) is not False:
        return "A3 (campo reclamación previa cambia de False)"
    if ca.get(previa) is not False and cd.get(previa) is False:
        return "A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar)"
    if ma == "evaluar_0_relevantes" and md != ma:
        return "A1 probable (ids con formato) o variabilidad"
    if ma == "citas_no_verificables" and md != ma:
        return "A1/A2 probable (id o cita con formato) o variabilidad"
    if md == "citas_no_verificables" and ma != md:
        return "no atribuible: variabilidad del LLM"
    return "no atribuible: variabilidad del LLM"


def tablas(antes: Path, f_antes: str, despues: Path, f_despues: str) -> str:
    pcrit = _por_criterio()
    out: list[str] = []
    casos_por = {
        "desarrollo": ev.cargar_casos(ab.CASOS["desarrollo"], "desarrollo"),
        "test": ev.cargar_casos(ab.CASOS["test"], "test"),
    }
    for split in ab.SPLITS:
        ra, rd = _cargar(antes, f_antes, split), _cargar(despues, f_despues, split)
        casos = casos_por[split]
        ma, md = metricas(ra, casos, pcrit), metricas(rd, casos, pcrit)
        out.append(f"### {split} (n={len(casos)})\n")
        out.append(
            f"ANTES: commit `{ra['entorno']['commit'][:7]}`; DESPUÉS: commit "
            f"`{rd['entorno']['commit'][:7]}` (árbol sucio: {rd['entorno']['arbol_sucio']}).\n"
        )
        out.append("| Métrica | ANTES (Wilson 95 %) | DESPUÉS (Wilson 95 %) |\n|---|---|---|")
        nombres = [
            ("dictamen", "Dictamen correcto"),
            ("abst_correcta", "Abstención correcta"),
            ("abst_indebida", "Abstención indebida"),
            ("cita_v1", "Cita correcta v1 (sobre emitidos)"),
            ("cita_v2", "Cita correcta v2 (sobre emitidos)"),
        ]
        for k, nom in nombres:
            out.append(f"| {nom} | {fila_ic(*ma[k])} | {fila_ic(*md[k])} |")
        out.append("\n| Motivo de abstención | ANTES | DESPUÉS |\n|---|---:|---:|")
        extra = sorted((set(ma["motivos"]) | set(md["motivos"])) - set(ab.ORDEN))
        for m in [*ab.ORDEN, *extra]:
            if ma["motivos"][m] or md["motivos"][m]:
                out.append(
                    f"| {ab.DESCRIPCION.get(m, m)} | {ma['motivos'][m]} | {md['motivos'][m]} |"
                )
        out.append(
            f"| **Total abstenciones** | {sum(ma['motivos'].values())} | "
            f"{sum(md['motivos'].values())} |"
        )
        pa = {c["id"]: c for c in ra["dictamen"]["por_caso"]}
        pd = {c["id"]: c for c in rd["dictamen"]["por_caso"]}
        exp = {c["id"]: c["esperado"]["dictamen"] for c in casos}
        mej = [i for i in exp if pa[i]["obtenido"] != exp[i] and pd[i]["obtenido"] == exp[i]]
        emp = [i for i in exp if pa[i]["obtenido"] == exp[i] and pd[i]["obtenido"] != exp[i]]
        cambia = [i for i in exp if pa[i]["obtenido"] != pd[i]["obtenido"]]
        out.append(
            f"\nPareado por caso: {len(mej)} pasan a correcto, {len(emp)} pasan a incorrecto, "
            f"{sum(pa[i]['obtenido'] == exp[i] == pd[i]['obtenido'] for i in exp)} correctos "
            f"en ambos, {sum(pa[i]['obtenido'] != exp[i] and pd[i]['obtenido'] != exp[i] for i in exp)} "
            f"incorrectos en ambos; {len(cambia)} cambian de veredicto emitido.\n"
        )
        filas = [
            i
            for i in exp
            if pa[i]["obtenido"] != pd[i]["obtenido"]
            or ab.clasificar_motivo(pa[i]) != ab.clasificar_motivo(pd[i])
        ]
        if filas:
            out.append(
                "| Caso | Gold | Antes | Después | Motivo antes -> después | Atribución (hipótesis) |\n"
                "|---|---|---|---|---|---|"
            )
            for i in filas:
                dirn = "mejora" if i in mej else "EMPEORA" if i in emp else "neutro"
                out.append(
                    f"| {i} | {exp[i]} | {pa[i]['obtenido']} | {pd[i]['obtenido']} ({dirn}) | "
                    f"{ab.clasificar_motivo(pa[i]) or 'emitido'} -> "
                    f"{ab.clasificar_motivo(pd[i]) or 'emitido'} | {atribuir(pa[i], pd[i])} |"
                )
        out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--antes", type=Path, default=RAIZ / "eval" / "results_diagnostico")
    ap.add_argument("--fecha-antes", default="2026-12-12")
    ap.add_argument("--despues", type=Path, default=RAIZ / "eval" / "results_arreglos_a")
    ap.add_argument("--fecha-despues", default="2026-12-13")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    txt = tablas(a.antes, a.fecha_antes, a.despues, a.fecha_despues)
    (a.out or a.despues / "tablas.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
