from reclamaciones.consulta import CONSULTA_ADMISIBILIDAD, limpiar_consulta, segmentar

TEXTO = (
    "Estimados señores:\n"
    "Me llamo Juan Pérez y el 14 de marzo de 2026 Banco Sol me cobró 35,50 € de comisión por "
    "mantenimiento sin avisarme. Pido que me devuelvan 35,50 euros.\n"
    "Atentamente,\nJuan Pérez\nDNI 12345678Z"
)


def test_quita_saludo_despedida_firma_e_identificadores_y_conserva_el_contenido():
    q = limpiar_consulta(TEXTO)
    for ruido in ("Estimados", "Atentamente", "DNI", "12345678Z"):
        assert ruido not in q, ruido
    # el contenido (cifras, fechas, entidad) se conserva
    for contenido in ("35,50", "2026", "Banco Sol", "comisión", "mantenimiento"):
        assert contenido in q, contenido


def test_saludo_en_la_misma_linea_solo_quita_el_saludo():
    q = limpiar_consulta("Buenas, quiero reclamar una comisión de 60 € que me cobraron.")
    assert q.startswith("quiero reclamar") and "comisión" in q
    q = limpiar_consulta("Hola buenas tardes. Me cobraron una comisión indebida.")
    assert q == "Me cobraron una comisión indebida."
    q = limpiar_consulta("Estimados señores, me han cargado dos veces el recibo.")
    assert q == "me han cargado dos veces el recibo."


def test_gracias_en_el_cuerpo_no_corta_la_consulta():
    t = (
        "Les escribo por una comisión.\n"
        "Gracias a ese cobro me quedé sin saldo y ahora tengo recibos devueltos.\n"
        "Pido la devolución de la comisión y de los gastos por impagado.\n"
        "Un saludo\nAna"
    )
    q = limpiar_consulta(t)
    assert "recibos devueltos" in q and "gastos por impagado" in q
    assert "Un saludo" not in q and "Ana" not in q


def test_despedida_corta_final_se_quita_aunque_sea_gracias():
    q = limpiar_consulta("Me cobraron una comisión sin servicio.\nGracias por su atención.\nLuis")
    assert q == "Me cobraron una comisión sin servicio."


def test_conserva_siglas_mayusculas_y_referencias_legales():
    t = "El IRPH y la TAE de mi hipoteca no se informaron; invoco el art. 33 ter y la Ley 16/2011."
    q = limpiar_consulta(t)
    for x in ("IRPH", "TAE", "art. 33 ter", "Ley 16/2011"):
        assert x in q, x


def test_quita_identificadores_personales_y_numeros_largos():
    t = "Mi IBAN ES9121000418450200051332 y el correo ana@mail.com, tel 600123456, DNI 12345678Z."
    q = limpiar_consulta(t)
    for x in ("ES9121000418450200051332", "ana@mail.com", "600123456", "12345678Z"):
        assert x not in q, x


def test_si_la_consulta_limpia_queda_vacia_usa_el_original():
    assert limpiar_consulta("Hola,") == "Hola,"
    assert limpiar_consulta("Estimados señores:") == "Estimados señores:"
    assert limpiar_consulta("") == ""


def test_segmentar_no_trunca_y_el_primer_segmento_cabe_en_el_limite():
    frases = [
        f"Frase número {i} con bastante contenido sobre la comisión cobrada." for i in range(30)
    ]
    segs = segmentar(" ".join(frases), max_chars=600, max_segmentos=3)
    assert 1 < len(segs) <= 3 and all(len(s) <= 600 for s in segs)
    assert "Frase número 0 " in segs[0]
    assert "Frase número 29" in segs[-1]  # el final de la reclamación no se pierde


def test_segmentar_texto_corto_devuelve_un_segmento():
    assert segmentar("Corto.", 600, 3) == ["Corto."]
    assert segmentar("", 600, 3) == [""]


def test_la_consulta_de_admisibilidad_es_fija_y_generica():
    assert "reclamación previa" in CONSULTA_ADMISIBILIDAD
    assert "plazo" in CONSULTA_ADMISIBILIDAD and "judicial" in CONSULTA_ADMISIBILIDAD
    assert not any(c.isdigit() for c in CONSULTA_ADMISIBILIDAD)


def test_estimada_entidad_sin_puntuacion_no_borra_la_frase():
    t = "Estimada entidad me han cobrado una comision de mantenimiento de 30 euros sin avisarme."
    q = limpiar_consulta(t)
    assert "comision de mantenimiento de 30 euros" in q


def test_estimados_senores_con_dos_puntos_si_es_saludo():
    assert limpiar_consulta("Estimados señores: me cobraron 30 euros.") == "me cobraron 30 euros."


def test_gracias_a_su_error_entre_las_ultimas_lineas_es_cuerpo():
    t = "Me cobraron mal.\nGracias a su error pague 40 euros de intereses.\nPido la devolucion."
    q = limpiar_consulta(t)
    assert "pague 40 euros de intereses" in q and "devolucion" in q


def test_gracias_por_o_de_antemano_y_linea_sola_son_despedida():
    for cierre in ("Gracias.", "Gracias por su atención.", "Gracias de antemano.", "Atentamente,"):
        assert limpiar_consulta(f"Me cobraron una comisión indebida.\n{cierre}\nAna") == (
            "Me cobraron una comisión indebida."
        ), cierre


def test_los_importes_largos_no_se_borran_como_referencias():
    q = limpiar_consulta("Me cargaron 150000 euros y 150000 € de más; ref 123456789.")
    assert q.count("150000") == 2 and "123456789" not in q
