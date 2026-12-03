from reclamaciones.boe import parse_texto_xml

XML = """<?xml version="1.0" encoding="utf-8"?>
<response><status><code>200</code></status><data><texto>
<bloque id="a1" tipo="precepto" titulo="Artículo 1">
  <version id_norma="N1" fecha_publicacion="20040324" fecha_vigencia="20040724">
    <p class="articulo">Artículo 1. Viejo.</p><p class="parrafo">Texto viejo.</p></version>
  <version id_norma="N2" fecha_publicacion="20100101" fecha_vigencia="20100102">
    <p class="articulo">Artículo 1. Objeto.</p><p class="parrafo">1. Texto vigente.</p>
    <p class="parrafo_2">2. Segundo apartado.</p></version>
</bloque>
<bloque id="t1" tipo="encabezado"><version id_norma="N1" fecha_vigencia="20040724">
    <p class="titulo_num">TÍTULO I</p><p class="titulo_tit">Disposiciones</p></version></bloque>
<bloque id="firma" tipo="firma"><version id_norma="N1" fecha_vigencia="20040724">
    <p class="firma_rey">REY</p></version></bloque>
</texto></data></response>"""


def test_usa_la_ultima_version_de_cada_bloque():
    blocks = parse_texto_xml(XML)
    a1 = next(b for b in blocks if b["id"] == "a1")
    assert a1["vigencia"] == "20100102"
    assert [p["text"] for p in a1["paragraphs"]] == [
        "Artículo 1. Objeto.",
        "1. Texto vigente.",
        "2. Segundo apartado.",
    ]
    assert a1["paragraphs"][0]["cls"] == "articulo"


def test_descarta_firma_y_conserva_encabezados():
    ids = [b["id"] for b in parse_texto_xml(XML)]
    assert "firma" not in ids
    assert ids == ["a1", "t1"]
