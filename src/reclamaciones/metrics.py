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
