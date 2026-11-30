"""Evaluación de las predicciones frente a los datos que se van publicando."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .datos import AGREGADOS


def evaluar(predicciones: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """Une cada predicción con el dato real (si ya existe) y calcula el error.

    El error se expresa en % del nivel (100 × diferencia de logaritmos) para los
    agregados y en puntos porcentuales para el Euríbor.
    """
    reales = pd.concat(
        [df[f"ln{m}"].rename("real").to_frame().assign(serie=m) for m in AGREGADOS]
        + [df["euribor"].rename("real").to_frame().assign(serie="euribor")]
    ).reset_index()
    ev = predicciones.merge(reales, on=["fecha", "serie"], how="inner")
    escala = np.where(ev["serie"] == "euribor", 1.0, 100.0)
    ev["error"] = (ev["punto"] - ev["real"]) * escala
    if "q05" in ev:
        dentro = ((ev["real"] >= ev["q05"]) & (ev["real"] <= ev["q95"])).astype(float)
        ev["dentro_90"] = dentro.where(ev["q05"].notna())
    return ev


def tabla_rmse(ev: pd.DataFrame, horizontes=(1, 3, 6, 12), series=AGREGADOS) -> pd.DataFrame:
    """RMSE por serie, método y horizonte (en % del nivel)."""
    sub = ev[ev["serie"].isin(series) & ev["h"].isin(horizontes)]
    t = sub.groupby(["serie", "metodo", "h"])["error"].apply(lambda e: np.sqrt(np.mean(e**2))).unstack("h")
    t.columns = [f"h={h}" for h in t.columns]
    return t


def tabla_cobertura(ev: pd.DataFrame, horizontes=(1, 3, 6, 12)) -> pd.DataFrame:
    """Porcentaje de datos reales que caen dentro de la banda del 90 %."""
    sub = ev[ev["h"].isin(horizontes) & ev["dentro_90"].notna()]
    t = sub.groupby(["serie", "metodo", "h"])["dentro_90"].mean().unstack("h") * 100
    t.columns = [f"h={h}" for h in t.columns]
    return t


def rmse_movil(ev: pd.DataFrame, serie: str, h: int = 1, ventana: int = 12) -> pd.DataFrame:
    """RMSE móvil (por fecha objetivo) de cada método."""
    sub = ev[(ev["serie"] == serie) & (ev["h"] == h)]
    piv = sub.pivot_table(index="fecha", columns="metodo", values="error")
    return (piv**2).rolling(ventana, min_periods=ventana).mean() ** 0.5


def diebold_mariano(e1: pd.Series, e2: pd.Series, h: int = 1) -> dict:
    """Contraste de Diebold-Mariano (pérdida cuadrática) con la corrección de
    Harvey, Leybourne y Newbold (1997).

    H0: igual precisión. Estadístico negativo → el método 1 tiene menor error.
    """
    e1, e2 = e1.align(e2, join="inner")
    d = (e1**2 - e2**2).dropna().to_numpy()
    T = len(d)
    dbar = d.mean()
    gamma = [np.mean((d[k:] - dbar) * (d[:T - k] - dbar)) for k in range(h)]
    var = (gamma[0] + 2 * sum(gamma[1:])) / T
    if var <= 0:
        return {"DM": np.nan, "p_valor": np.nan, "T": T}
    dm = dbar / np.sqrt(var)
    hln = np.sqrt((T + 1 - 2 * h + h * (h - 1) / T) / T)
    estad = dm * hln
    p = 2 * stats.t.sf(abs(estad), df=T - 1)
    return {"DM": float(estad), "p_valor": float(p), "T": T}


def tabla_diebold_mariano(ev: pd.DataFrame, referencia: str = "congelado", horizontes=(1, 3, 6, 12)) -> pd.DataFrame:
    """Adaptativo frente a ``referencia`` para cada agregado y horizonte."""
    filas = []
    for m in AGREGADOS:
        for h in horizontes:
            sub = ev[(ev["serie"] == m) & (ev["h"] == h)]
            piv = sub.pivot_table(index="fecha", columns="metodo", values="error")
            if {"adaptativo", referencia} <= set(piv.columns) and len(piv.dropna()) > 10:
                r = diebold_mariano(piv["adaptativo"], piv[referencia], h)
                filas.append({"serie": m, "h": h, **r})
    return pd.DataFrame(filas).set_index(["serie", "h"])
