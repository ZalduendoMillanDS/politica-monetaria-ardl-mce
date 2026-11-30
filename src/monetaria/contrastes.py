"""Contrastes del TFG: análisis previo, ADF, Engle-Granger, Granger y Bounds Test.

Cada función reproduce la celda correspondiente del cuaderno original y devuelve
los resultados en una tabla (``DataFrame``) para poder reutilizarlos en producción.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from arch.unitroot import ADF
from arch.unitroot.cointegration import engle_granger
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf, grangercausalitytests, pacf

NOMBRES = {
    "euribor": "Euríbor 6m", "lnM1": "ln M1", "lnM2": "ln M2", "lnM3": "ln M3",
    "d_eur": "Δ Euríbor 6m", "d_lnM1": "Δ ln M1", "d_lnM2": "Δ ln M2", "d_lnM3": "Δ ln M3",
}


# =============================================================================
#  Análisis previo: media nula, rango-media, FAC/FACP
# =============================================================================
def analisis_previo(
    serie: pd.Series,
    n_bloques: int = 23,
    n_retardos: int = 16,
    metodo_facp: str = "ywm",
) -> dict:
    """Contrastes de media nula y rango-media y correlograma de una serie.

    ``metodo_facp='ywm'`` calcula la FACP por Durbin-Levinson sobre la FAC muestral,
    como Gretl. El cuaderno original usaba el valor por defecto de statsmodels
    (``'ywadjusted'``), que en series no estacionarias produce FACP fuera de [-1, 1].
    """
    s = serie.dropna()
    T = len(s)

    t_stat, p_media = stats.ttest_1samp(s, 0)

    tam = T // n_bloques
    rangos, medias = [], []
    for i in range(n_bloques):
        bloque = s.iloc[i * tam:(i + 1) * tam]
        rangos.append(bloque.max() - bloque.min())
        medias.append(bloque.mean())
    rho, p_rango = stats.spearmanr(rangos, medias)

    fac = acf(s, nlags=n_retardos, fft=True, alpha=None)
    facp = pacf(s, nlags=n_retardos, method=metodo_facp, alpha=None)
    banda = 1.96 / np.sqrt(T)
    n_sig = int((np.abs(fac[1:]) > banda).sum())

    return {
        "n": T,
        "t_media": t_stat, "p_media": p_media,
        "rho_rango": rho, "p_rango": p_rango,
        "fac": fac, "facp": facp, "banda": banda,
        "fac_significativos": n_sig,
        "diagnostico": "decrecimiento lento, compatible con I(1)" if n_sig >= 10 else "posible estacionariedad",
    }


def tabla_analisis_previo(df: pd.DataFrame, columnas: list[str], **kwargs) -> tuple[pd.DataFrame, dict]:
    """Aplica ``analisis_previo`` a varias series y resume los resultados en una tabla."""
    resultados, filas = {}, []
    for col in columnas:
        r = analisis_previo(df[col], **kwargs)
        resultados[col] = r
        filas.append({
            "Serie": NOMBRES.get(col, col),
            "t media nula": r["t_media"], "p-valor media": r["p_media"],
            "Media": "≠ 0" if r["p_media"] < 0.05 else "no se rechaza 0",
            "rho rango-media": r["rho_rango"], "p-valor rango": r["p_rango"],
            "Rango-media": "pendiente ≠ 0" if r["p_rango"] < 0.05 else "no se rechaza pendiente nula",
            "FAC signif. (de 16)": r["fac_significativos"],
            "Diagnóstico FAC": r["diagnostico"],
        })
    return pd.DataFrame(filas).set_index("Serie"), resultados


# =============================================================================
#  Raíz unitaria: ADF
# =============================================================================
def adf(serie: pd.Series, tendencia: str, criterio: str = "aic"):
    """ADF de ``arch`` con selección automática de retardos (igual que el cuaderno)."""
    return ADF(serie.dropna(), trend=tendencia, method=criterio, low_memory=False)


def tabla_adf(df: pd.DataFrame, tendencias: dict[str, str], criterio: str = "aic", alpha: float = 0.05) -> pd.DataFrame:
    """Tabla ADF para todas las series de ``tendencias`` (niveles y diferencias)."""
    filas = []
    for col, tend in tendencias.items():
        res = adf(df[col], tend, criterio)
        filas.append({
            "Serie": NOMBRES.get(col, col), "Especificación": tend,
            "Estadístico": res.stat, "p-valor": res.pvalue, "Retardos": res.lags,
            "Conclusión": "Estacionaria" if res.pvalue < alpha else "Raíz unitaria",
        })
    return pd.DataFrame(filas).set_index("Serie")


# =============================================================================
#  Cointegración: Engle-Granger
# =============================================================================
def tabla_engle_granger(df: pd.DataFrame, retardos: int = 12, alpha: float = 0.05) -> pd.DataFrame:
    """Engle-Granger de cada ln M sobre el Euríbor (constante, retardos fijos)."""
    filas = []
    datos = df[["lnM1", "lnM2", "lnM3", "euribor"]].dropna()
    for m in ("lnM1", "lnM2", "lnM3"):
        res = engle_granger(datos[m], datos["euribor"], trend="c", lags=retardos)
        filas.append({
            "Par": f"{NOMBRES[m]} ~ Euríbor", "Estadístico": res.stat, "p-valor": res.pvalue,
            "Conclusión": "Cointegración" if res.pvalue < alpha else "No cointegración",
        })
    return pd.DataFrame(filas).set_index("Par")


# =============================================================================
#  Exogeneidad: causalidad de Granger
# =============================================================================
def granger_no_causa(df: pd.DataFrame, causa: str, efecto: str = "d_eur", retardos: int = 18) -> tuple[float, float]:
    """F y p-valor de H0: ``causa`` NO causa en sentido de Granger a ``efecto``.

    Equivale a ``grangercausalitytests(..., maxlag=18)`` del cuaderno tomando el
    contraste F del retardo 18, pero calculando solo ese retardo.
    """
    datos = df[[efecto, causa]].dropna()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        test = grangercausalitytests(datos, maxlag=[retardos], verbose=False)
    f_stat, p_val = test[retardos][0]["ssr_ftest"][:2]
    return float(f_stat), float(p_val)


def tabla_granger(df: pd.DataFrame, retardos: int = 18, alpha: float = 0.05) -> pd.DataFrame:
    """Exogeneidad del Euríbor frente a cada agregado (en diferencias)."""
    filas = []
    for col in ("d_lnM1", "d_lnM2", "d_lnM3"):
        f, p = granger_no_causa(df, col, "d_eur", retardos)
        filas.append({
            "H0": f"{NOMBRES[col]} no causa al Euríbor", f"F({retardos})": f, "p-valor": p,
            "Conclusión": "Euríbor exógeno" if p > alpha else "Euríbor NO exógeno",
        })
    return pd.DataFrame(filas).set_index("H0")


# =============================================================================
#  Contrastes sobre modelos estimados
# =============================================================================
def f_omision(res_completo, res_restringido, r: int) -> tuple[float, float]:
    """F de omisión de ``r`` regresores (misma muestra en ambos modelos)."""
    n = int(res_completo.nobs)
    k = int(res_completo.df_model) + 1
    F = ((res_restringido.ssr - res_completo.ssr) / r) / (res_completo.ssr / (n - k))
    p = float(stats.f.sf(F, r, n - k))
    return float(F), p


def clasificar_bounds(F: float, criticos: dict) -> str:
    """Regla de decisión del Bounds Test de Pesaran et al. (2001)."""
    if F > criticos["superior"]:
        return "cointegración"
    if F < criticos["inferior"]:
        return "no cointegración"
    return "inconcluso"


def ljung_box(resid: pd.Series, retardos: int = 12) -> tuple[float, float]:
    """Estadístico Q de Ljung-Box y p-valor (χ² con ``retardos`` grados de libertad)."""
    lb = acorr_ljungbox(resid, lags=[retardos], return_df=True)
    return float(lb["lb_stat"].iloc[0]), float(lb["lb_pvalue"].iloc[0])
