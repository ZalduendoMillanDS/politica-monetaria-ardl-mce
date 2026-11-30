"""Ciclo mensual de producción.

Cada vez que llega un mes nuevo de datos se ejecuta ``paso_mensual``:

1. **Contrastes**: se repiten los del TFG con toda la información disponible hasta
   ese mes (ADF, Engle-Granger, Granger, Bounds Test, significación del Euríbor).
2. **Decisión**: para cada agregado se elige el modelo con la misma lógica del TFG
   - Bounds Test detecta cointegración  → **MCE**
   - si no, Euríbor significativo         → **ARDL en incrementos**
   - si no                                 → **ARI** (solo inercia del agregado)
3. **Reestimación** del modelo elegido y de los indicadores clave del TFG
   (efecto a largo plazo, velocidad de ajuste, efecto total, retardo medio).
4. **Predicción** a 1–12 meses con bandas, para tres enfoques:
   - *adaptativo*: el modelo que se acaba de elegir y reestimar,
   - *congelado*: la especificación del TFG con los parámetros fijados en una
     fecha (el modelo "estático" que no se desplaza en el tiempo),
   - *ingenuo*: paseo aleatorio con deriva, como referencia mínima.
5. **Alertas**: cambios de modelo, pérdida de exogeneidad, autocorrelación,
   inestabilidad de parámetros y sorpresas en el dato publicado.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import breaks_cusumolsresid

from . import contrastes as C
from . import modelos as M
from .datos import AGREGADOS
from .prediccion import estimar_modelo_euribor, prediccion_ingenua, simular

METODOS = ("adaptativo", "congelado", "ingenuo")


# =============================================================================
#  1. Contrastes del mes
# =============================================================================
def contrastes_del_mes(df: pd.DataFrame, cfg: dict) -> dict:
    """Repite los contrastes del TFG sobre la muestra disponible."""
    cc = cfg["contrastes"]
    out: dict = {"n_obs": len(df)}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for col, tend in cc["adf_tendencia"].items():
            r = C.adf(df[col], tend, cc["adf_criterio"])
            out[f"adf_p_{col}"] = float(r.pvalue)
        eg = C.tabla_engle_granger(df, cc["engle_granger_retardos"])
        for m in AGREGADOS:
            out[f"eg_p_{m}"] = float(eg["p-valor"].iloc[AGREGADOS.index(m)])
            _, out[f"granger_p_{m}"] = C.granger_no_causa(df, f"d_ln{m}", "d_eur", cc["granger_retardos"])
            b = M.bounds_test(df, M.Especificacion.desde_config(cfg, m, "mce"), cc["bounds_criticos"]["caso_III"])
            out[f"bounds_F_{m}"], out[f"bounds_{m}"] = b["F"], b["conclusion"]
            s = M.significacion_euribor(df, M.Especificacion.desde_config(cfg, m, "ardl"))
            out[f"eur_F_{m}"], out[f"eur_p_{m}"] = s["F"], s["p_valor"]
    return out


# =============================================================================
#  2. Decisión (regla del TFG)
# =============================================================================
def decidir_modelo(contr: dict, agregado: str, alpha: float = 0.05) -> tuple[str, str]:
    """Elige MCE / ARDL / ARI con la misma lógica que el TFG y explica el motivo."""
    F, concl = contr[f"bounds_F_{agregado}"], contr[f"bounds_{agregado}"]
    p_eur = contr[f"eur_p_{agregado}"]
    if concl == "cointegración":
        return "mce", f"Bounds F = {F:.2f} > límite superior → cointegración → MCE"
    if p_eur < alpha:
        return "ardl", f"Bounds F = {F:.2f} ({concl}); Euríbor significativo (p = {p_eur:.3f}) → ARDL en incrementos"
    return "ari", f"Bounds F = {F:.2f} ({concl}); Euríbor no significativo (p = {p_eur:.3f}) → ARI"


# =============================================================================
#  3. Indicadores del TFG
# =============================================================================
def indicadores_tfg(df: pd.DataFrame, cfg: dict) -> dict:
    """Reestima los dos modelos de M1 del TFG y devuelve sus números clave."""
    mce = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "mce"))
    ardl = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "ardl"))
    ef = M.efectos_mce(mce)
    mult = M.multiplicadores(ardl, cfg["modelos"]["multiplicadores_horizonte"])
    rm, _ = M.retardo_medio(mult)
    return {
        "M1_efecto_lp": ef["efecto_largo_plazo"],
        "M1_efecto_lp_se": ef["efecto_largo_plazo_se"],
        "M1_velocidad": ef["velocidad_ajuste"],
        "M1_impacto": ef["efecto_impacto"],
        "M1_efecto_total_ardl": M.efecto_total(ardl),
        "M1_retardo_medio": rm,
        "M1_retardo_medio_exacto": M.retardo_medio_exacto(ardl),
        "M1_b2_p": float(ardl.res.pvalues["d_eur_lag2"]),
    }


# =============================================================================
#  4–5. Paso mensual completo
# =============================================================================
@dataclass
class ModelosCongelados:
    """Modelos del TFG con parámetros fijos (estimados una sola vez)."""
    fecha: pd.Timestamp
    modelos: dict
    euribor: object

    @classmethod
    def estimar(cls, df: pd.DataFrame, cfg: dict) -> "ModelosCongelados":
        tfg = cfg["modelos"]["modelo_tfg"]
        modelos = {m: M.estimar(df, M.Especificacion.desde_config(cfg, m, tfg[m])) for m in AGREGADOS}
        eur = estimar_modelo_euribor(df, tuple(cfg["produccion"]["euribor_ar_retardos"]))
        return cls(df.index[-1], modelos, eur)


@dataclass
class ResultadoMes:
    origen: pd.Timestamp
    contrastes: dict
    decisiones: dict
    indicadores: dict
    modelos: dict
    predicciones: pd.DataFrame
    alertas: list = field(default_factory=list)


def _cusum_p(modelo: M.ModeloEstimado) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(breaks_cusumolsresid(modelo.resid.to_numpy(), ddof=int(modelo.res.df_model) + 1)[1])


def _tabla_predicciones(preds: dict, metodo: str, origen: pd.Timestamp) -> pd.DataFrame:
    filas = []
    for serie, tabla in preds.items():
        t = tabla.copy()
        t["serie"], t["metodo"], t["origen"] = serie, metodo, origen
        t["h"] = np.arange(1, len(t) + 1)
        filas.append(t.reset_index())
    return pd.concat(filas, ignore_index=True)


def paso_mensual(
    df: pd.DataFrame,
    cfg: dict,
    congelados: ModelosCongelados,
    euribor_conocido: pd.Series | None = None,
    n_sim: int | None = None,
    decisiones_previas: dict | None = None,
    contrastes_previos: dict | None = None,
) -> ResultadoMes:
    """Ejecuta el ciclo completo con los datos disponibles hasta ``df.index[-1]``."""
    pc, alpha = cfg["produccion"], cfg["contrastes"]["alpha"]
    n_sim = pc["n_simulaciones"] if n_sim is None else n_sim
    origen = df.index[-1]

    contr = contrastes_del_mes(df, cfg)
    decisiones, modelos = {}, {}
    for m in AGREGADOS:
        tipo, motivo = decidir_modelo(contr, m, alpha)
        decisiones[f"{m}_modelo"], decisiones[f"{m}_motivo"] = tipo, motivo
        modelos[m] = M.estimar(df, M.Especificacion.desde_config(cfg, m, tipo))
    indic = indicadores_tfg(df, cfg)
    for m in AGREGADOS:
        indic[f"{m}_lb_p"] = modelos[m].lb_pvalor
        indic[f"{m}_cusum_p"] = _cusum_p(modelos[m])
        indic[f"{m}_r2"] = modelos[m].res.rsquared

    # --- predicciones ---------------------------------------------------------
    kw = dict(horizonte=pc["horizonte"], n_sim=n_sim, semilla=pc["semilla"],
              euribor_conocido=euribor_conocido, cuantiles=tuple(pc["cuantiles"]))
    eur_mod = estimar_modelo_euribor(df, tuple(pc["euribor_ar_retardos"]))
    tablas = [
        _tabla_predicciones(simular(df, modelos, eur_mod, **kw), "adaptativo", origen),
        _tabla_predicciones(simular(df, congelados.modelos, congelados.euribor, **kw), "congelado", origen),
    ]
    ing = {m: prediccion_ingenua(df, m, pc["horizonte"]).to_frame("punto") for m in AGREGADOS}
    tablas.append(_tabla_predicciones(ing, "ingenuo", origen))
    preds = pd.concat(tablas, ignore_index=True)

    # --- alertas --------------------------------------------------------------
    alertas = []
    # Raíz unitaria en diferencias: se avisa solo cuando cambia el estado respecto al mes anterior
    # (en Python el ADF de Δln M2 y Δln M3 queda cerca del 5 % durante toda la muestra; ver CAMBIOS.md)
    no_estac = {c for c in cfg["contrastes"]["adf_tendencia"] if c.startswith("d_") and contr[f"adf_p_{c}"] > alpha}
    antes = None if contrastes_previos is None else {
        c for c in cfg["contrastes"]["adf_tendencia"] if c.startswith("d_") and contrastes_previos[f"adf_p_{c}"] > alpha}
    nuevas = no_estac if antes is None else no_estac - antes
    recuperadas = set() if antes is None else antes - no_estac
    if nuevas:
        alertas.append(("raiz_unitaria", "ADF no rechaza raíz unitaria en diferencias: "
                        + ", ".join(C.NOMBRES[c] for c in sorted(nuevas))))
    if recuperadas:
        alertas.append(("raiz_unitaria", "ADF vuelve a rechazar raíz unitaria en diferencias: "
                        + ", ".join(C.NOMBRES[c] for c in sorted(recuperadas))))
    for m in AGREGADOS:
        if contr[f"granger_p_{m}"] < alpha:
            alertas.append(("exogeneidad", f"Δln {m} causa en sentido de Granger al Euríbor (p = {contr[f'granger_p_{m}']:.3f})"))
        if indic[f"{m}_lb_p"] < alpha:
            alertas.append(("autocorrelacion", f"{m}: Ljung-Box rechaza ausencia de autocorrelación (p = {indic[f'{m}_lb_p']:.3f})"))
        if indic[f"{m}_cusum_p"] < alpha:
            alertas.append(("estabilidad", f"{m}: CUSUM rechaza estabilidad de parámetros (p = {indic[f'{m}_cusum_p']:.3f})"))
        if decisiones_previas and decisiones_previas.get(f"{m}_modelo") not in (None, decisiones[f"{m}_modelo"]):
            alertas.append(("cambio_modelo", f"{m}: {decisiones_previas[f'{m}_modelo'].upper()} → {decisiones[f'{m}_modelo'].upper()}"))

    return ResultadoMes(origen, contr, decisiones, indic, modelos, preds, alertas)


# =============================================================================
#  Registro de varias ejecuciones mensuales
# =============================================================================
@dataclass
class Registro:
    contrastes: pd.DataFrame
    decisiones: pd.DataFrame
    indicadores: pd.DataFrame
    predicciones: pd.DataFrame
    alertas: pd.DataFrame

    def guardar(self, carpeta, prefijo: str) -> None:
        from pathlib import Path
        carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)
        for nombre in ("contrastes", "decisiones", "indicadores", "predicciones", "alertas"):
            getattr(self, nombre).to_csv(carpeta / f"{prefijo}_{nombre}.csv", float_format="%.8g")

    def anadir(self, otro: "Registro") -> "Registro":
        """Concatena un registro posterior (los meses ya registrados no se reescriben)."""
        nuevos = otro.decisiones.index.difference(self.decisiones.index)
        sel = lambda d: d[d.index.isin(nuevos)]

        def unir(a, b, **kw):
            partes = [x for x in (a, b) if len(x)]
            return pd.concat(partes, **kw) if partes else a

        return Registro(
            unir(self.contrastes, sel(otro.contrastes)),
            unir(self.decisiones, sel(otro.decisiones)),
            unir(self.indicadores, sel(otro.indicadores)),
            unir(self.predicciones, otro.predicciones[otro.predicciones["origen"].isin(nuevos)], ignore_index=True),
            unir(self.alertas, otro.alertas[otro.alertas["origen"].isin(nuevos)], ignore_index=True),
        )

    @staticmethod
    def existe(carpeta, prefijo: str) -> bool:
        from pathlib import Path
        return (Path(carpeta) / f"{prefijo}_decisiones.csv").exists()

    @classmethod
    def cargar(cls, carpeta, prefijo: str) -> "Registro":
        from pathlib import Path
        carpeta = Path(carpeta)
        leer = lambda n, **kw: pd.read_csv(carpeta / f"{prefijo}_{n}.csv", **kw)
        idx = dict(index_col="origen", parse_dates=["origen"])
        return cls(
            leer("contrastes", **idx), leer("decisiones", **idx), leer("indicadores", **idx),
            leer("predicciones", index_col=0, parse_dates=["fecha", "origen"]),
            leer("alertas", index_col=0, parse_dates=["origen"]),
        )


def _sorpresa(preds_previas: pd.DataFrame, df: pd.DataFrame, origen: pd.Timestamp) -> list:
    """¿Ha caído el dato recién publicado fuera de la banda del 90 % prevista el mes anterior?"""
    alertas = []
    p = preds_previas[(preds_previas["metodo"] == "adaptativo") & (preds_previas["h"] == 1)]
    for m in AGREGADOS:
        fila = p[(p["serie"] == m) & (p["fecha"] == origen)]
        if fila.empty or "q05" not in fila:
            continue
        real = df.loc[origen, f"ln{m}"]
        lo, hi = fila["q05"].iloc[0], fila["q95"].iloc[0]
        if not lo <= real <= hi:
            dif = (real - fila["punto"].iloc[0]) * 100
            lado = "por encima" if dif > 0 else "por debajo"
            alertas.append(("sorpresa", f"{m}: el dato publicado queda un {abs(dif):.2f} % {lado} de lo previsto "
                                        f"el mes anterior, fuera de la banda del 90 %"))
    return alertas


def ejecutar_periodo(
    df: pd.DataFrame,
    origenes: pd.DatetimeIndex,
    cfg: dict,
    congelados: ModelosCongelados,
    euribor_adelantado: pd.Series | None = None,
    n_sim: int | None = None,
    progreso: bool = True,
    previo: "Registro | None" = None,
) -> Registro:
    """Ejecuta ``paso_mensual`` en cada origen como si fuera el último mes disponible.

    Para cada origen solo se usan datos hasta esa fecha (pseudo-tiempo real). En el
    último origen se puede usar el Euríbor ya publicado de meses posteriores.
    ``previo`` permite continuar un registro existente (decisiones y predicciones
    del último mes ya ejecutado) para detectar cambios de modelo y sorpresas.
    """
    filas_c, filas_d, filas_i, preds, alertas = [], [], [], [], []
    previas, preds_prev, contr_prev = None, None, None
    if previo is not None and len(previo.decisiones):
        ult = previo.decisiones.index.max()
        previas = previo.decisiones.loc[ult].to_dict()
        contr_prev = previo.contrastes.loc[ult].to_dict()
        preds_prev = previo.predicciones[previo.predicciones["origen"] == ult]
    for i, origen in enumerate(origenes):
        df_t = df[df.index <= origen]
        conocido = euribor_adelantado if (euribor_adelantado is not None and origen == df.index[-1]) else None
        r = paso_mensual(df_t, cfg, congelados, conocido, n_sim, previas, contr_prev)
        if preds_prev is not None:
            r.alertas.extend(_sorpresa(preds_prev, df_t, origen))
        filas_c.append({"origen": origen, **r.contrastes})
        filas_d.append({"origen": origen, **r.decisiones})
        filas_i.append({"origen": origen, **r.indicadores})
        preds.append(r.predicciones)
        alertas += [{"origen": origen, "tipo": t, "mensaje": msg} for t, msg in r.alertas]
        previas, preds_prev, contr_prev = r.decisiones, r.predicciones, r.contrastes
        if progreso and (i % 12 == 0 or i == len(origenes) - 1):
            print(f"  {origen:%Y-%m}  M1={r.decisiones['M1_modelo'].upper():5s} "
                  f"M2={r.decisiones['M2_modelo'].upper():5s} M3={r.decisiones['M3_modelo'].upper():5s}  "
                  f"({i + 1}/{len(origenes)})")
    return Registro(
        pd.DataFrame(filas_c).set_index("origen"),
        pd.DataFrame(filas_d).set_index("origen"),
        pd.DataFrame(filas_i).set_index("origen"),
        pd.concat(preds, ignore_index=True),
        pd.DataFrame(alertas, columns=["origen", "tipo", "mensaje"]),
    )
