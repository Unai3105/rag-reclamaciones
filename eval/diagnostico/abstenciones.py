# ruff: noqa: E501
"""Diagnóstico de abstenciones (solo lectura): por qué se abstiene el sistema.

Lee el `por_caso` de las mediciones ya hechas (config hibrida_rerank, splits `desarrollo` y
`test`) y los casos gold; NO ejecuta el sistema ni modifica nada. Calcula, por conjunto y total:
  T1  motivo técnico de cada abstención (conteo y % sobre abstenciones);
  T2  por motivo: abstenciones correctas (gold insuficiente) vs indebidas (gold procede/no_procede),
      y dentro de las indebidas, hit@5 True/False con v1 y v2 (definiciones de evaluacion.py);
  T3  ejemplos reales de `test`: abstención indebida con hit@5 True (solo ids y campos).

Uso (PowerShell, desde la raíz del repo):
    .\\.venv\\Scripts\\python.exe eval\\diagnostico\\abstenciones.py
    .\\.venv\\Scripts\\python.exe eval\\diagnostico\\abstenciones.py --remedicion eval\\results_diagnostico

Nunca lee casos_test2 ni resultados de test2.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from reclamaciones import evaluacion as ev  # noqa: E402
from reclamaciones.admisibilidad import MOTIVOS  # noqa: E402
from reclamaciones.graph import MOTIVO_HECHOS  # noqa: E402
from reclamaciones.metrics import hit_at_k  # noqa: E402

SPLITS = ("desarrollo", "test")
CASOS = {
    "desarrollo": RAIZ / "data" / "reclamaciones_sinteticas.jsonl",
    "test": RAIZ / "data" / "casos_test.jsonl",
}
FICHERO = "{fecha}_hibrida_rerank_{split}.json"
OFICIAL = RAIZ / "eval" / "results"
FECHA_OFICIAL = "2026-12-10"
OK_DICTAMEN = "Dictamen con citas verificadas"

# Motivos técnicos (clave -> descripción), en orden de aparición en el grafo.
ORDEN = [
    "inadmision:sin_reclamacion_previa",
    "inadmision:via_judicial",
    "inadmision:datos_esenciales",
    "inyeccion",
    "evaluar_0_relevantes",
    "evaluar_json_invalido",
    "dictamen_insuficiente_modelo",
    "citas_no_verificables",
    "dictamen_json_invalido",
    "veredicto_no_valido",
    "premisa_no_respaldada",
    "llm_no_disponible",
    "reclamacion_vacia",
]
DESCRIPCION = {
    "inadmision:sin_reclamacion_previa": "admisibilidad: reclamación previa no hecha",
    "inadmision:via_judicial": "admisibilidad: vía judicial en curso",
    "inadmision:datos_esenciales": "admisibilidad: campos esenciales vacíos",
    "inyeccion": "detector de inyección",
    "evaluar_0_relevantes": "`evaluar` devolvió 0 ids relevantes",
    "evaluar_json_invalido": "`evaluar` con JSON inválido (0 relevantes)",
    "dictamen_insuficiente_modelo": "dictamen: el modelo dice `insuficiente`",
    "citas_no_verificables": "fallo de verificación literal de cita",
    "dictamen_json_invalido": "dictamen: JSON inválido",
    "veredicto_no_valido": "dictamen: veredicto no válido",
    "premisa_no_respaldada": "C2: premisa no respaldada (desactivada por defecto)",
    "llm_no_disponible": "LLM no disponible",
    "reclamacion_vacia": "reclamación vacía",
}
_MOTIVO_REGLA = {v: k for k, v in MOTIVOS.items()}
_MOTIVOS_FIJOS = {
    "El modelo considera que no hay base suficiente": "dictamen_insuficiente_modelo",
    "Las citas del modelo no se pueden verificar contra el texto recuperado": "citas_no_verificables",
    "El modelo no devolvió una respuesta válida": "dictamen_json_invalido",
    "Veredicto del modelo no válido": "veredicto_no_valido",
    MOTIVO_HECHOS: "premisa_no_respaldada",
    "LLM no disponible": "llm_no_disponible",
    "Reclamación vacía": "reclamacion_vacia",
}
_EVALUAR_0 = "Ningún fragmento recuperado es relevante para decidir"  # defecto de `abstencion`


def clasificar_motivo(c: dict) -> str | None:
    """Motivo técnico de un caso de `por_caso`, o None si no es una abstención."""
    if c["obtenido"] != "insuficiente" and c["motivo"] == OK_DICTAMEN:
        return None
    alertas = c.get("alertas", [])
    motivo = c["motivo"]
    if "posible_inyeccion" in alertas:
        return "inyeccion"
    regla = next((a.split(":", 1)[1] for a in alertas if a.startswith("inadmision:")), None)
    if regla and MOTIVOS.get(regla) == motivo:
        return f"inadmision:{regla}"
    if motivo in _MOTIVOS_FIJOS:
        return _MOTIVOS_FIJOS[motivo]
    if motivo == _EVALUAR_0:
        return (
            "evaluar_json_invalido" if "evaluacion_no_valida" in alertas else "evaluar_0_relevantes"
        )
    return f"otro: {motivo}"


def hits(caso: dict, c: dict, por_criterio: dict) -> tuple[bool | None, bool | None]:
    """(hit@5 v1, hit@5 v2) con la misma definición que evaluacion.metricas_recuperacion."""
    if not ev.relevantes(caso):
        return None, None  # sin gold de recuperación: no entra en las métricas de recuperación
    vistos: list[str] = []
    for f in c["evidencias"]:
        a = ev.articulo_de(f)
        if a not in vistos:
            vistos.append(a)
    v1 = hit_at_k([vistos], [ev.relevantes(caso)], 5) == 1.0
    v2 = ev._recuperacion_v2([vistos], [caso], por_criterio)["hit@5_v2"] == 1.0
    return v1, v2


def cargar(dir_res: Path, fecha: str, split: str) -> dict:
    return json.loads((dir_res / FICHERO.format(fecha=fecha, split=split)).read_text("utf-8"))


def analizar(dir_res: Path, fecha: str) -> dict:
    s_data = RAIZ / "data"
    crit = yaml.safe_load((s_data / "criterios.yaml").read_text("utf-8"))["criterios"]
    por_criterio = {
        x["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in x["articulos_boe"]} for x in crit
    }
    out: dict = {"fecha": fecha, "directorio": str(dir_res), "splits": {}}
    filas: list[dict] = []
    for split in SPLITS:
        res = cargar(dir_res, fecha, split)
        casos = {c["id"]: c for c in ev.cargar_casos(CASOS[split], split)}
        pc = res["dictamen"]["por_caso"]
        assert {c["id"] for c in pc} == set(casos), f"{split}: ids de por_caso != casos gold"
        m = res["dictamen"]["metricas"]
        n_abst_gold = sum(casos[c["id"]]["esperado"]["dictamen"] == "insuficiente" for c in pc)
        abst = [c for c in pc if clasificar_motivo(c)]
        corr = [c for c in abst if casos[c["id"]]["esperado"]["dictamen"] == "insuficiente"]
        indeb = [c for c in abst if casos[c["id"]]["esperado"]["dictamen"] != "insuficiente"]
        n_proc_gold = len(pc) - n_abst_gold
        out["splits"][split] = {
            "fichero": FICHERO.format(fecha=fecha, split=split),
            "commit": res["entorno"]["commit"],
            "n_casos": len(pc),
            "n_gold_insuficiente": n_abst_gold,
            "n_gold_fondo": n_proc_gold,
            "abstenciones": len(abst),
            "correctas": len(corr),
            "indebidas": len(indeb),
            "publicado": {
                "abstencion_correcta": m["abstencion_correcta"],
                "n_esperado_abstencion": m["n_esperado_abstencion"],
                "abstencion_indebida": m["abstencion_indebida"],
            },
            "recalculado": {
                "abstencion_correcta": len(corr) / n_abst_gold,
                "abstencion_indebida": len(indeb) / n_proc_gold,
            },
        }
        for c in abst:
            caso = casos[c["id"]]
            v1, v2 = hits(caso, c, por_criterio)
            filas.append(
                {
                    "split": split,
                    "id": c["id"],
                    "motivo": clasificar_motivo(c),
                    "gold": caso["esperado"]["dictamen"],
                    "correcta": caso["esperado"]["dictamen"] == "insuficiente",
                    "hit5_v1": v1,
                    "hit5_v2": v2,
                    "campos": {
                        k: v
                        for k, v in (c["campos_obtenidos"] or {}).items()
                        if v not in (None, [], "") and k != "datos_faltantes"
                    },
                    "top5": c["evidencias"],
                    "gold_articulos": sorted(ev.relevantes(caso)),
                    "motivo_texto": c["motivo"],
                }
            )
    out["abstenciones"] = filas
    return out


def tabla_motivos(filas: list[dict], etiqueta: str) -> list[dict]:
    """T1 y T2 agregados por motivo para las filas dadas."""
    por: dict[str, list[dict]] = defaultdict(list)
    for f in filas:
        por[f["motivo"]].append(f)
    claves = [k for k in ORDEN if k in por] + sorted(k for k in por if k not in ORDEN)
    total = len(filas)
    res = []
    for k in claves:
        fs = por[k]
        ind = [f for f in fs if not f["correcta"]]
        cnt = Counter((f["hit5_v1"], f["hit5_v2"]) for f in ind)
        res.append(
            {
                "conjunto": etiqueta,
                "motivo": k,
                "n": len(fs),
                "pct": len(fs) / total if total else 0.0,
                "correctas": sum(f["correcta"] for f in fs),
                "indebidas": len(ind),
                "ind_v2_true": sum(f["hit5_v2"] is True for f in ind),
                "ind_v2_false": sum(f["hit5_v2"] is False and bool(f["top5"]) for f in ind),
                "ind_v1_true": sum(f["hit5_v1"] is True for f in ind),
                "ind_v1_false": sum(f["hit5_v1"] is False and bool(f["top5"]) for f in ind),
                "ind_sin_busqueda": sum(not f["top5"] for f in ind),
                "ind_sin_gold_recup": sum(f["hit5_v1"] is None for f in ind),
                "_cnt": {str(k2): v for k2, v in cnt.items()},
            }
        )
    return res


def ejemplos_t3(filas: list[dict], n: int = 3) -> list[dict]:
    """Abstenciones indebidas de test con hit@5 v2 True; un caso por motivo distinto primero."""
    cand = sorted(
        (f for f in filas if f["split"] == "test" and not f["correcta"] and f["hit5_v2"]),
        key=lambda f: f["id"],
    )
    elegidos: list[dict] = []
    vistos: set[str] = set()
    for f in cand:
        if f["motivo"] not in vistos:
            elegidos.append(f)
            vistos.add(f["motivo"])
    elegidos += [f for f in cand if f not in elegidos]
    return elegidos[:n]


def _pc(n: int, d: int) -> str:
    return f"{n / d:.0%}" if d else "-"


def md_tabla_t1(grupos: dict[str, list[dict]]) -> str:
    out = []
    for etiqueta, filas in grupos.items():
        t = tabla_motivos(filas, etiqueta)
        out.append(f"**{etiqueta}** (abstenciones: {len(filas)})\n")
        out.append("| Motivo técnico | n | % de abstenciones |\n|---|---:|---:|")
        for r in t:
            out.append(
                f"| {DESCRIPCION.get(r['motivo'], r['motivo'])} | {r['n']} | {r['pct']:.0%} |"
            )
        out.append("")
    return "\n".join(out)


def md_tabla_t2(grupos: dict[str, list[dict]]) -> str:
    out = []
    for etiqueta, filas in grupos.items():
        t = tabla_motivos(filas, etiqueta)
        out.append(f"**{etiqueta}**\n")
        out.append(
            "| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) "
            "| Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False "
            "| Indeb. sin búsqueda (top-5 vacío) |\n"
            "|---|---:|---:|---:|---:|---:|---:|"
        )
        tot = Counter()
        for r in t:
            out.append(
                f"| {DESCRIPCION.get(r['motivo'], r['motivo'])} | {r['n']} | {r['correctas']} "
                f"| {r['indebidas']} | {r['ind_v2_true']} / {r['ind_v2_false']} "
                f"| {r['ind_v1_true']} / {r['ind_v1_false']} | {r['ind_sin_busqueda']} |"
            )
            for k in (
                "n",
                "correctas",
                "indebidas",
                "ind_v2_true",
                "ind_v2_false",
                "ind_v1_true",
                "ind_v1_false",
                "ind_sin_busqueda",
            ):
                tot[k] += r[k]
        out.append(
            f"| **Total** | **{tot['n']}** | **{tot['correctas']}** | **{tot['indebidas']}** "
            f"| **{tot['ind_v2_true']} / {tot['ind_v2_false']}** "
            f"| **{tot['ind_v1_true']} / {tot['ind_v1_false']}** "
            f"| **{tot['ind_sin_busqueda']}** |\n"
        )
    return "\n".join(out)


def md_cuadre(datos: dict) -> str:
    out = [
        "| Conjunto | Abstención correcta (del JSON) | Recalculada | Indebida (del JSON) | Recalculada | ¿Cuadra? |",
        "|---|---|---|---|---|---|",
    ]
    for split, d in datos["splits"].items():
        p, r = d["publicado"], d["recalculado"]
        ok = (
            abs(p["abstencion_correcta"] - r["abstencion_correcta"]) < 1e-9
            and abs(p["abstencion_indebida"] - r["abstencion_indebida"]) < 1e-9
        )
        out.append(
            f"| {split} | {p['abstencion_correcta']:.2f} ({d['correctas']}/{d['n_gold_insuficiente']}) "
            f"| {r['abstencion_correcta']:.3f} | {p['abstencion_indebida']:.2f} "
            f"({d['indebidas']}/{d['n_gold_fondo']}) | {r['abstencion_indebida']:.3f} "
            f"| {'sí' if ok else 'NO'} |"
        )
    return "\n".join(out)


def md_t3(filas: list[dict]) -> str:
    out = []
    for f in ejemplos_t3(filas):
        campos = ", ".join(f"{k}={v!r}" for k, v in f["campos"].items()) or "(ninguno)"
        out.append(
            f"- **{f['id']}** (gold `{f['gold']}`; hit@5 v1={f['hit5_v1']}, v2={f['hit5_v2']})\n"
            f"  - Paso 2, campos extraídos: {campos}\n"
            f"  - Top-5: {', '.join(f['top5'])}\n"
            f"  - Gold (artículos/criterios): {', '.join(f['gold_articulos'])}\n"
            f"  - Motivo exacto ({DESCRIPCION.get(f['motivo'], f['motivo'])}): «{f['motivo_texto']}»"
        )
    return "\n".join(out)


def grupos_de(datos: dict) -> dict[str, list[dict]]:
    fs = datos["abstenciones"]
    return {
        "desarrollo": [f for f in fs if f["split"] == "desarrollo"],
        "test": [f for f in fs if f["split"] == "test"],
        "total": fs,
    }


def seccion(datos: dict, titulo: str) -> str:
    g = grupos_de(datos)
    srcs = "; ".join(
        f"`{d['fichero']}` (commit `{d['commit'][:7]}`)" for d in datos["splits"].values()
    )
    return (
        f"## {titulo}\n\nFuente: {srcs} en `{datos['directorio']}`.\n\n"
        f"### Cuadre con lo publicado\n\n{md_cuadre(datos)}\n\n"
        f"### T1. Motivo técnico de cada abstención\n\n{md_tabla_t1(g)}\n"
        f"### T2. Correctas vs indebidas y hit@5 de las indebidas\n\n{md_tabla_t2(g)}\n"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fecha", default=FECHA_OFICIAL)
    ap.add_argument("--resultados", type=Path, default=OFICIAL)
    ap.add_argument("--remedicion", type=Path, default=None, help="dir con una remedición propia")
    ap.add_argument("--fecha-remedicion", default="2026-12-12")
    ap.add_argument("--md", type=Path, default=RAIZ / "docs" / "diagnostico-abstencion.md")
    ap.add_argument(
        "--json",
        type=Path,
        default=RAIZ / "eval" / "diagnostico" / "abstenciones_hibrida_rerank.json",
    )
    args = ap.parse_args(argv)

    oficial = analizar(args.resultados, args.fecha)
    rem = analizar(args.remedicion, args.fecha_remedicion) if args.remedicion else None
    g = grupos_de(oficial)
    aqui = Path(__file__).parent
    texto = {
        n: (aqui / f"abstenciones_{n}.md").read_text("utf-8")
        if (aqui / f"abstenciones_{n}.md").exists()
        else ""
        for n in ("cabecera", "conclusion")
    }
    partes = [texto["cabecera"], seccion(oficial, "Resultados (mediciones oficiales)")]
    partes.append(
        f"### T3. Tres ejemplos reales de `test` (abstención indebida con hit@5 v2 True)\n\n{md_t3(g['test'])}\n"
    )
    if rem:
        partes.append(
            seccion(rem, "Remedición con el código actual (resultado propio, no oficial)")
        )
    partes.append(texto["conclusion"])
    args.md.write_text("\n".join(partes), encoding="utf-8")
    payload = {"oficial": oficial, "remedicion": rem}
    args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"escrito {args.md} y {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
