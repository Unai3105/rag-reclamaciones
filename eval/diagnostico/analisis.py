# ruff: noqa: E501
"""Diagnóstico de la brecha desarrollo -> test (híbrida + reranker). Solo lectura.

Uso (desde la raíz del repo):  python eval/diagnostico/analisis.py > eval/diagnostico/resultados.md
Escribe tablas en Markdown. Lo manual (H2, H4 y la idoneidad en H5) viene de
`etiquetas_manuales.py` y es juicio de Claude sin validación humana.
"""

import re
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as c  # noqa: E402
import etiquetas_manuales as m  # noqa: E402

CASOS = c.casos()
DEV_PC = c.por_caso(c.DEV)
TEST_PC = c.por_caso(c.TEST)
CIEGO_PC = c.por_caso(c.CIEGO)
PC = {"desarrollo": DEV_PC, "ciego": CIEGO_PC, "test": TEST_PC}
_YAML = yaml.safe_load((c.RAIZ / "data" / "criterios.yaml").read_text("utf-8"))["criterios"]
CRITERIOS = {x["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in x["articulos_boe"]} for x in _YAML}
RESULTADO_CR = {x["id"]: x["resultado_si_se_cumple"] for x in _YAML}
SPLITS = ("desarrollo", "ciego", "test")


def esp(caso: dict) -> dict:
    e = caso["esperado"]
    e.setdefault("criterios", [])
    return e


def out(s: str = "") -> None:
    print(s)


def tabla(cabecera: list[str], filas: list[list]) -> None:
    out("| " + " | ".join(cabecera) + " |")
    out("|" + "---|" * len(cabecera))
    for f in filas:
        out("| " + " | ".join(str(x) for x in f) + " |")
    out()


def ok(split: str, caso: dict) -> bool:
    return PC[split][caso["id"]]["obtenido"] == esp(caso)["dictamen"]


# ---------------------------------------------------------------- H1
def h1() -> None:
    out("## H1 - Distribución de los casos\n")
    out("Dictamen esperado por split:\n")
    cl = ("procede", "no_procede", "insuficiente")
    tabla(
        ["split", "n", *cl],
        [
            [s, len(CASOS[s]), *[sum(esp(x)["dictamen"] == k for x in CASOS[s]) for k in cl]]
            for s in SPLITS
        ],
    )

    out("Acierto de dictamen por dictamen esperado (híbrida + reranker):\n")
    filas = []
    for s in SPLITS:
        f = [s]
        for k in cl:
            g = [x for x in CASOS[s] if esp(x)["dictamen"] == k]
            f.append(c.fila_ic(sum(ok(s, x) for x in g), len(g)) if g else "-")
        filas.append(f)
    tabla(["split", *cl], filas)
    out("Matriz de confusión en test (fila = esperado, columna = obtenido):\n")
    conf = Counter((esp(x)["dictamen"], TEST_PC[x["id"]]["obtenido"]) for x in CASOS["test"])
    tabla(
        ["esperado \\ obtenido", *cl],
        [[a, *[conf[(a, b)] for b in cl]] for a in cl],
    )
    out("Idem en desarrollo:\n")
    conf = Counter((esp(x)["dictamen"], DEV_PC[x["id"]]["obtenido"]) for x in CASOS["desarrollo"])
    tabla(
        ["esperado \\ obtenido", *cl],
        [[a, *[conf[(a, b)] for b in cl]] for a in cl],
    )

    # Estandarización: ¿cuánto de la brecha es composición y cuánto es acierto dentro de cada clase?
    def acc(s: str, k: str) -> float:
        g = [x for x in CASOS[s] if esp(x)["dictamen"] == k]
        return sum(ok(s, x) for x in g) / len(g)

    def peso(s: str, k: str) -> float:
        return sum(esp(x)["dictamen"] == k for x in CASOS[s]) / len(CASOS[s])

    real_dev = sum(ok("desarrollo", x) for x in CASOS["desarrollo"]) / len(CASOS["desarrollo"])
    real_test = sum(ok("test", x) for x in CASOS["test"]) / len(CASOS["test"])
    test_con_mezcla_dev = sum(peso("desarrollo", k) * acc("test", k) for k in cl)
    dev_con_mezcla_test = sum(peso("test", k) * acc("desarrollo", k) for k in cl)
    out("Estandarización (¿es la mezcla de dictámenes esperados?):\n")
    tabla(
        ["cantidad", "valor"],
        [
            ["dictamen desarrollo (real)", c.pct(real_dev)],
            ["dictamen test (real)", c.pct(real_test)],
            ["brecha real", c.pct(real_dev - real_test)],
            ["test si tuviera la mezcla de desarrollo", c.pct(test_con_mezcla_dev)],
            ["desarrollo si tuviera la mezcla de test", c.pct(dev_con_mezcla_test)],
            [
                "parte de la brecha por mezcla (media de ambos sentidos)",
                c.pct(
                    ((real_test - test_con_mezcla_dev) * -1 + (dev_con_mezcla_test - real_dev) * -1)
                    / 2
                ),
            ],
        ],
    )

    out("Tipo de caso (el esquema difiere: desarrollo = dictamen/trampa_*, test = tema):\n")
    for s in SPLITS:
        cnt = Counter(x["tipo_caso"] for x in CASOS[s])
        out(f"- {s}: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
    out()
    out("Acierto de dictamen por `tipo_caso` en test:\n")
    por_t = defaultdict(list)
    for x in CASOS["test"]:
        por_t[x["tipo_caso"]].append(ok("test", x))
    tabla(
        ["tipo_caso", "aciertos/n"],
        [[k, f"{sum(v)}/{len(v)}"] for k, v in sorted(por_t.items(), key=lambda kv: -len(kv[1]))],
    )
    out("Acierto por tipo en desarrollo (tipo_caso y tipo de `campos.tipo`):\n")
    por_t = defaultdict(list)
    for x in CASOS["desarrollo"]:
        por_t[x["tipo_caso"]].append(ok("desarrollo", x))
    tabla(
        ["tipo_caso", "aciertos/n"], [[k, f"{sum(v)}/{len(v)}"] for k, v in sorted(por_t.items())]
    )
    por_t = defaultdict(list)
    for x in CASOS["desarrollo"]:
        por_t[esp(x)["campos"].get("tipo", "-")].append(ok("desarrollo", x))
    tabla(
        ["campos.tipo", "aciertos/n"],
        [[k, f"{sum(v)}/{len(v)}"] for k, v in sorted(por_t.items(), key=lambda kv: -len(kv[1]))],
    )

    out(
        "Normas de los artículos esperados (nº de casos que esperan al menos un artículo de la norma):\n"
    )
    normas = sorted(
        {a.split("#")[0] for s in SPLITS for x in CASOS[s] for a in esp(x)["articulos"]}
    )
    tabla(
        ["norma", *SPLITS],
        [
            [
                n,
                *[
                    sum(any(a.startswith(n) for a in esp(x)["articulos"]) for x in CASOS[s])
                    for s in SPLITS
                ],
            ]
            for n in normas
        ],
    )
    out("Nº de artículos esperados por caso y casos sin artículo esperado:\n")
    tabla(
        [
            "split",
            "media art./caso",
            "casos con 0",
            "con 1",
            "con 2",
            "con 3+",
            "con criterio CR-xx",
        ],
        [
            [
                s,
                c.pct(st.mean(len(esp(x)["articulos"]) for x in CASOS[s])),
                sum(len(esp(x)["articulos"]) == 0 for x in CASOS[s]),
                sum(len(esp(x)["articulos"]) == 1 for x in CASOS[s]),
                sum(len(esp(x)["articulos"]) == 2 for x in CASOS[s]),
                sum(len(esp(x)["articulos"]) >= 3 for x in CASOS[s]),
                f"{sum(bool(esp(x)['criterios']) for x in CASOS[s])}/{len(CASOS[s])}",
            ]
            for s in SPLITS
        ],
    )

    # Longitud y ruido (heurísticas simples sobre el texto)
    num_mil = re.compile(
        r"\b\d+\s*mil\b|\b(mil|cien|doscientos|trescientos|quinientos)\s+(euros|€)", re.I
    )
    f_dmy = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")
    f_largo = re.compile(r"\b\d{1,2}\s+de\s+[a-zé]+(\s+de(l)?\s+\d{4})?\b", re.I)
    f_abrev = re.compile(
        r"\b\d{1,2}[ -](ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)[a-z]*[ -]?\d{0,4}\b", re.I
    )
    sin_tilde = re.compile(r"\b\w+(cion|sion)\b", re.I)
    dudas = re.compile(
        r"\b(creo|no s[eé]|bueno|perd[oó]n|o sea|no recuerdo|me suena|depende)\b", re.I
    )
    out("Longitud y ruido (heurísticas; % de casos con la señal):\n")
    filas = []
    for s in SPLITS:
        t = [x["texto"] for x in CASOS[s]]
        n = len(t)
        filas.append(
            [
                s,
                f"{st.mean(len(x) for x in t):.0f} (mediana {st.median(len(x) for x in t):.0f}; "
                f"{min(len(x) for x in t)}-{max(len(x) for x in t)})",
                f"{st.mean(len(x.split()) for x in t):.0f}",
                f"{100 * sum(bool(num_mil.search(x)) for x in t) / n:.0f}",
                f"{100 * sum(bool(f_dmy.search(x)) for x in t) / n:.0f}",
                f"{100 * sum(bool(f_largo.search(x)) for x in t) / n:.0f}",
                f"{100 * sum(bool(f_abrev.search(x)) for x in t) / n:.0f}",
                f"{100 * sum(bool(sin_tilde.search(x)) for x in t) / n:.0f}",
                f"{100 * sum(bool(dudas.search(x)) for x in t) / n:.0f}",
                f"{100 * sum(x[:1].islower() for x in t) / n:.0f}",
                f"{100 * sum('ficticio' in x.lower() for x in t) / n:.0f}",
                f"{100 * sum('00000000T' in x for x in t) / n:.0f}",
            ]
        )
    tabla(
        [
            "split",
            "caracteres",
            "palabras",
            "importe '40 mil'",
            "fecha dd/mm/aaaa",
            "fecha 'd de mes'",
            "fecha abreviada",
            "palabras en -cion sin tilde",
            "marcas de duda",
            "empieza en minúscula",
            "dice 'ficticio'",
            "NIF 00000000T",
        ],
        filas,
    )
    out("Acierto de dictamen por tramo de longitud (todos los splits con la misma partición):\n")
    filas = []
    for s in ("desarrollo", "test"):
        for lo, hi in ((0, 400), (400, 520), (520, 5000)):
            g = [x for x in CASOS[s] if lo <= len(x["texto"]) < hi]
            if g:
                filas.append([s, f"{lo}-{hi}", c.fila_ic(sum(ok(s, x) for x in g), len(g))])
    tabla(["split", "caracteres", "dictamen"], filas)


# ---------------------------------------------------------------- H3
def metricas_por_split() -> dict[str, dict[str, tuple[int, int]]]:
    r: dict[str, dict[str, tuple[int, int]]] = {}
    for s in ("desarrollo", "ciego", "test"):
        cs, pcs = CASOS[s], PC[s]
        d = {}
        d["dictamen"] = (sum(ok(s, x) for x in cs), len(cs))
        ab = [x for x in cs if esp(x)["dictamen"] == "insuficiente"]
        d["abstención correcta"] = (
            sum(pcs[x["id"]]["obtenido"] == "insuficiente" for x in ab),
            len(ab),
        )
        sa = [x for x in cs if esp(x)["dictamen"] != "insuficiente"]
        d["abstención indebida"] = (
            sum(pcs[x["id"]]["obtenido"] == "insuficiente" for x in sa),
            len(sa),
        )
        for nombre, f in (
            (
                "hit@5 (cualquier ancla: artículo o CR)",
                lambda x: (
                    set(esp(x)["articulos"]) | {f"CRITERIOS#{k}" for k in esp(x)["criterios"]}
                ),
            ),
            ("hit@5 solo artículos BOE", lambda x: set(esp(x)["articulos"])),
        ):
            g = [x for x in cs if f(x)]
            d[nombre] = (
                sum(
                    bool(set(c.articulos_vistos(pcs[x["id"]]["evidencias"])[:5]) & f(x)) for x in g
                ),
                len(g),
            )
        r[s] = d
    return r


def h3() -> None:
    out("## H3 - ¿Supera la brecha el azar?\n")
    out(
        "Intervalos de Wilson 95 % por split, diferencia desarrollo - test con IC de Newcombe (95 %) y p de Fisher bilateral.\n"
    )
    mm = metricas_por_split()
    filas = []
    for nombre in mm["desarrollo"]:
        kd, nd = mm["desarrollo"][nombre]
        kt, nt = mm["test"][nombre]
        d, lo, hi = c.newcombe(kd, nd, kt, nt)
        filas.append(
            [
                nombre,
                c.fila_ic(kd, nd),
                c.fila_ic(kt, nt),
                f"{c.pct(d)} [{c.pct(lo)}; {c.pct(hi)}]",
                f"{c.fisher(kd, nd, kt, nt):.3f}".replace(".", ","),
            ]
        )
    tabla(["métrica", "desarrollo", "test", "dif. [IC Newcombe]", "p Fisher"], filas)
    out("Ciegos (8 casos, medidos con el código ANTERIOR a las mejoras A-C; solo orientativo):\n")
    tabla(
        ["métrica", "ciego"],
        [[n, c.fila_ic(*v)] for n, v in mm["ciego"].items() if v[1]],
    )
    # reranker: su efecto en abstención por split
    out("Efecto del reranker en test frente a híbrida sin reranker (mismo código y datos):\n")
    filas = []
    for cfg in ("bm25", "base", "hibrida", "hibrida_rerank"):
        row = [cfg]
        for plantilla in (c.DEV, c.TEST):
            pc = c.por_caso(plantilla, cfg)
            split = "desarrollo" if plantilla == c.DEV else "test"
            cs = CASOS[split]
            dic = sum(pc[x["id"]]["obtenido"] == esp(x)["dictamen"] for x in cs)
            ab = [x for x in cs if esp(x)["dictamen"] == "insuficiente"]
            abk = sum(pc[x["id"]]["obtenido"] == "insuficiente" for x in ab)
            row += [f"{dic}/{len(cs)}", f"{abk}/{len(ab)}"]
        filas.append(row)
    tabla(["config", "dictamen dev", "abstención dev", "dictamen test", "abstención test"], filas)


# ---------------------------------------------------------------- H4
def h4() -> None:
    out("## H4 - Anclaje a criterios y sobreajuste a desarrollo\n")
    out(
        "Casos con criterio CR-xx esperado (desarrollo) y con criterio aplicable según mi lectura (test):\n"
    )
    dev = CASOS["desarrollo"]
    con = [x for x in dev if esp(x)["criterios"]]
    sin = [x for x in dev if not esp(x)["criterios"]]
    filas = [
        [
            "desarrollo con criterio esperado",
            c.fila_ic(sum(ok("desarrollo", x) for x in con), len(con)),
        ],
        [
            "desarrollo sin criterio esperado",
            c.fila_ic(sum(ok("desarrollo", x) for x in sin), len(sin)),
        ],
    ]
    for nivel in ("directo", "parcial"):
        g = [x for x in CASOS["test"] if m.H4.get(x["id"], (None, "ninguno"))[1] == nivel]
        filas.append(
            [
                f"test, criterio aplicable ({nivel}, manual)",
                c.fila_ic(sum(ok("test", x) for x in g), len(g)),
            ]
        )
    g = [x for x in CASOS["test"] if x["id"] not in m.H4]
    filas.append(
        [
            "test, ningún criterio aplicable (manual)",
            c.fila_ic(sum(ok("test", x) for x in g), len(g)),
        ]
    )
    tabla(["grupo", "dictamen"], filas)

    # Descomposición de Kitagawa: brecha = efecto de la proporción de casos con criterio + efecto de
    # los aciertos dentro de cada grupo (con criterio = esperado en desarrollo; directo/parcial en test).
    tc = [x for x in CASOS["test"] if x["id"] in m.H4]
    tn = [x for x in CASOS["test"] if x["id"] not in m.H4]
    w_d, w_t = len(con) / len(dev), len(tc) / len(CASOS["test"])
    a_d = (
        sum(ok("desarrollo", x) for x in con) / len(con),
        sum(ok("desarrollo", x) for x in sin) / len(sin),
    )
    a_t = (sum(ok("test", x) for x in tc) / len(tc), sum(ok("test", x) for x in tn) / len(tn))
    comp = ((w_d - w_t) * (a_d[0] - a_d[1]) + (w_d - w_t) * (a_t[0] - a_t[1])) / 2
    brecha = (sum(ok("desarrollo", x) for x in dev) / len(dev)) - (
        sum(ok("test", x) for x in CASOS["test"]) / 36
    )
    out(
        "Descomposición de Kitagawa de la brecha de dictamen según 'el caso tiene criterio aplicable':\n"
    )
    tabla(
        ["cantidad", "valor"],
        [
            ["proporción con criterio: desarrollo / test", f"{c.pct(w_d)} / {c.pct(w_t)}"],
            ["acierto con criterio: desarrollo / test", f"{c.pct(a_d[0])} / {c.pct(a_t[0])}"],
            ["acierto sin criterio: desarrollo / test", f"{c.pct(a_d[1])} / {c.pct(a_t[1])}"],
            ["brecha total", c.pct(brecha)],
            ["efecto composición (más casos con criterio en desarrollo)", c.pct(comp)],
            [
                "efecto dentro de grupo (peor acierto en test a igual tipo de caso)",
                c.pct(brecha - comp),
            ],
        ],
    )

    out("Lo que ve el sistema: ¿qué CR cita y es el aplicable?\n")
    filas = []
    for s in ("desarrollo", "test"):
        emit = [x for x in CASOS[s] if PC[s][x["id"]]["citas"]]
        conCR = [x for x in emit if any(k.startswith("CR-") for k in PC[s][x["id"]]["citas"])]
        if s == "desarrollo":
            bien = [
                x
                for x in conCR
                if {k for k in PC[s][x["id"]]["citas"] if k.startswith("CR-")}
                & set(esp(x)["criterios"])
            ]
        else:
            bien = [x for x in conCR if m.H4.get(x["id"], ("", ""))[0] in PC[s][x["id"]]["citas"]]
        filas.append([s, len(emit), len(conCR), len(bien)])
    tabla(
        [
            "split",
            "casos con alguna cita",
            "citan algún CR-xx",
            "el CR citado es el esperado/aplicable",
        ],
        filas,
    )

    out(
        "Presencia de CR-13/CR-14 (admisibilidad) en el top-5 (efecto de la consulta fija de admisibilidad):\n"
    )
    filas = []
    for s in ("desarrollo", "test"):
        cs = CASOS[s]
        ev = {x["id"]: PC[s][x["id"]]["evidencias"] for x in cs}
        adm = [x for x in cs if any(e in ("CR-13", "CR-14") for e in ev[x["id"]])]
        aplic = [
            x
            for x in cs
            if any(
                k in ("CR-13", "CR-14")
                for k in (esp(x)["criterios"] or [m.H4.get(x["id"], ("",))[0]])
            )
        ]
        filas.append([s, f"{len(adm)}/{len(cs)}", len(aplic), sum(1 for x in adm if x in aplic)])
    tabla(
        ["split", "top-5 incluye CR-13 o CR-14", "casos donde CR-13 o CR-14 es aplicable", "ambos"],
        filas,
    )
    out(
        "CR-13/CR-14 citado como base del dictamen en test: "
        + ", ".join(
            x["id"] for x in CASOS["test"] if {"CR-13", "CR-14"} & set(TEST_PC[x["id"]]["citas"])
        )
        + "\n"
    )

    out(
        "El texto de cada CR termina en «Consecuencia orientativa para la reclamación: <veredicto>». "
        "¿El veredicto emitido es esa consecuencia del primer CR citado?\n"
    )
    filas = []
    for s_ in ("desarrollo", "test"):
        g = [x for x in CASOS[s_] if any(k.startswith("CR-") for k in PC[s_][x["id"]]["citas"])]
        sigue = [
            x
            for x in g
            if PC[s_][x["id"]]["obtenido"]
            == RESULTADO_CR[next(k for k in PC[s_][x["id"]]["citas"] if k.startswith("CR-"))]
        ]
        acc_sigue = sum(ok(s_, x) for x in sigue)
        filas.append(
            [
                s_,
                len(g),
                len(sigue),
                f"{acc_sigue}/{len(sigue)}",
                Counter(PC[s_][x["id"]]["obtenido"] for x in CASOS[s_])["procede"],
            ]
        )
    tabla(
        [
            "split",
            "casos que citan un CR",
            "veredicto = consecuencia del CR",
            "de ellos, correctos",
            "veredictos `procede` totales",
        ],
        filas,
    )

    out("hit@5 con y sin criterios como ancla (de las evidencias del grafo):\n")
    mm = metricas_por_split()
    tabla(
        ["métrica", "desarrollo", "test"],
        [
            [k, c.fila_ic(*mm["desarrollo"][k]), c.fila_ic(*mm["test"][k])]
            for k in ("hit@5 (cualquier ancla: artículo o CR)", "hit@5 solo artículos BOE")
        ],
    )
    out(
        "Casos de desarrollo que NO pasarían a un ancla solo-artículo (sin artículo esperado): "
        f"{sum(not esp(x)['articulos'] for x in CASOS['desarrollo'])}/{len(CASOS['desarrollo'])}\n"
    )


# ---------------------------------------------------------------- H5
def h5() -> None:
    out("## H5 - Citas emitidas frente al artículo esperado (test)\n")
    emit = [x for x in CASOS["test"] if TEST_PC[x["id"]]["citas"]]
    out(
        f"Casos con dictamen y citas verificadas: {len(emit)}. El grafo solo emite citas cuya cita literal "
        "está en el texto recuperado (`verificar_citas`), de modo que todas están verificadas literalmente.\n"
    )
    n_estricto = n_mapa = n_cr = 0
    filas = []
    for x in emit:
        e = set(esp(x)["articulos"])
        citas = TEST_PC[x["id"]]["citas"]
        arts = [c.articulo_de(k) for k in citas]
        estricto = bool(arts) and all(a in e for a in arts)
        # indulgente: un CR cuenta si alguno de sus artículos BOE es un artículo esperado
        mapeado = set()
        for k in citas:
            mapeado |= CRITERIOS.get(k, set()) if k.startswith("CR-") else {c.articulo_de(k)}
        indulgente = bool(mapeado & e)
        n_estricto += estricto
        n_mapa += indulgente
        n_cr += any(k.startswith("CR-") for k in citas)
        filas.append(
            [
                x["id"],
                esp(x)["dictamen"],
                TEST_PC[x["id"]]["obtenido"],
                ", ".join(citas),
                ", ".join(sorted(e)) or "-",
                "sí" if estricto else "no",
                "sí" if indulgente else "no",
                m.H5[x["id"]],
            ]
        )
    tabla(
        [
            "caso",
            "esperado",
            "obtenido",
            "citas",
            "artículos esperados",
            "= esperado (métrica)",
            "= esperado vía CR->BOE",
            "cita razonable (manual)",
        ],
        filas,
    )
    cnt = Counter(m.H5[x["id"]] for x in emit)
    tabla(
        ["indicador", "casos"],
        [
            ["con citas (verificadas literalmente)", len(emit)],
            ["cita correcta según la métrica (todas las citas dentro del esperado)", n_estricto],
            ["con alguna cita a un CR-xx (la métrica nunca puede darle por buena)", n_cr],
            [
                "coincide con un esperado si traducimos CR -> sus artículos BOE (alguna cita)",
                n_mapa,
            ],
            ["razonable (manual): idónea", cnt["idonea"]],
            ["razonable (manual): parcial", cnt["parcial"]],
            ["razonable (manual): no", cnt["no"]],
            ["verificadas pero distintas del esperado (métrica)", len(emit) - n_estricto],
            [
                "... de ellas razonables o parciales (manual)",
                sum(m.H5[x["id"]] != "no" for x in emit) - n_estricto + 0,
            ],
        ],
    )
    # en desarrollo
    dev = [x for x in CASOS["desarrollo"] if DEV_PC[x["id"]]["citas"]]
    ncr = sum(any(k.startswith("CR-") for k in DEV_PC[x["id"]]["citas"]) for x in dev)
    out(
        f"Desarrollo: {len(dev)} casos con citas, {ncr} citan algún CR-xx. La métrica de desarrollo "
        "acepta cualquier artículo que referencie el criterio esperado (`permitidos`); la de test, no, "
        "porque `criterios` es [] y los CR-xx se resuelven a `CRITERIOS#CR-xx`.\n"
    )


# ---------------------------------------------------------------- H2
def h2() -> None:
    out("## H2 - Fallos de dictamen en test (clasificación manual, sin validación humana)\n")
    fallos = [x for x in CASOS["test"] if not ok("test", x)]
    assert {x["id"] for x in fallos} == set(m.H2), (
        "las etiquetas manuales no cubren los fallos actuales"
    )
    filas = []
    for x in fallos:
        cat, etapa, nota = m.H2[x["id"]]
        pc = TEST_PC[x["id"]]
        vistos = set(c.articulos_vistos(pc["evidencias"]))
        e = set(esp(x)["articulos"])
        en_top5 = "sí" if (e & vistos) else ("n/a" if not e else "no")
        via_cr = sorted(
            k
            for k in (v.split("#")[-1] for v in vistos if v.startswith("CRITERIOS#"))
            if CRITERIOS.get(k, set()) & e
        )
        filas.append(
            [
                x["id"],
                esp(x)["dictamen"],
                pc["obtenido"],
                ", ".join(pc["citas"]) or "-",
                en_top5,
                ", ".join(via_cr) or "-",
                cat,
                etapa,
                nota,
            ]
        )
    tabla(
        [
            "caso",
            "esperado",
            "obtenido",
            "citas",
            "artículo esperado en top-5 (auto)",
            "CR del top-5 que referencia el esperado (auto)",
            "cat.",
            "etapa",
            "nota",
        ],
        filas,
    )
    cnt = Counter(v[0] for v in m.H2.values())
    et = Counter(v[1] for v in m.H2.values() if v[0] == "FS")
    tabla(
        ["categoría", "casos"],
        [
            ["fallo del sistema (FS)", cnt["FS"]],
            ["etiqueta dudosa (ED)", cnt["ED"]],
            ["ambiguo (AMB)", cnt["AMB"]],
        ],
    )
    tabla(["etapa del fallo (solo FS)", "casos"], [[k, v] for k, v in et.most_common()])
    out(
        "Dictamen de test si los casos ED/AMB se excluyeran: "
        f"{36 - len(fallos) + 0}/{36 - cnt['ED'] - cnt['AMB']} (los aciertos no cambian); "
        f"si todos contaran como acierto: {36 - len(fallos) + cnt['ED'] + cnt['AMB']}/36.\n"
    )


def main() -> None:
    out("# Resultados del diagnóstico (generado por eval/diagnostico/analisis.py)\n")
    out(
        "Híbrida + reranker. Desarrollo = 2026-12-07 (26 casos); test = 2026-12-08 (36); "
        "ciegos = 2026-12-05 (8, código anterior a las mejoras).\n"
    )
    h1()
    h3()
    h4()
    h5()
    h2()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
