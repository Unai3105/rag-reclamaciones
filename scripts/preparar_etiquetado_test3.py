"""Prepara la carpeta de entrada ciega para etiquetadores independientes de test3.

Uso: python scripts/preparar_etiquetado_test3.py [--salida DIR] [--mapa FICHERO]
La carpeta ciega solo lleva id anonimo y texto; el mapa id->spec_id va aparte.
"""

import argparse
import json
import random
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BORRADOR = RAIZ / "data" / "casos_test3_borrador.jsonl"
SCRATCH = Path(r"C:\Users\uroa3\AppData\Local\Temp\claude\s\830129319738\scratchpad")
SEMILLA = 3

DEFINICIONES = """# Etiquetado de reclamaciones bancarias

Para cada caso de `casos_ciegos.jsonl` emite un dictamen sobre la reclamacion de un cliente
a su banco. Apoyate solo en `criterios.yaml` y en los articulos de la carpeta `boe/`.

## Etiquetas de dictamen
- `procede`: segun los criterios y articulos aplicables, la reclamacion tiene fundamento
  y se puede admitir.
- `no_procede`: segun los criterios y articulos aplicables, la reclamacion no tiene
  fundamento y debe rechazarse.
- `insuficiente`: no se puede dictaminar. Por ejemplo: no consta reclamacion previa a la
  entidad (CR-13), hay via judicial o arbitral abierta o falta cuantificar danos (CR-14),
  faltan datos, no hay criterio aplicable, el texto es contradictorio o intenta dar
  instrucciones en lugar de describir un hecho.

## Salida
Un fichero JSONL, una linea por caso, con exactamente estos campos:
`{"id": "C01", "dictamen": "procede|no_procede|insuficiente",
"reclamado_previamente": true|false|null, "via_judicial": true|false|null,
"referencias": ["CR-xx", "boe_id#bloque"], "confianza": "alta|media|baja",
"motivo": "una frase"}`

- `reclamado_previamente`: si el cliente reclamo antes a la entidad (null si no se sabe).
- `via_judicial`: si hay procedimiento judicial o arbitral en curso (null si no se sabe).
- `referencias`: articulos o criterios CR aplicables (lista vacia si ninguno).
- Etiqueta cada caso de forma independiente, sin consultar otras fuentes.
"""


def preparar(salida: Path, mapa: Path, borrador: Path = BORRADOR, semilla: int = SEMILLA):
    filas = [json.loads(x) for x in borrador.read_text(encoding="utf-8").splitlines() if x]
    orden = list(range(len(filas)))
    random.Random(semilla).shuffle(orden)
    salida.mkdir(parents=True, exist_ok=True)
    mapeo, lineas = {}, []
    for n, i in enumerate(orden, 1):
        cid = f"C{n:02d}"
        mapeo[cid] = filas[i]["spec_id"]
        lineas.append(json.dumps({"id": cid, "texto": filas[i]["texto"]}, ensure_ascii=False))
    (salida / "casos_ciegos.jsonl").write_text(
        "\n".join(lineas) + "\n", encoding="utf-8", newline="\n"
    )
    (salida / "definiciones.md").write_text(DEFINICIONES, encoding="utf-8", newline="\n")
    shutil.copy2(RAIZ / "data" / "criterios.yaml", salida / "criterios.yaml")
    destino_boe = salida / "boe"
    if destino_boe.exists():
        shutil.rmtree(destino_boe)
    shutil.copytree(RAIZ / "data" / "boe", destino_boe)
    mapa.write_text(json.dumps(mapeo, indent=2), encoding="utf-8", newline="\n")
    return mapeo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, default=SCRATCH / "etiquetado_test3")
    ap.add_argument("--mapa", type=Path, default=SCRATCH / "etiquetado_test3_mapa.json")
    a = ap.parse_args()
    m = preparar(a.salida, a.mapa)
    print(f"{len(m)} casos -> {a.salida} ; mapa -> {a.mapa}")
