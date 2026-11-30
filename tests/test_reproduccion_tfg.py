"""El repositorio debe reproducir los resultados del cuaderno original del TFG.

Hay dos bloques de comprobaciones:

1. **Ejecución limpia** (lo que muestra hoy ``notebooks/01_analisis_tfg.ipynb``): el
   cuaderno ejecutado de arriba abajo. Muestra efectiva: mar-2003 a ago-2024 (el
   dato de sep-2024 no está completo en el Excel y se descarta, igual que en el
   cuaderno original).

2. **Salidas guardadas en el Colab original.** Los contrastes univariantes (ADF,
   Engle-Granger, análisis previo, descriptivos) se guardaron con la muestra
   anterior, pero las celdas de Granger y de los modelos se guardaron tras una
   re-ejecución fuera de orden que había eliminado un mes más al principio (la
   muestra empezaba en abr-2003). Con esa muestra el código del repositorio
   reproduce *exactamente* todas aquellas salidas, lo que demuestra que el código
   es idéntico al original.

Los valores esperados están copiados de las salidas (redondeados a 4 decimales).
"""

import numpy as np
import pandas as pd
import pytest

from monetaria import contrastes as C
from monetaria import modelos as M
from monetaria.config import cargar_config, ruta_repo
from monetaria.datos import cargar_datos_tfg, leer_csv, transformar

cfg = cargar_config()
pytestmark = pytest.mark.skipif(not ruta_repo(cfg["datos"]["tfg"]).exists(), reason="Faltan los datos del TFG")
CASO_III = cfg["contrastes"]["bounds_criticos"]["caso_III"]


def cerca(valor, esperado, dec=4):
    assert abs(valor - esperado) <= 0.5 * 10 ** (-dec) + 1e-12, f"{valor} != {esperado}"


@pytest.fixture(scope="module")
def df():
    """Ejecución limpia, igual que el cuaderno 01."""
    return cargar_datos_tfg(cfg)


@pytest.fixture(scope="module")
def df_colab():
    """Estado de la sesión de Colab en el que se guardaron las salidas de Granger y de los modelos."""
    niveles = leer_csv(ruta_repo(cfg["datos"]["tfg"]))
    return transformar(niveles[(niveles.index >= "2003-03-01") & (niveles.index <= "2024-09-01")])


# =============================================================================
#  Datos
# =============================================================================
def test_muestra(df):
    niveles = cargar_datos_tfg(cfg, transformar_series=False)
    assert len(niveles) == 260                                   # "Observaciones: 260" en el original
    assert niveles.index[0] == pd.Timestamp("2003-02-01") and niveles.index[-1] == pd.Timestamp("2024-09-01")
    # sep-2024 no tiene M3 ni IPCA en el Excel: la muestra efectiva termina en ago-2024
    assert df.index[0] == pd.Timestamp("2003-03-01") and df.index[-1] == pd.Timestamp("2024-08-01")
    assert len(df) == 258


def test_descriptivos(df):
    desc = df.describe().T
    cerca(desc.loc["euribor", "mean"], 1.3590)
    cerca(desc.loc["euribor", "50%"], 0.9876)
    cerca(desc.loc["euribor", "std"] / desc.loc["euribor", "mean"], 1.2220)
    assert np.isclose(desc.loc["M1", "max"], 1.176672e7, rtol=1e-6)


def test_analisis_previo(df):
    r = C.analisis_previo(df["euribor"])
    cerca(r["t_media"], 13.1441)             # "t(257) = 13.1441" en el original
    cerca(r["rho_rango"], 0.7055)
    assert r["n"] - 1 == 257
    assert np.all(np.abs(r["facp"]) <= 1)    # con el método corregido, FACP dentro de [-1, 1]


# =============================================================================
#  Contrastes univariantes: coinciden con el original en la ejecución limpia
# =============================================================================
ADF_ESPERADO = {
    "euribor": (-2.2018, 0.4889, 3), "lnM1": (-1.4629, 0.5518, 5),
    "lnM2": (-1.5652, 0.5010, 6), "lnM3": (-1.0688, 0.7274, 7),
    "d_eur": (-5.0402, 0.0000, 3), "d_lnM1": (-3.6119, 0.0055, 4),
    "d_lnM2": (-2.8565, 0.0506, 5), "d_lnM3": (-2.6028, 0.0924, 6),
}


@pytest.mark.parametrize("col", list(ADF_ESPERADO))
def test_adf(df, col):
    r = C.adf(df[col], cfg["contrastes"]["adf_tendencia"][col])
    stat, p, lags = ADF_ESPERADO[col]
    cerca(r.stat, stat); cerca(r.pvalue, p); assert r.lags == lags


def test_engle_granger(df):
    t = C.tabla_engle_granger(df, 12)
    for (stat, p), (_, fila) in zip([(-1.2511, 0.8426), (-1.3466, 0.8138), (-1.2525, 0.8422)], t.iterrows()):
        cerca(fila["Estadístico"], stat); cerca(fila["p-valor"], p)


# =============================================================================
#  Granger y modelos: ejecución limpia
# =============================================================================
def test_granger_limpio(df):
    for col, (f, p) in zip(["d_lnM1", "d_lnM2", "d_lnM3"], [(1.5123, 0.0882), (1.3937, 0.1373), (0.8191, 0.6766)]):
        F, pv = C.granger_no_causa(df, col, "d_eur", 18)
        cerca(F, f); cerca(pv, p)


