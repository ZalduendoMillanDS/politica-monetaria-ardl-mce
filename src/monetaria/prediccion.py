"""Predicción recursiva de ln M1, ln M2 y ln M3 con bandas por bootstrap.

Cómo se predice
---------------
Los modelos del TFG explican Δln M con retardos del propio agregado y del Euríbor
(y, en el MCE, con los niveles en t-1). Para predecir varios meses hacia delante
hace falta también una trayectoria del Euríbor:

* El contraste de Granger del TFG indica que los agregados no ayudan a predecir el
  Euríbor. Por eso el Euríbor puede proyectarse **con su propio pasado**: un AR(1)
  en diferencias sin constante (la FACP de ΔEuríbor se corta en el retardo 1, no se
  rechaza media nula y el ADF de ΔEuríbor se especificó sin constante).
* Si ya se ha publicado el Euríbor de meses cuyo agregado aún no se conoce, se usa
  el dato observado en lugar de la proyección.

Las bandas se obtienen simulando miles de trayectorias: en cada paso se remuestrea
una fecha al azar y se toman **a la vez** los residuos de todas las ecuaciones de
esa fecha (bootstrap conjunto), lo que conserva la correlación entre las sorpresas
del Euríbor y de los agregados. No se incorpora la incertidumbre de los parámetros.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS

from .modelos import ModeloEstimado

CUANTILES_DEFECTO = (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95)


# =============================================================================
#  Modelo auxiliar del Euríbor
# =============================================================================
@dataclass
class ModeloEuribor:
    phi: dict[int, float]
    resid: pd.Series

    def describir(self) -> str:
        return "ΔEur_t = " + " + ".join(f"{v:.3f}·ΔEur_(t-{k})" for k, v in self.phi.items())


def estimar_modelo_euribor(df: pd.DataFrame, retardos: tuple[int, ...] = (1,)) -> ModeloEuribor:
    """AR(p) en diferencias del Euríbor, sin constante."""
    datos = pd.DataFrame({"d_eur": df["d_eur"]})
    for k in retardos:
        datos[f"lag{k}"] = datos["d_eur"].shift(k)
    datos = datos.dropna()
    res = OLS(datos["d_eur"], datos[[f"lag{k}" for k in retardos]]).fit()
    return ModeloEuribor({k: float(res.params[f"lag{k}"]) for k in retardos}, res.resid)


# =============================================================================
#  Simulación
# =============================================================================
def _coeficientes(modelo: ModeloEstimado) -> dict:
    m, p, s = modelo.spec.agregado, modelo.params, modelo.spec
    return {
        "const": float(p["const"]),
        "a": {k: float(p[f"d_ln{m}_lag{k}"]) for k in s.retardos_dlnM},
        "b": {j: float(p["d_eur" if j == 0 else f"d_eur_lag{j}"]) for j in s.retardos_deur},
        "a0": float(p[f"ln{m}_lag1"]) if s.niveles else 0.0,
        "theta": float(p["eur_lag1"]) if s.niveles else 0.0,
    }


def simular(
    df: pd.DataFrame,
    modelos: dict[str, ModeloEstimado],
    modelo_eur: ModeloEuribor,
    horizonte: int = 12,
    n_sim: int = 2000,
    semilla: int | None = 2024,
    euribor_conocido: pd.Series | None = None,
    cuantiles: tuple[float, ...] = CUANTILES_DEFECTO,
) -> dict[str, pd.DataFrame]:
    """Simula trayectorias futuras y devuelve, para cada serie, una tabla por mes.

    Columnas de cada tabla: ``punto`` (predicción sin shocks), ``media`` y los
    cuantiles pedidos, todo en logaritmos (o en % para el Euríbor).
    """
    rng = np.random.default_rng(semilla)
    L = 30                                    # historia suficiente para todos los retardos
    hist = df.iloc[-L:]
    fechas = pd.date_range(df.index[-1] + pd.offsets.MonthBegin(1), periods=horizonte, freq="MS")
    agregados = list(modelos)

    # --- residuos alineados para el bootstrap conjunto -----------------------
    resid = pd.concat(
        {"eur": modelo_eur.resid, **{m: modelos[m].resid for m in agregados}}, axis=1
    ).dropna()
    R = resid.to_numpy()

    def una_pasada(n: int, con_shocks: bool) -> dict[str, np.ndarray]:
        tam = L + horizonte
        eur = np.zeros((n, tam)); deur = np.zeros((n, tam))
        eur[:, :L] = hist["euribor"].to_numpy(); deur[:, :L] = hist["d_eur"].to_numpy()
        ln = {m: np.zeros((n, tam)) for m in agregados}
        dln = {m: np.zeros((n, tam)) for m in agregados}
        for m in agregados:
            ln[m][:, :L] = hist[f"ln{m}"].to_numpy(); dln[m][:, :L] = hist[f"d_ln{m}"].to_numpy()
        coefs = {m: _coeficientes(modelos[m]) for m in agregados}

        for h in range(horizonte):
            t = L + h
            shocks = R[rng.integers(0, len(R), size=n)] if con_shocks else np.zeros((n, R.shape[1]))
            # Euríbor: observado si ya se conoce, si no AR(p) en diferencias
            if euribor_conocido is not None and fechas[h] in euribor_conocido.index:
                eur[:, t] = euribor_conocido.loc[fechas[h]]
                deur[:, t] = eur[:, t] - eur[:, t - 1]
            else:
                deur[:, t] = sum(phi * deur[:, t - k] for k, phi in modelo_eur.phi.items()) + shocks[:, 0]
                eur[:, t] = eur[:, t - 1] + deur[:, t]
            # Agregados monetarios
            for i, m in enumerate(agregados, start=1):
                c = coefs[m]
                val = c["const"] + shocks[:, i]
                val += sum(ak * dln[m][:, t - k] for k, ak in c["a"].items())
                val += sum(bj * deur[:, t - j] for j, bj in c["b"].items())
                val += c["a0"] * ln[m][:, t - 1] + c["theta"] * eur[:, t - 1]
                dln[m][:, t] = val
                ln[m][:, t] = ln[m][:, t - 1] + val
        salida = {m: ln[m][:, L:] for m in agregados}
        salida["euribor"] = eur[:, L:]
        return salida

    punto = una_pasada(1, con_shocks=False)
    sims = una_pasada(n_sim, con_shocks=True) if n_sim > 0 else None

    resultado = {}
    for serie in [*agregados, "euribor"]:
        tabla = pd.DataFrame({"punto": punto[serie][0]}, index=fechas)
        if sims is not None:
            tabla["media"] = sims[serie].mean(axis=0)
            for q in cuantiles:
                tabla[f"q{int(round(q * 100)):02d}"] = np.quantile(sims[serie], q, axis=0)
        tabla.index.name = "fecha"
        resultado[serie] = tabla
    return resultado


def prediccion_ingenua(df: pd.DataFrame, agregado: str, horizonte: int = 12) -> pd.Series:
    """Paseo aleatorio con deriva: ln M_{t+h} = ln M_t + h · media(Δln M)."""
    deriva = df[f"d_ln{agregado}"].mean()
    fechas = pd.date_range(df.index[-1] + pd.offsets.MonthBegin(1), periods=horizonte, freq="MS")
    serie = pd.Series(df[f"ln{agregado}"].iloc[-1] + deriva * np.arange(1, horizonte + 1), index=fechas)
    serie.index.name = "fecha"
    return serie
