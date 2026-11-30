"""Tests de la ingesta de datos (sin conexión real) y del ciclo de producción."""

import numpy as np
import pandas as pd
import pytest

from monetaria import datos as D
from monetaria import produccion as P
from monetaria.config import cargar_config

cfg = cargar_config()

# Fragmento con el mismo formato que devuelve la API del ECB Data Portal (format=csvdata)
CSV_ECB = """KEY,FREQ,REF_AREA,ADJUSTMENT,BS_REP_SECTOR,BS_ITEM,MATURITY_ORIG,DATA_TYPE,COUNT_AREA,BS_COUNT_SECTOR,CURRENCY_TRANS,BS_SUFFIX,TIME_PERIOD,OBS_VALUE,OBS_STATUS,OBS_CONF
BSI.M.U2.Y.V.M10.X.1.U2.2300.Z01.E,M,U2,Y,V,M10,X,1,U2,2300,Z01,E,2024-08,10180000.5,A,F
BSI.M.U2.Y.V.M10.X.1.U2.2300.Z01.E,M,U2,Y,V,M10,X,1,U2,2300,Z01,E,2024-09,10200000.0,A,F
"""


class _Respuesta:
    text = CSV_ECB

    def raise_for_status(self):
        pass


def test_descarga_ecb_sin_conexion(monkeypatch):
    import requests
    llamadas = {}

    def falso_get(url, params=None, timeout=None, headers=None):
        llamadas["url"], llamadas["params"] = url, params
        return _Respuesta()

    monkeypatch.setattr(requests, "get", falso_get)
    s = D.descargar_serie_ecb("BSI/M.U2.Y.V.M10.X.1.U2.2300.Z01.E", cfg=cfg)
    assert llamadas["url"].endswith("/BSI/M.U2.Y.V.M10.X.1.U2.2300.Z01.E")
    assert llamadas["params"]["format"] == "csvdata"
    assert list(s.index) == [pd.Timestamp("2024-08-01"), pd.Timestamp("2024-09-01")]
    assert s.iloc[-1] == 10200000.0


def test_validacion_detecta_huecos():
    idx = pd.to_datetime(["2024-01-01", "2024-02-01", "2024-04-01"])
    df = pd.DataFrame({"euribor": [3.0, 3.1, 3.2], "M1": [1, 2, 3], "M2": [1, 2, 3], "M3": [1, 2, 3]}, index=idx)
    assert any("Faltan" in p for p in D.validar_datos(df))


def test_preparar_produccion_separa_euribor_adelantado():
    idx = pd.date_range("2003-01-01", periods=30, freq="MS")
    df = pd.DataFrame({"euribor": np.linspace(3, 2, 30), "M1": np.linspace(1e6, 2e6, 30),
                       "M2": np.linspace(2e6, 3e6, 30), "M3": np.linspace(3e6, 4e6, 30)}, index=idx)
    df.iloc[-1, 1:] = np.nan          # último mes: solo Euríbor publicado
    base, adelantado = D.preparar_produccion(df, cfg)
    assert base.index[-1] == idx[-2]
    assert list(adelantado.index) == [idx[-1]]


@pytest.mark.parametrize("F,p,esperado", [(7.5, 0.001, "mce"), (5.0, 0.001, "ardl"), (2.0, 0.30, "ari"), (5.0, 0.30, "ari")])
def test_regla_de_decision(F, p, esperado):
    from monetaria.contrastes import clasificar_bounds
    contr = {"bounds_F_M1": F, "bounds_M1": clasificar_bounds(F, {"inferior": 4.94, "superior": 5.73}), "eur_p_M1": p}
    assert P.decidir_modelo(contr, "M1")[0] == esperado


def test_ciclo_completo_y_registro(tmp_path):
    rng = np.random.default_rng(3)
    fechas = pd.date_range("2003-02-01", "2015-06-01", freq="MS")
    n = len(fechas)
    deur = np.zeros(n)
    for t in range(1, n):
        deur[t] = 0.7 * deur[t - 1] + rng.normal(0, 0.1)
    cols = {"euribor": 2 + np.cumsum(deur)}
    for m in ("M1", "M2", "M3"):
        cols[m] = np.exp(14 + np.cumsum(0.004 + rng.normal(0, 0.004, n)))
    df = D.transformar(pd.DataFrame(cols, index=fechas))
    cong = P.ModelosCongelados.estimar(df[df.index <= "2014-12-01"], cfg)
    origenes = pd.date_range("2015-01-01", "2015-05-01", freq="MS")
    reg = P.ejecutar_periodo(df, origenes, cfg, cong, n_sim=100, progreso=False)
    assert list(reg.decisiones.index) == list(origenes)
    assert set(reg.predicciones["metodo"]) == {"adaptativo", "congelado", "ingenuo"}
    # registro acumulativo: añadir un mes no reescribe los anteriores
    reg.guardar(tmp_path, "t")
    previo = P.Registro.cargar(tmp_path, "t")
    nuevo = P.ejecutar_periodo(df, pd.DatetimeIndex(["2015-06-01"]), cfg, cong, n_sim=100, progreso=False, previo=previo)
    total = previo.anadir(nuevo)
    assert len(total.decisiones) == 6
    pd.testing.assert_frame_equal(total.contrastes.iloc[:5], previo.contrastes)