def test_mce_limpio(df):
    spec = M.Especificacion.desde_config(cfg, "M1", "mce")
    mce = M.estimar(df, spec)
    esperado = {"const": 0.0626, "lnM1_lag1": -0.0037, "eur_lag1": -0.0011, "d_lnM1_lag1": 0.2164,
                "d_lnM1_lag3": 0.1075, "d_eur": -0.0055, "d_eur_lag2": -0.0051}
    for k, v in esperado.items():
        cerca(mce.params[k], v)
    cerca(mce.lb_stat, 11.2270); cerca(mce.lb_pvalor, 0.5096)
    cerca(mce.res.rsquared, 0.3128)
    b = M.bounds_test(df, spec, CASO_III)
    cerca(b["F"], 7.3066)
    assert b["conclusion"] == "cointegración"
    ef = M.efectos_mce(mce)
    cerca(ef["efecto_largo_plazo"], -0.3017)
    cerca(ef["velocidad_ajuste"], 0.0037)
    cerca(ef["efecto_impacto"], -0.00546, dec=5)


def test_ardl_limpio(df):
    ardl = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "ardl"))
    esperado = {"const": 0.0024, "d_lnM1_lag1": 0.2669, "d_lnM1_lag3": 0.1552, "d_lnM1_lag4": 0.1535, "d_eur_lag2": -0.0090}
    for k, v in esperado.items():
        cerca(ardl.params[k], v)
    cerca(ardl.lb_stat, 10.0237); cerca(ardl.res.rsquared, 0.2854)
    cerca(M.efecto_total(ardl), -0.0212)
    rm, pesos = M.retardo_medio(M.multiplicadores(ardl, 13))
    cerca(rm, 4.38, dec=2)                    # "Retardo medio: 4.38 meses"
    cerca(M.retardo_medio_exacto(ardl), 5.17, dec=2)
    assert len(pesos) == 13


@pytest.mark.parametrize("agregado,esperado,lb", [
    ("M2", {"const": 0.0014, "d_lnM2_lag1": 0.2877, "d_lnM2_lag2": 0.0794, "d_lnM2_lag3": 0.3076}, 18.9627),
    ("M3", {"const": 0.0013, "d_lnM3_lag1": 0.2190, "d_lnM3_lag2": 0.1491, "d_lnM3_lag3": 0.2887}, 15.8455),
])
def test_ari_limpio(df, agregado, esperado, lb):
    ari = M.estimar(df, M.Especificacion.desde_config(cfg, agregado, "ari"))
    for k, v in esperado.items():
        cerca(ari.params[k], v)
    cerca(ari.lb_stat, lb)


# =============================================================================
#  Salidas guardadas en el Colab original: reproducción exacta
# =============================================================================
def test_colab_granger(df_colab):
    for col, (f, p) in zip(["d_lnM1", "d_lnM2", "d_lnM3"], [(1.5117, 0.0885), (1.3975, 0.1354), (0.8135, 0.6832)]):
        F, pv = C.granger_no_causa(df_colab, col, "d_eur", 18)
        cerca(F, f); cerca(pv, p)


def test_colab_mce(df_colab):
    spec = M.Especificacion.desde_config(cfg, "M1", "mce")
    mce = M.estimar(df_colab, spec)
    esperado = {"const": 0.0646, "lnM1_lag1": -0.0038, "eur_lag1": -0.0011, "d_lnM1_lag1": 0.2152,
                "d_lnM1_lag3": 0.1061, "d_eur": -0.0058, "d_eur_lag2": -0.0048}
    for k, v in esperado.items():
        cerca(mce.params[k], v)
    cerca(mce.lb_stat, 11.0726); cerca(mce.lb_pvalor, 0.5227)
    cerca(mce.res.rsquared, 0.3152); cerca(mce.res.rsquared_adj, 0.2986)
    cerca(M.bounds_test(df_colab, spec, CASO_III)["F"], 7.5772)
    ef = M.efectos_mce(mce)
    cerca(ef["efecto_largo_plazo"], -0.2956)
    cerca(ef["efecto_impacto"], -0.00582, dec=5)
    cerca(ef["constante_equilibrio"], 16.9575)


def test_colab_ardl(df_colab):
    ardl = M.estimar(df_colab, M.Especificacion.desde_config(cfg, "M1", "ardl"))
    esperado = {"const": 0.0024, "d_lnM1_lag1": 0.2666, "d_lnM1_lag3": 0.1556, "d_lnM1_lag4": 0.1535, "d_eur_lag2": -0.0090}
    for k, v in esperado.items():
        cerca(ardl.params[k], v)
    cerca(ardl.lb_stat, 9.9815); cerca(ardl.lb_pvalor, 0.6176)
    cerca(ardl.res.rsquared, 0.2852); cerca(ardl.res.rsquared_adj, 0.2737)
    cerca(abs(M.efecto_total(ardl)), 0.0212)
    cerca(M.retardo_medio(M.multiplicadores(ardl, 13))[0], 4.38, dec=2)


@pytest.mark.parametrize("agregado,esperado,lb,r2", [
    ("M2", {"const": 0.0014, "d_lnM2_lag1": 0.2904, "d_lnM2_lag2": 0.0861, "d_lnM2_lag3": 0.3064}, (19.6244, 0.0745), (0.2904, 0.2819)),
    ("M3", {"const": 0.0013, "d_lnM3_lag1": 0.2166, "d_lnM3_lag2": 0.1595, "d_lnM3_lag3": 0.2854}, (15.7930, 0.2009), (0.2573, 0.2484)),
])
def test_colab_ari(df_colab, agregado, esperado, lb, r2):
    ari = M.estimar(df_colab, M.Especificacion.desde_config(cfg, agregado, "ari"))
    for k, v in esperado.items():
        cerca(ari.params[k], v)
    cerca(ari.lb_stat, lb[0]); cerca(ari.lb_pvalor, lb[1])
    cerca(ari.res.rsquared, r2[0]); cerca(ari.res.rsquared_adj, r2[1])
