"""Métricas de recuperación sobre listas ordenadas de ids y conjuntos de ids relevantes."""


def hit_at_k(ranked: list[list[str]], gold: list[set[str]], k: int) -> float:
    return sum(bool(set(r[:k]) & g) for r, g in zip(ranked, gold, strict=True)) / len(ranked)


def mrr(ranked: list[list[str]], gold: list[set[str]]) -> float:
    total = 0.0
    for r, g in zip(ranked, gold, strict=True):
        total += next((1 / (i + 1) for i, x in enumerate(r) if x in g), 0.0)
    return total / len(ranked)


def recall_at_k(ranked: list[list[str]], gold: list[set[str]], k: int) -> float:
    return sum(len(set(r[:k]) & g) / len(g) for r, g in zip(ranked, gold, strict=True)) / len(
        ranked
    )


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """Intervalo de Wilson al 95 % para k aciertos de n; None si n == 0."""
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    mitad = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return max(0.0, centro - mitad), min(1.0, centro + mitad)
