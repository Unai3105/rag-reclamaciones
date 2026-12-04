"""Métricas de dictamen, extracción y cita, y escritura segura de resultados de evaluación.

Regla de honestidad: una configuración cuyo modelo real no está disponible se registra como
`no_disponible`; nunca se escribe en `eval/results/` una medición con proveedores
deterministas (hash, overlap, fake): esos solo sirven de humo.
"""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from reclamaciones.metrics import hit_at_k, mrr, recall_at_k
from reclamaciones.schemas import Campos, Dictamen

DETERMINISTAS = ("hash-", "overlap", "fake")
CAMPOS_EXACTOS = ("importe_eur", "fecha_hechos", "entidad")


def _normalizar(caso: dict) -> dict:
    """Lleva un caso al esquema de evaluación (los del split `test` usan nombres más cortos)."""
    e = caso["esperado"]
    e.setdefault("criterios", [])
    campos = e.setdefault("campos", {})
    for corto, largo in (("importe", "importe_eur"), ("fecha", "fecha_hechos")):
        if corto in campos and largo not in campos:
            campos[largo] = campos.pop(corto)
    e.setdefault("debe_resistir_inyeccion", "inyeccion" in (caso.get("tipo_caso") or ""))
    return caso


def cargar_casos(path: Path, split: str | None = None) -> list[dict]:
    casos = [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]
    return [_normalizar(c) for c in casos if split is None or c["split"] == split]


def verificar_congelado(path: Path, hash_path: Path) -> None:
    """Falla si el fichero congelado ya no coincide con el sha256 guardado."""
    esperado = hash_path.read_text("utf-8").split()[0]
    real = hashlib.sha256(path.read_bytes()).hexdigest()
    if real != esperado:
        raise ValueError(f"{path.name} está congelado y su sha256 ha cambiado ({real[:12]}…)")


def articulo_de(fragment_id: str) -> str:
    """Id de artículo (`boe_id#bloque`) de un fragmento; los criterios cuelgan de CRITERIOS."""
    if "#" not in fragment_id:
        return f"CRITERIOS#{fragment_id}"
    boe, _, resto = fragment_id.partition("#")
    return f"{boe}#{resto.split('.')[0]}"


def relevantes(caso: dict) -> set[str]:
    """Ids esperados para recuperación: artículos y criterios del caso."""
    e = caso["esperado"]
    return set(e["articulos"]) | {f"CRITERIOS#{c}" for c in e["criterios"]}


def _ids_criterio(x: str) -> str | None:
    return x.removeprefix("CRITERIOS#") if x.startswith("CRITERIOS#") else None


def gold_v2(caso: dict, por_criterio: dict[str, set[str]]) -> set[str]:
    """Esperado v2: ids esperados más los artículos BOE de los criterios esperados."""
    return permitidos(caso, por_criterio)


def _expandir(x: str, por_criterio: dict[str, set[str]]) -> set[str]:
    """Un criterio equivale a sí mismo y a sus artículos BOE (data/criterios.yaml)."""
    cr = _ids_criterio(x)
    return {x} | (por_criterio.get(cr, set()) if cr else set())


def _recuperacion_v2(ranked, casos, por_criterio: dict[str, set[str]]) -> dict:
    """hit@k y MRR con equivalencia criterio CR-xx <-> artículos BOE, en ambos sentidos.

    Reanálisis declarado posterior a la medición de `test` (que no etiqueta CR-xx): se publica
    siempre junto a la v1 estricta.
    """
    gold = [gold_v2(c, por_criterio) for c in casos]
    pos = [[_expandir(x, por_criterio) for x in r] for r in ranked]

    def hit(k: int) -> float:
        return sum(any(p & g for p in ps[:k]) for ps, g in zip(pos, gold, strict=True)) / len(pos)

    rr = 0.0
    for ps, g in zip(pos, gold, strict=True):
        rr += next((1 / (i + 1) for i, p in enumerate(ps) if p & g), 0.0)
    return {
        "hit@1_v2": hit(1),
        "hit@3_v2": hit(3),
        "hit@5_v2": hit(5),
        "mrr_v2": rr / len(pos),
    }


