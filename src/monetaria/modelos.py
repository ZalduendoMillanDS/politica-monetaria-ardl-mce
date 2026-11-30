"""Especificación, estimación e interpretación de los modelos del TFG.

Una misma clase (``Especificacion``) describe los tres tipos de modelo del trabajo:

- **MCE**: Δln M_t = μ + α0·ln M_{t-1} + θ·Euríbor_{t-1} + Σ αi·Δln M_{t-i} + Σ βj·ΔEuríbor_{t-j} + u_t
- **ARDL en incrementos**: lo mismo sin los niveles retardados.
- **ARI**: solo constante y retardos de Δln M.

Las matrices que se construyen son idénticas a las del cuaderno original (mismos
nombres de columna, misma muestra), de modo que las estimaciones coinciden.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS
from statsmodels.tools import add_constant

from .contrastes import clasificar_bounds, f_omision, ljung_box


# =============================================================================
#  Especificación
# =============================================================================
@dataclass(frozen=True)
class Especificacion:
    agregado: str                        # "M1", "M2" o "M3"
    tipo: str                            # "mce", "ardl" o "ari"
    retardos_dlnM: tuple[int, ...]
    retardos_deur: tuple[int, ...] = ()
    niveles: bool = False

    @classmethod
    def desde_config(cls, cfg: dict, agregado: str, tipo: str) -> "Especificacion":
        d = cfg["modelos"][agregado][tipo]
        return cls(agregado, tipo, tuple(d["retardos_dlnM"]), tuple(d["retardos_deur"]), bool(d["niveles"]))

    # --- nombres de variables (los mismos que en el cuaderno) ---------------
    @property
    def y(self) -> str:
        return f"d_ln{self.agregado}"

    @property
    def regresores(self) -> list[str]:
        cols = []
        if self.niveles:
            cols += [f"ln{self.agregado}_lag1", "eur_lag1"]
        cols += [f"d_ln{self.agregado}_lag{k}" for k in self.retardos_dlnM]
        cols += ["d_eur" if j == 0 else f"d_eur_lag{j}" for j in self.retardos_deur]
        return cols

    @property
    def max_retardo(self) -> int:
        return max([1, *self.retardos_dlnM, *self.retardos_deur])

    def sin_niveles(self) -> "Especificacion":
        return Especificacion(self.agregado, self.tipo + "_restringido", self.retardos_dlnM, self.retardos_deur, False)

    def sin_euribor(self) -> "Especificacion":
        return Especificacion(self.agregado, self.tipo + "_sin_euribor", self.retardos_dlnM, (), False)

    def descripcion(self) -> str:
        t = lambda ks: ", ".join("t" if k == 0 else f"t-{k}" for k in ks)
        partes = [f"Δln{self.agregado}({t(self.retardos_dlnM)})"]
        if self.retardos_deur:
            partes.append(f"ΔEur({t(self.retardos_deur)})")
        if self.niveles:
            partes.append(f"ln{self.agregado}(t-1), Eur(t-1)")
        return f"{self.tipo.upper()} {self.agregado}: " + " + ".join(partes)


def construir_matriz(df: pd.DataFrame, spec: Especificacion) -> tuple[pd.Series, pd.DataFrame]:
    """Construye ``y`` y ``X`` (con constante) igual que el cuaderno original."""
    m = spec.agregado
    base_cols = [f"d_ln{m}"]
    if spec.retardos_deur or spec.niveles:
        base_cols += ["d_eur"]
    if spec.niveles:
        base_cols = [f"ln{m}", "euribor"] + base_cols
    datos = df[base_cols].dropna().copy()

    if spec.niveles:
        datos[f"ln{m}_lag1"] = datos[f"ln{m}"].shift(1)
        datos["eur_lag1"] = datos["euribor"].shift(1)
    for k in spec.retardos_dlnM:
        datos[f"d_ln{m}_lag{k}"] = datos[f"d_ln{m}"].shift(k)
    for j in spec.retardos_deur:
        if j > 0:
            datos[f"d_eur_lag{j}"] = datos["d_eur"].shift(j)
    datos = datos.dropna()
    X = add_constant(datos[spec.regresores], has_constant="add")
    return datos[spec.y], X


# =============================================================================
#  Estimación
# =============================================================================
@dataclass
class ModeloEstimado:
    spec: Especificacion
    res: object                     # RegressionResultsWrapper de statsmodels
    y: pd.Series
    X: pd.DataFrame
    lb_stat: float = np.nan
    lb_pvalor: float = np.nan
    extra: dict = field(default_factory=dict)

    @property
    def params(self) -> pd.Series:
        return self.res.params

    @property
    def resid(self) -> pd.Series:
        return self.res.resid


def estimar(df: pd.DataFrame, spec: Especificacion, retardos_lb: int = 12) -> ModeloEstimado:
    """Estima por MCO y añade el Ljung-Box de los residuos."""
    y, X = construir_matriz(df, spec)
    res = OLS(y, X).fit()
    lb_stat, lb_p = ljung_box(res.resid, retardos_lb)
    return ModeloEstimado(spec, res, y, X, lb_stat, lb_p)


def bounds_test(df: pd.DataFrame, spec: Especificacion, criticos: dict) -> dict:
    """Bounds Test de Pesaran et al. (2001) sobre un MCE.

    F de omisión conjunta de ln M(t-1) y Euríbor(t-1), estimando el modelo
    restringido sobre la misma muestra (como en el cuaderno).
    """
    if not spec.niveles:
        raise ValueError("El Bounds Test necesita una especificación con niveles (MCE).")
    y, X = construir_matriz(df, spec)
    completo = OLS(y, X).fit()
    X_rest = X.drop(columns=[f"ln{spec.agregado}_lag1", "eur_lag1"])
    restringido = OLS(y, X_rest).fit()
    F, _ = f_omision(completo, restringido, r=2)
    return {"F": F, "conclusion": clasificar_bounds(F, criticos), **criticos}


def significacion_euribor(df: pd.DataFrame, spec_con: Especificacion) -> dict:
    """F de significación conjunta de los retardos de ΔEuríbor en un ARDL en incrementos."""
    y, X = construir_matriz(df, spec_con)
    completo = OLS(y, X).fit()
    cols_eur = [c for c in X.columns if c.startswith("d_eur")]
    restringido = OLS(y, X.drop(columns=cols_eur)).fit()
    F, p = f_omision(completo, restringido, r=len(cols_eur))
    return {"F": F, "p_valor": p, "r": len(cols_eur)}


# =============================================================================
#  Interpretación
# =============================================================================
def efectos_mce(modelo: ModeloEstimado) -> dict:
    """Efecto a largo plazo, velocidad de ajuste y efecto impacto de un MCE.

    Incluye el error estándar del efecto a largo plazo θ* = -θ/α0 por el método
    delta (no estaba en el TFG; se usa para las bandas en producción).
    """
    m = modelo.spec.agregado
    p = modelo.params
    mu, a0, th = p["const"], p[f"ln{m}_lag1"], p["eur_lag1"]
    b0 = p.get("d_eur", 0.0)
    lr = -th / a0
    # método delta: g(a0, th) = -th/a0 -> grad = (th/a0², -1/a0)
    V = modelo.res.cov_params().loc[[f"ln{m}_lag1", "eur_lag1"], [f"ln{m}_lag1", "eur_lag1"]].to_numpy()
    grad = np.array([th / a0**2, -1 / a0])
    se_lr = float(np.sqrt(grad @ V @ grad))
    velocidad = -a0
    return {
        "efecto_largo_plazo": lr,
        "efecto_largo_plazo_se": se_lr,
        "efecto_largo_plazo_pct_exacto": (np.exp(lr) - 1) * 100,
        "velocidad_ajuste": velocidad,
        "vida_media_meses": np.log(0.5) / np.log(1 - velocidad) if 0 < velocidad < 1 else np.inf,
        "efecto_impacto": b0,
        "constante_equilibrio": -mu / a0,
    }


def multiplicadores(modelo: ModeloEstimado, horizonte: int = 13) -> pd.Series:
    """Multiplicadores dinámicos m_j (j = 0..horizonte) de un ARDL en incrementos.

    m_j = efecto sobre Δln M_{t+j} de un aumento de 1 pp en ΔEuríbor_t, es decir,
    de una subida permanente de 1 pp del Euríbor en t.
    """
    m = modelo.spec.agregado
    p = modelo.params
    a = {k: p[f"d_ln{m}_lag{k}"] for k in modelo.spec.retardos_dlnM}
    b = {j: p["d_eur" if j == 0 else f"d_eur_lag{j}"] for j in modelo.spec.retardos_deur}
    mult = np.zeros(horizonte + 1)
    for j in range(horizonte + 1):
        mult[j] = b.get(j, 0.0) + sum(ak * mult[j - k] for k, ak in a.items() if j - k >= 0)
    return pd.Series(mult, index=pd.RangeIndex(0, horizonte + 1, name="meses tras el shock"))


def respuesta_mce(modelo: ModeloEstimado, horizonte: int = 360) -> pd.Series:
    """Respuesta de ln M (j = 0..horizonte) a una subida permanente de 1 pp del Euríbor en t = 0, según un MCE.

    Se simula la ecuación estimada con y sin la subida y se toma la diferencia. Converge
    al efecto a largo plazo θ* = -θ/α0 a la velocidad que marcan α0 y la dinámica de corto plazo.
    """
    m = modelo.spec.agregado
    p = modelo.params
    a0, th = p[f"ln{m}_lag1"], p["eur_lag1"]
    a = {k: p[f"d_ln{m}_lag{k}"] for k in modelo.spec.retardos_dlnM}
    b = {j: p["d_eur" if j == 0 else f"d_eur_lag{j}"] for j in modelo.spec.retardos_deur}
    x = np.zeros(horizonte + 1)     # respuesta de ln M
    d = np.zeros(horizonte + 1)     # respuesta de Δln M
    for t in range(horizonte + 1):
        previo = x[t - 1] if t >= 1 else 0.0
        val = a0 * previo + th * (1.0 if t >= 1 else 0.0) + b.get(t, 0.0)
        val += sum(ak * d[t - k] for k, ak in a.items() if t - k >= 0)
        d[t] = val
        x[t] = previo + val
    return pd.Series(x, index=pd.RangeIndex(0, horizonte + 1, name="meses tras la subida"))


def efecto_total(modelo: ModeloEstimado) -> float:
    """Multiplicador total Σβ / (1 - Σα): efecto acumulado sobre ln M (≈ % de nivel)."""
    m = modelo.spec.agregado
    p = modelo.params
    suma_a = sum(p[f"d_ln{m}_lag{k}"] for k in modelo.spec.retardos_dlnM)
    suma_b = sum(p["d_eur" if j == 0 else f"d_eur_lag{j}"] for j in modelo.spec.retardos_deur)
    return float(suma_b / (1 - suma_a))


def retardo_medio(mult: pd.Series) -> tuple[float, pd.Series]:
    """Retardo medio como en el TFG: media de los periodos ponderada por |m_j|.

    Se usa la serie de multiplicadores tal como se pasa (truncada en el horizonte
    elegido). Devuelve el retardo medio y los pesos en %.
    """
    mult = mult[mult.index >= 1]
    pesos = mult.abs() / mult.abs().sum() * 100
    return float((pesos.index.to_numpy() * pesos.to_numpy() / 100).sum()), pesos


def retardo_medio_exacto(modelo: ModeloEstimado) -> float:
    """Retardo medio exacto (horizonte infinito) del polinomio racional B(L)/A(L).

    Retardo medio = B'(1)/B(1) − A'(1)/A(1). No estaba en el TFG: se ofrece como
    comprobación del cálculo truncado.
    """
    m = modelo.spec.agregado
    p = modelo.params
    a = {k: p[f"d_ln{m}_lag{k}"] for k in modelo.spec.retardos_dlnM}
    b = {j: p["d_eur" if j == 0 else f"d_eur_lag{j}"] for j in modelo.spec.retardos_deur}
    B1, dB1 = sum(b.values()), sum(j * bj for j, bj in b.items())
    A1, dA1 = 1 - sum(a.values()), -sum(k * ak for k, ak in a.items())
    return float(dB1 / B1 - dA1 / A1)


def tabla_coeficientes(modelo: ModeloEstimado) -> pd.DataFrame:
    """Tabla de coeficientes compacta (estimador, error estándar, t, p-valor)."""
    r = modelo.res
    return pd.DataFrame({
        "Estimador": r.params, "Error típico": r.bse, "t": r.tvalues, "p-valor": r.pvalues,
    })


def resumen_modelo(modelo: ModeloEstimado) -> pd.Series:
    """Indicadores de ajuste y diagnóstico del modelo."""
    r = modelo.res
    return pd.Series({
        "Observaciones": int(r.nobs),
        "R²": r.rsquared,
        "R² ajustado": r.rsquared_adj,
        "Ljung-Box Q(12)": modelo.lb_stat,
        "p-valor Ljung-Box": modelo.lb_pvalor,
        "AIC": r.aic,
    })
