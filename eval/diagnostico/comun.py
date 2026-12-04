# ruff: noqa: E501
"""Utilidades comunes del diagnóstico de la brecha desarrollo -> test (solo lectura, sin LLM).

Lee data/*.jsonl, data/criterios.yaml y los JSON de eval/results. No modifica nada del sistema.
Estadística con la biblioteca estándar (Wilson, Newcombe, Fisher), sin dependencias nuevas.
"""

import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RES = RAIZ / "eval" / "results"
DEV = "2026-12-07_{cfg}_desarrollo.json"
TEST = "2026-12-08_{cfg}_test.json"
CIEGO = "2026-12-05_{cfg}_ciego.json"  # medido con el código anterior a las mejoras A-C


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]


def casos() -> dict[str, list[dict]]:
    sint = jsonl(RAIZ / "data" / "reclamaciones_sinteticas.jsonl")
    test = jsonl(RAIZ / "data" / "casos_test.jsonl")
    return {
        "desarrollo": [c for c in sint if c["split"] == "desarrollo"],
        "ciego": [c for c in sint if c["split"] == "ciego"],
        "test": test,
    }


def resultado(plantilla: str, cfg: str = "hibrida_rerank") -> dict:
    return json.loads((RES / plantilla.format(cfg=cfg)).read_text("utf-8"))


def por_caso(plantilla: str, cfg: str = "hibrida_rerank") -> dict[str, dict]:
    return {c["id"]: c for c in resultado(plantilla, cfg)["dictamen"]["por_caso"]}


def articulo_de(fragment_id: str) -> str:
    """Igual que reclamaciones.evaluacion.articulo_de: `boe_id#bloque` o `CRITERIOS#CR-xx`."""
    if "#" not in fragment_id:
        return f"CRITERIOS#{fragment_id}"
    boe, _, resto = fragment_id.partition("#")
    return f"{boe}#{resto.split('.')[0]}"


def articulos_vistos(evidencias: list[str]) -> list[str]:
    vistos: list[str] = []
    for e in evidencias:
        a = articulo_de(e)
        if a not in vistos:
            vistos.append(a)
    return vistos


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    mitad = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centro - mitad), min(1.0, centro + mitad)


def newcombe(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float, float]:
    """IC 95 % (Newcombe, método 10, basado en Wilson) de p1 - p2 con muestras independientes."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return (
        d,
        d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2),
        d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2),
    )


def fisher(k1: int, n1: int, k2: int, n2: int) -> float:
    """p bilateral exacta de Fisher (suma de tablas con probabilidad <= la observada)."""
    total_k, total_n = k1 + k2, n1 + n2

    def prob(a: int) -> float:
        return math.comb(n1, a) * math.comb(n2, total_k - a) / math.comb(total_n, total_k)

    obs = prob(k1)
    lo, hi = max(0, total_k - n2), min(n1, total_k)
    return min(1.0, sum(prob(a) for a in range(lo, hi + 1) if prob(a) <= obs * (1 + 1e-9)))


def pct(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


def fila_ic(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{pct(k / n)} [{pct(lo)}-{pct(hi)}] ({k}/{n})"