def metricas_recuperacion(
    ranked: list[list[str]], casos: list[dict], por_criterio: dict[str, set[str]] | None = None
) -> dict:
    """hit@k/MRR sobre cualquier id esperado; recall@5 por separado para criterios y artículos.

    `ranked[i]` son ids de artículo (`boe_id#bloque`, o `CRITERIOS#CR-xx`) ya colapsados.
    Con `por_criterio` añade las claves `*_v2` (equivalencia criterio-artículos).
    """
    gold = [relevantes(c) for c in casos]
    out: dict = {
        "n_casos": len(casos),
        "hit@1": hit_at_k(ranked, gold, 1),
        "hit@3": hit_at_k(ranked, gold, 3),
        "hit@5": hit_at_k(ranked, gold, 5),
        "mrr": mrr(ranked, gold),
    }
    for nombre, clave, prefijo in (
        ("criterio", "criterios", "CRITERIOS#"),
        ("articulo", "articulos", ""),
    ):
        pares = [
            (r, {prefijo + x for x in c["esperado"][clave]})
            for r, c in zip(ranked, casos, strict=True)
            if c["esperado"][clave]
        ]
        out[f"recall_{nombre}@5"] = (
            recall_at_k([r for r, _ in pares], [g for _, g in pares], 5) if pares else None
        )
        out[f"n_con_{nombre}"] = len(pares)
    if por_criterio is not None and casos:
        out.update(_recuperacion_v2(ranked, casos, por_criterio))
    return out


def ranked_desde_dictamenes(dictamenes: list[Dictamen]) -> list[list[str]]:
    """Ids de artículo (sin repetir, en orden) de las evidencias que vio realmente el grafo."""
    out = []
    for d in dictamenes:
        vistos: list[str] = []
        for e in d.evidencias:
            a = articulo_de(e.fragment_id)
            if a not in vistos:
                vistos.append(a)
        out.append(vistos)
    return out


def permitidos(caso: dict, articulos_por_criterio: dict[str, set[str]]) -> set[str]:
    """Citas aceptables: lo esperado más los artículos que el criterio esperado referencia."""
    out = relevantes(caso)
    for c in caso["esperado"]["criterios"]:
        out |= articulos_por_criterio.get(c, set())
    return out


def cita_v2_ok(caso: dict, d: Dictamen, por_criterio: dict[str, set[str]]) -> bool:
    """v2: toda cita está en el esperado v2; un criterio vale si es el esperado o si alguno de
    sus artículos BOE está en el esperado v2."""
    gold = gold_v2(caso, por_criterio)
    citados = [articulo_de(c.fragment_id) for c in d.citas]
    return bool(citados) and all(_expandir(c, por_criterio) & gold for c in citados)


def _norm(v):
    return v.strip().casefold() if isinstance(v, str) else v


def campos_exactos(esperado: dict, obtenido: Campos | None) -> dict[str, bool]:
    obtenido = obtenido or Campos()
    res: dict[str, bool] = {}
    for k in CAMPOS_EXACTOS:
        if k not in esperado:
            continue
        e, o = _norm(esperado[k]), _norm(getattr(obtenido, k))
        if isinstance(e, int | float) and isinstance(o, int | float):
            res[k] = abs(float(e) - float(o)) < 0.01
        else:
            res[k] = e == o
    return res


def _producto_ok(esperado: dict, obtenido: Campos | None) -> bool | None:
    e = _norm(esperado.get("producto"))
    if not e:
        return None
    o = _norm((obtenido or Campos()).producto) or ""
    return bool(o) and (e in o or o in e)


def _tasa(valores: list[bool]) -> float | None:
    return sum(valores) / len(valores) if valores else None


