from reclamaciones.consulta import CONSULTA_ADMISIBILIDAD, limpiar_consulta

TEXTO = (
    "Estimados señores:\n"
    "Me llamo Juan Pérez y el 14 de marzo de 2026 Banco Sol me cobró 35,50 € de comisión por "
    "mantenimiento sin avisarme. Pido que me devuelvan 35,50 euros.\n"
    "Atentamente,\nJuan Pérez\nDNI 12345678Z"
)


def test_quita_saludo_firma_cifras_y_entidad():
    q = limpiar_consulta(TEXTO, entidad="Banco Sol")
    for ruido in ("Estimados", "Atentamente", "DNI", "35", "Banco Sol", "2026", "12345678Z"):
        assert ruido not in q, ruido
    assert "comisión" in q and "mantenimiento" in q


def test_quita_nombres_propios_en_mitad_de_frase_y_conserva_la_primera_palabra():
    q = limpiar_consulta("Mi hermano Carlos Ruiz recibió un cargo indebido en Valencia.")
    assert "Carlos" not in q and "Ruiz" not in q and "Valencia" not in q
    assert q.startswith("Mi") and "cargo indebido" in q


def test_texto_vacio_o_solo_ruido_no_rompe():
    assert limpiar_consulta("") == ""
    assert limpiar_consulta("Un saludo,\nAna") == ""


def test_la_consulta_de_admisibilidad_es_fija_y_generica():
    assert "reclamación previa" in CONSULTA_ADMISIBILIDAD
    assert "plazo" in CONSULTA_ADMISIBILIDAD and "judicial" in CONSULTA_ADMISIBILIDAD
    assert not any(c.isdigit() for c in CONSULTA_ADMISIBILIDAD)
