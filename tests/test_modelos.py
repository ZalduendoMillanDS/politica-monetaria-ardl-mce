"""Tests del código con datos sintéticos (no necesitan los datos del TFG ni internet)."""

import numpy as np
import pandas as pd
import pytest

from monetaria import modelos as M
from monetaria.config import cargar_config
from monetaria.datos import transformar
from monetaria.prediccion import estimar_modelo_euribor, simular

cfg = cargar_config()


@pytest.fixture(scope="module")
def df():
    """Datos sintéticos con la misma estructura que los reales."""
    rng = np.random.default_rng(0)
    fechas = pd.date_range("2003-02-01", "2024-09-01", freq="MS")
    n = len(fechas)
    deur = np.zeros(n)
    for t in range(1, n):
        deur[t] = 0.7 * deur[t - 1] + rng.normal(0, 0.1)
    cols = {"euribor": 2 + np.cumsum(deur)}
    for m in ("M1", "M2", "M3"):
        d = np.zeros(n)
        for t in range(4, n):
            d[t] = 0.003 + 0.3 * d[t - 1] + 0.1 * d[t - 3] - 0.009 * deur[t - 2] + rng.normal(0, 0.004)
        cols[m] = np.exp(14.7 + np.cumsum(d))
    return transformar(pd.DataFrame(cols, index=fechas))


def test_nombres_como_en_el_cuaderno():
    spec = M.Especificacion.desde_config(cfg, "M1", "mce")
    assert spec.regresores == ["lnM1_lag1", "eur_lag1", "d_lnM1_lag1", "d_lnM1_lag3", "d_eur", "d_eur_lag2"]
    spec = M.Especificacion.desde_config(cfg, "M1", "ardl")
    assert spec.regresores == ["d_lnM1_lag1", "d_lnM1_lag3", "d_lnM1_lag4", "d_eur_lag2"]


def test_matriz_sin_huecos(df):
    y, X = M.construir_matriz(df, M.Especificacion.desde_config(cfg, "M1", "mce"))
    assert not X.isna().any().any() and len(y) == len(X)
    assert X.index[0] == df.index[3]   # se pierden 3 observaciones por el retardo 3


def test_multiplicadores_convergen_al_efecto_total(df):
    ardl = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "ardl"))
    mult = M.multiplicadores(ardl, 400)
    assert np.isclose(mult.sum(), M.efecto_total(ardl), rtol=1e-8)
    rm_largo, _ = M.retardo_medio(mult)
    assert np.isclose(rm_largo, M.retardo_medio_exacto(ardl), rtol=1e-6)
    assert mult.iloc[0] == 0 and mult.iloc[1] == 0          # el Euríbor entra con dos retardos


def test_bounds_y_significacion(df):
    b = M.bounds_test(df, M.Especificacion.desde_config(cfg, "M1", "mce"), {"inferior": 4.94, "superior": 5.73})
    assert b["F"] > 0 and b["conclusion"] in {"cointegración", "no cointegración", "inconcluso"}
    s = M.significacion_euribor(df, M.Especificacion.desde_config(cfg, "M1", "ardl"))
    assert s["p_valor"] < 0.05   # los datos sintéticos tienen efecto del Euríbor en t-2


def test_simulacion(df):
    modelos = {m: M.estimar(df, M.Especificacion.desde_config(cfg, m, "ari")) for m in ("M1", "M2", "M3")}
    eur = estimar_modelo_euribor(df)
    p = simular(df, modelos, eur, horizonte=6, n_sim=300, semilla=1)
    t = p["M1"]
    assert list(t.index) == list(pd.date_range("2024-10-01", periods=6, freq="MS"))
    assert (t["q05"] <= t["q50"]).all() and (t["q50"] <= t["q95"]).all()
    assert (t["q95"] - t["q05"]).is_monotonic_increasing    # la incertidumbre crece con el horizonte
    # la predicción puntual sin shocks coincide con la recursión manual del ARI
    c = modelos["M1"].params
    d = df["d_lnM1"].to_list()
    d_next = c["const"] + c["d_lnM1_lag1"] * d[-1] + c["d_lnM1_lag3"] * d[-3] + c["d_lnM1_lag4"] * d[-4]
    assert np.isclose(t["punto"].iloc[0], df["lnM1"].iloc[-1] + d_next)


def test_euribor_conocido(df):
    modelos = {m: M.estimar(df, M.Especificacion.desde_config(cfg, m, "ari")) for m in ("M1", "M2", "M3")}
    conocido = pd.Series([9.99], index=[pd.Timestamp("2024-10-01")])
    p = simular(df, modelos, estimar_modelo_euribor(df), horizonte=3, n_sim=50, euribor_conocido=conocido)
    assert np.allclose(p["euribor"].loc["2024-10-01", ["punto", "q05", "q95"]], 9.99)


def test_respuesta_mce(df):
    """La respuesta del MCE empieza en el efecto impacto y converge al efecto a largo plazo."""
    mce = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "mce"))
    r = M.respuesta_mce(mce, 6000)
    assert np.isclose(r.iloc[0], mce.params["d_eur"])
    lp = -mce.params["eur_lag1"] / mce.params["lnM1_lag1"]
    if 0 < -mce.params["lnM1_lag1"] < 1:                      # solo si el modelo es estable
        assert np.isclose(r.iloc[-1], lp, rtol=1e-3)