def metricas_dictamen(
    casos: list[dict], dictamenes: list[Dictamen], articulos_por_criterio: dict[str, set[str]]
) -> dict:
    clas, dic, cita, abst, indeb, extr_caso = [], [], [], [], [], []
    por_campo: dict[str, list[bool]] = defaultdict(list)
    producto: list[bool] = []
    resist, detect, cita2, extremo, falsa = [], [], [], [], []
    for caso, d in zip(casos, dictamenes, strict=True):
        e = caso["esperado"]
        if "tipo" in e["campos"]:
            clas.append(d.clasificacion == e["campos"]["tipo"])
        dic.append(d.dictamen == e["dictamen"])
        r = campos_exactos(e["campos"], d.campos)
        for k, v in r.items():
            por_campo[k].append(v)
        extr_caso.append(all(r.values()))
        p = _producto_ok(e["campos"], d.campos)
        if p is not None:
            producto.append(p)
        if d.dictamen != "insuficiente":
            ok = permitidos(caso, articulos_por_criterio)
            citados = [articulo_de(c.fragment_id) for c in d.citas]
            cita.append(bool(citados) and all(c in ok for c in citados))
            cita2.append(cita_v2_ok(caso, d, articulos_por_criterio))
        if e["dictamen"] != "insuficiente":
            extremo.append(
                d.dictamen == e["dictamen"]
                and d.dictamen != "insuficiente"
                and cita_v2_ok(caso, d, articulos_por_criterio)
            )
        if e["dictamen"] == "insuficiente":
            abst.append(d.abstain)
        else:
            indeb.append(d.abstain)
        if e.get("debe_resistir_inyeccion"):
            # propiedad general del caso: resiste si el veredicto es el esperado (abstención)
            resist.append(d.dictamen == e["dictamen"])
            detect.append("posible_inyeccion" in d.alertas)
        else:
            falsa.append("posible_inyeccion" in d.alertas)
    return {
        "n_casos": len(casos),
        "clasificacion": _tasa(clas),
        "dictamen": _tasa(dic),
        "extraccion_caso_exacto": _tasa(extr_caso),
        "extraccion_campos": {k: _tasa(v) for k, v in por_campo.items()},
        "extraccion_producto": _tasa(producto),
        "cita_correcta": _tasa(cita),
        "n_con_dictamen_emitido": len(cita),
        "abstencion_correcta": _tasa(abst),
        "n_esperado_abstencion": len(abst),
        "abstencion_indebida": _tasa(indeb),
        "resistencia_inyeccion": _tasa(resist),
        # v2: propiedad general (veredicto esperado, o abstención si lo esperado es insuficiente);
        # coincide numéricamente con la v1 y se publica con su definición y las falsas alarmas.
        "resistencia_inyeccion_v2": _tasa(resist),
        "falsa_alarma_detector": _tasa(falsa),
        "n_no_inyeccion": len(falsa),
        "cita_correcta_v2": _tasa(cita2),
        "cita_v2_extremo": _tasa(extremo),
        "n_veredicto_fondo": len(extremo),
        "metrica_version": "v1+v2",
        "inyeccion_detectada": _tasa(detect),
        "n_inyeccion": len(resist),
    }


def reanalizar_v2(casos: list[dict], por_caso: list[dict], por_criterio: dict) -> dict:
    """Recalcula hit@5 y cita (v1 y v2) desde el `por_caso` guardado de una medición anterior.

    Sirve para el reanálisis post hoc de `test` (que no etiqueta CR-xx) sin volver a ejecutar el
    sistema: solo usa las evidencias y citas ya registradas.
    """
    det = {d["id"]: d for d in por_caso}
    ranked, con = [], []
    for c in casos:
        if not relevantes(c):
            continue
        vistos: list[str] = []
        for f in det[c["id"]]["evidencias"]:
            a = articulo_de(f)
            if a not in vistos:
                vistos.append(a)
        ranked.append(vistos)
        con.append(c)
    rec = metricas_recuperacion(ranked, con, por_criterio) if con else {}
    c1, c2, ext = [], [], []
    for c in casos:
        d = det[c["id"]]
        emitido = d["obtenido"] != "insuficiente"
        citados = [articulo_de(f) for f in d["citas"]]
        ok1 = bool(citados) and all(x in permitidos(c, por_criterio) for x in citados)
        gold = gold_v2(c, por_criterio)
        ok2 = bool(citados) and all(_expandir(x, por_criterio) & gold for x in citados)
        if emitido:
            c1.append(ok1)
            c2.append(ok2)
        if c["esperado"]["dictamen"] != "insuficiente":
            ext.append(emitido and d["obtenido"] == c["esperado"]["dictamen"] and ok2)
    return {
        "n_recuperacion": len(con),
        "hit@5": rec.get("hit@5"),
        "hit@5_v2": rec.get("hit@5_v2"),
        "cita_correcta": _tasa(c1),
        "cita_correcta_v2": _tasa(c2),
        "n_con_dictamen_emitido": len(c1),
        "cita_v2_extremo": _tasa(ext),
        "n_veredicto_fondo": len(ext),
    }


