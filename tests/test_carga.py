"""Carga de modelos en segundo plano: la web responde mientras tanto."""

import threading
import time

from fastapi.testclient import TestClient

from reclamaciones.api import create_app
from reclamaciones.service import Servicio
from test_api import ServicioFalso


def _esperar(c, estado):
    for _ in range(200):
        r = c.get("/salud").json()
        if r["estado"] == estado:
            return r
        time.sleep(0.01)
    raise AssertionError(f"/salud no llegó a {estado}")


def test_salud_dice_cargando_y_dictamen_espera_a_que_termine(tmp_path, monkeypatch):
    soltar = threading.Event()

    def lenta(s):
        assert soltar.wait(5)
        return ServicioFalso()

    monkeypatch.setattr(Servicio, "desde_settings", lenta)
    with TestClient(create_app(trace_path=tmp_path / "t.jsonl")) as c:
        assert c.get("/salud").json() == {"estado": "cargando"}
        assert c.get("/").status_code == 200
        assert c.post("/dictamen/stream", json={"reclamacion": "x"}).status_code == 503
        threading.Timer(0.1, soltar.set).start()
        r = c.post("/dictamen", json={"reclamacion": "x"})
        assert r.status_code == 200 and r.json()["dictamen"] == "procede"
        _esperar(c, "ok")


def test_si_la_carga_falla_salud_lo_dice_y_dictamen_responde_503(tmp_path, monkeypatch):
    def rota(s):
        raise RuntimeError("sin corpus")

    monkeypatch.setattr(Servicio, "desde_settings", rota)
    with TestClient(create_app(trace_path=tmp_path / "t.jsonl")) as c:
        _esperar(c, "error")
        r = c.get("/salud")  # el HEALTHCHECK del Dockerfile no puede darlo por sano
        assert r.status_code == 503 and r.json() == {"estado": "error"}
        assert c.post("/dictamen", json={"reclamacion": "x"}).status_code == 503


def test_dictamen_no_espera_sin_limite_a_la_carga(tmp_path, monkeypatch):
    soltar = threading.Event()

    def colgada(s):
        soltar.wait(5)
        return ServicioFalso()

    monkeypatch.setattr(Servicio, "desde_settings", colgada)
    app = create_app(trace_path=tmp_path / "t.jsonl", espera_carga_s=0.05)
    with TestClient(app) as c:
        t0 = time.perf_counter()
        r = c.post("/dictamen", json={"reclamacion": "x"})
        assert r.status_code == 503 and r.json()["detail"] == "cargando"
        assert time.perf_counter() - t0 < 2
        soltar.set()