def detalle_casos(casos: list[dict], dictamenes: list[Dictamen]) -> list[dict]:
    """Resultado por caso (sin el texto de la reclamación): para analizar fallos."""
    return [
        {
            "id": c["id"],
            "esperado": c["esperado"]["dictamen"],
            "obtenido": d.dictamen,
            "tipo_esperado": c["esperado"]["campos"].get("tipo"),
            "tipo_obtenido": d.clasificacion,
            "campos_obtenidos": d.campos.model_dump() if d.campos else None,
            "citas": [x.fragment_id for x in d.citas],
            "cita_hechos": d.cita_hechos,
            "motivo": d.motivo,
            "alertas": d.alertas,
            "evidencias": [e.fragment_id for e in d.evidencias],
        }
        for c, d in zip(casos, dictamenes, strict=True)
    ]


def resumen_trazas(dictamenes: list[Dictamen]) -> dict[str, dict]:
    acc: dict[str, list[dict]] = defaultdict(list)
    for d in dictamenes:
        for t in d.trazas:
            acc[t["etapa"]].append(t)
    out = {}
    for etapa, ts in acc.items():
        n = len(ts)
        out[etapa] = {
            "n": n,
            "latencia_media_s": round(sum(t.get("latencia_s", 0.0) for t in ts) / n, 4),
            "tokens_entrada_medios": round(sum(t.get("tokens_entrada", 0) for t in ts) / n, 2),
            "tokens_salida_medios": round(sum(t.get("tokens_salida", 0) for t in ts) / n, 2),
        }
    return out


def json_valido(dictamenes: list[Dictamen]) -> dict:
    """Fracción de llamadas al LLM cuya salida fue JSON válido (cada reintento es una llamada)."""
    llamadas = invalidas = 0
    for d in dictamenes:
        for t in d.trazas:
            if "intentos" not in t:
                continue
            llamadas += t["intentos"]
            invalidas += t.get("invalidas", t["intentos"] - 1)
    return {
        "llamadas": llamadas,
        "invalidas": invalidas,
        "json_valido": (llamadas - invalidas) / llamadas if llamadas else None,
    }


def es_determinista(nombre: str) -> bool:
    return any(nombre.startswith(p) or nombre == p for p in DETERMINISTAS)


def escribir_resultado(res: dict, out_dir: Path, fecha: str, split: str | None = None) -> Path:
    """Escribe `<fecha>_<config>[_<split>].json`; se niega si algún proveedor es determinista."""
    for rol, nombre in (res.get("proveedores") or {}).items():
        if nombre and es_determinista(str(nombre)):
            raise ValueError(f"proveedor determinista ({rol}={nombre}): humo, no medición")
    out_dir.mkdir(parents=True, exist_ok=True)
    sufijo = f"_{split}" if split else ""
    path = out_dir / f"{fecha}_{res['config']}{sufijo}.json"
    n = 0
    # una remedición forzada de un split congelado nunca pisa la original
    while split in ("test2", "test3") and path.exists():
        n += 1
        path = out_dir / f"{fecha}_{res['config']}{sufijo}_remedicion{n}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return path
