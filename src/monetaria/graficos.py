"""Figuras de los cuadernos.

- Las figuras del TFG conservan el estilo del cuaderno original.
- Las figuras de producción usan una paleta fija por enfoque (validada para
  daltonismo): adaptativo = azul, congelado = naranja, ingenuo = turquesa.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from .datos import AGREGADOS

# --- Paleta de producción ----------------------------------------------------
COLOR_METODO = {"adaptativo": "#257de0", "congelado": "#f47230", "ingenuo": "#00b894"}
ETIQUETA_METODO = {"adaptativo": "Adaptativo (contrastes y reestimación mensual)",
                   "congelado": "Congelado (modelo estático del TFG)",
                   "ingenuo": "Ingenuo (paseo aleatorio con deriva)"}
COLOR_MODELO = {"mce": "#6a4ce2", "ardl": "#ee7fac", "ari": "#008a17"}
TINTA, TINTA_2, REJILLA, EJE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
AZUL_BANDAS = ("#cce3fd", "#9dc8f7")            # 90 % y 50 % (rampa azul)
CRITICO = "#dc3c3d"


def estilo_produccion() -> None:
    """Rejilla y ejes discretos para las figuras de producción."""
    plt.rcParams.update({
        "axes.edgecolor": EJE, "axes.linewidth": 0.8, "axes.grid": True,
        "grid.color": REJILLA, "grid.linestyle": "-", "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2, "ytick.color": TINTA_2,
        "axes.titlecolor": TINTA, "axes.titlesize": 11, "axes.titleweight": "semibold",
        "legend.frameon": False, "legend.fontsize": 8.5, "font.size": 9.5,
    })


# =============================================================================
#  Figuras del TFG (estilo original)
# =============================================================================
def series_temporales(df: pd.DataFrame):
    fig, axes = plt.subplots(2, 2, figsize=(14, 8))
    fig.suptitle("Series temporales — Eurozona (2003–2024)", fontsize=13)
    series = {"Euríbor 6m (%)": df["euribor"], "M1 (millones €)": df["M1"],
              "M2 (millones €)": df["M2"], "M3 (millones €)": df["M3"]}
    colores = ["#c8a44e", "#2dd4bf", "#a855f7", "#ef4444"]
    for ax, (titulo, serie), color in zip(axes.flat, series.items(), colores):
        ax.plot(serie.index, serie.values, color=color, linewidth=1.2)
        ax.set_title(titulo, fontsize=10)
        ax.tick_params(axis="x", rotation=30, labelsize=8)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M" if x > 1e5 else f"{x:.2f}"))
        ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    return fig


# Subperiodos descritos en el texto del TFG (las etiquetas del cuaderno original
# estaban desplazadas un tramo; aquí coinciden con la descripción).
SUBPERIODOS = [
    ("2003-02", "2008-01", "Expansión moderada"),
    ("2008-01", "2014-01", "Crisis financiera y deuda soberana"),
    ("2014-01", "2020-01", "QE y tipos negativos"),
    ("2020-01", "2022-01", "COVID — expansión masiva"),
    ("2022-01", "2024-09", "Endurecimiento monetario"),
]


def variacion_m3(df: pd.DataFrame):
    dm3 = df["M3"].pct_change() * 100
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(dm3.index, dm3.values, color="#c8a44e", linewidth=0.9)
    ax.axhline(0, color="#5c5952", linewidth=0.6, linestyle="--")
    ax.set_title("Variación mensual de M3 (%)", fontsize=11)
    ax.set_ylabel("%")
    ax.grid(True, linestyle="--", alpha=0.4)
    colores = ["#2dd4bf", "#ef4444", "#a855f7", "#c8a44e", "#f97316"]
    for (ini, fin, etiqueta), col in zip(SUBPERIODOS, colores):
        ax.axvspan(pd.Timestamp(ini), pd.Timestamp(fin), alpha=0.25, color=col, label=etiqueta)
    ax.legend(fontsize=7, loc="upper left")
    plt.tight_layout()
    return fig


def correlogramas(resultados: dict, nombres: dict, titulo: str):
    """FAC y FACP de varias series en una sola figura (una fila por serie)."""
    n = len(resultados)
    fig, axes = plt.subplots(n, 2, figsize=(12, 2.4 * n), squeeze=False)
    fig.suptitle(titulo, fontsize=12)
    for fila, (col, r) in zip(axes, resultados.items()):
        lags = np.arange(1, len(r["fac"]))
        for ax, vals, etiqueta in zip(fila, [r["fac"][1:], r["facp"][1:]], ["FAC", "FACP"]):
            ax.bar(lags, vals, color="#c8a44e", alpha=0.8, width=0.4)
            ax.axhline(r["banda"], color="#ef4444", linestyle="--", linewidth=0.8)
            ax.axhline(-r["banda"], color="#ef4444", linestyle="--", linewidth=0.8)
            ax.axhline(0, color="#2a2a32", linewidth=0.5)
            ax.set_title(f"{etiqueta} — {nombres.get(col, col)}", fontsize=9)
            ax.set_xticks(lags)
            ax.set_ylim(-1.05, 1.05)
            ax.grid(True, linestyle="--", alpha=0.3)
    plt.tight_layout()
    return fig


def diagnostico_mce(modelo, efectos: dict):
    m = modelo.spec.agregado
    p = modelo.params
    a0, th, mu = p[f"ln{m}_lag1"], p["eur_lag1"], p["const"]
    ln_eq = (-mu / a0) + (-th / a0) * modelo.X["eur_lag1"]
    ect = modelo.X[f"ln{m}_lag1"] - ln_eq
    fechas = modelo.y.index

    fig, axes = plt.subplots(3, 1, figsize=(13, 10))
    fig.suptitle(f"Diagnóstico del modelo MCE — Δ ln {m}", fontsize=12)
    axes[0].plot(fechas, modelo.y.values, color="#5c5952", linewidth=1, label="Real", alpha=0.8)
    axes[0].plot(fechas, modelo.res.fittedvalues, color="#c8a44e", linewidth=1.4, label="Ajustado")
    axes[0].axhline(0, color="#2a2a32", linewidth=0.5, linestyle="--")
    axes[0].set_title(f"Valores reales vs ajustados (Δ ln {m})", fontsize=10)
    axes[0].legend(fontsize=9)

    sigma = modelo.resid.std()
    axes[1].plot(fechas, modelo.resid, color="#2dd4bf", linewidth=1)
    axes[1].axhline(0, color="#ef4444", linewidth=0.8, linestyle="--")
    axes[1].axhline(2 * sigma, color="#5c5952", linewidth=0.6, linestyle=":", label="±2σ")
    axes[1].axhline(-2 * sigma, color="#5c5952", linewidth=0.6, linestyle=":")
    axes[1].fill_between(fechas, -2 * sigma, 2 * sigma, alpha=0.04, color="#2dd4bf")
    axes[1].set_title("Residuos del modelo MCE", fontsize=10)
    axes[1].legend(fontsize=9)

    axes[2].plot(fechas, ect, color="#a855f7", linewidth=1.2)
    axes[2].axhline(0, color="#ef4444", linewidth=0.8, linestyle="--", label="Equilibrio largo plazo")
    axes[2].fill_between(fechas, ect, 0, where=ect > 0, alpha=0.12, color="#ef4444", label=f"{m} por encima del equilibrio")
    axes[2].fill_between(fechas, ect, 0, where=ect < 0, alpha=0.12, color="#2dd4bf", label=f"{m} por debajo del equilibrio")
    axes[2].set_title(f"Término de corrección del error  |  velocidad ajuste = {efectos['velocidad_ajuste']:.4f}/mes  |  "
                      f"efecto LP = {efectos['efecto_largo_plazo']:.4f}", fontsize=9)
    axes[2].legend(fontsize=8)
    for ax in axes:
        ax.grid(True, linestyle="--", alpha=0.35)
    plt.tight_layout()
    return fig


def distribucion_retardo(pesos: pd.Series, retardo_medio: float):
    fig, ax = plt.subplots(figsize=(10, 4))
    x = pesos.index.to_numpy()
    ax.plot(x, pesos.values, color="#c8a44e", linewidth=2, marker="o", markersize=4)
    ax.fill_between(x, pesos.values, alpha=0.08, color="#c8a44e")
    ax.axvline(retardo_medio, color="#ef4444", linestyle="--", linewidth=1.2, label=f"Retardo medio = {retardo_medio:.1f} meses")
    ax.set_title("Distribución del efecto del Euríbor sobre la tasa de crecimiento de M1\n"
                 "(peso relativo por periodo — modelo ARDL en incrementos)", fontsize=10)
    ax.set_xlabel("Meses tras el shock")
    ax.set_ylabel("Peso relativo del efecto (%)")
    ax.set_xticks(x)
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    return fig


def respuesta_dinamica(mce, ardl, retardo_medio_tfg: float | None = None, horizonte_corto: int = 24,
                       anos_largo: int = 30):
    """Respuesta de M1 a una subida permanente de 1 pp del Euríbor según los dos modelos del TFG.

    Izquierda: modelo en incrementos (aportación de cada mes y efecto acumulado).
    Derecha: MCE, con la convergencia lenta hacia el efecto a largo plazo.
    """
    from .modelos import efecto_total, multiplicadores, respuesta_mce

    estilo_produccion()
    pct = lambda v: (np.exp(v) - 1) * 100          # log → % exacto del nivel
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5), gridspec_kw={"width_ratios": [1, 1.25]})

    # --- Corto plazo: ARDL en incrementos ------------------------------------
    mult = multiplicadores(ardl, horizonte_corto)
    acum = pct(mult.cumsum())
    total = pct(efecto_total(ardl))
    ax1.bar(mult.index, mult.values * 100, color="#9dc8f7", width=0.7, label="Aportación de cada mes")
    ax1.plot(acum.index, acum.values, color="#257de0", linewidth=2.2, marker="o", markersize=3.5,
             label="Efecto acumulado sobre el nivel")
    ax1.axhline(total, color=TINTA_2, linewidth=0.9)
    ax1.text(horizonte_corto, total - abs(total) * 0.03, f"efecto total {total:.1f} %".replace(".", ","),
             ha="right", va="top", fontsize=8.5, color=TINTA)
    ax1.set_ylim(total * 1.15, abs(total) * 0.06)
    if retardo_medio_tfg is not None:
        ax1.axvline(retardo_medio_tfg, color=TINTA_2, linewidth=0.9)
        ax1.text(retardo_medio_tfg + 0.3, total * 0.45, f"retardo medio\n{retardo_medio_tfg:.1f} meses".replace(".", ","),
                 fontsize=8.5, color=TINTA, va="center")
    ax1.axhline(0, color=EJE, linewidth=0.8)
    ax1.set_title("Corto plazo — modelo ARDL en incrementos", loc="left")
    ax1.set_xlabel("Meses tras la subida")
    ax1.set_ylabel("Efecto sobre el nivel de M1 (%)")
    ax1.legend(loc="center right", fontsize=8)

    # --- Largo plazo: MCE ----------------------------------------------------
    resp = respuesta_mce(mce, anos_largo * 12)
    anos = resp.index / 12
    r = pct(resp)
    lp = pct(efecto_largo := float(-mce.params["eur_lag1"] / mce.params["lnM1_lag1"]))
    ax2.plot(anos, r.values, color="#257de0", linewidth=2.2, label="Respuesta del nivel de M1")
    ax2.axhline(lp, color=TINTA_2, linewidth=0.9)
    ax2.text(anos_largo, lp, f"efecto a largo plazo {lp:.0f} %".replace(".", ","), ha="right", va="bottom",
             fontsize=8.5, color=TINTA)
    for meses in (0, 12, 60, 120):
        v = r.iloc[meses]
        etiqueta = "impacto" if meses == 0 else f"{meses // 12} {'año' if meses == 12 else 'años'}"
        ax2.plot(meses / 12, v, "o", color="#257de0", markersize=5, markeredgecolor="white", markeredgewidth=1.5)
        ax2.annotate(f"{etiqueta}: {v:.1f} %".replace(".", ","), (meses / 12, v), xytext=(8, 6),
                     textcoords="offset points", fontsize=8.5, color=TINTA)
    ax2.axhline(0, color=EJE, linewidth=0.8)
    ax2.set_xlim(-0.5, anos_largo)
    ax2.set_ylim(lp * 1.12, 2)
    ax2.set_title("Largo plazo — modelo de corrección del error (MCE)", loc="left")
    ax2.set_xlabel("Años tras la subida")
    ax2.set_ylabel("Efecto sobre el nivel de M1 (%)")

    fig.suptitle("Respuesta de M1 a una subida permanente de 1 punto del Euríbor", fontsize=13, color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return fig


# =============================================================================
#  Figuras de producción
# =============================================================================
def _franja_modelos(ax, decisiones: pd.DataFrame, agregado: str):
    """Franja horizontal con el modelo elegido cada mes (con etiqueta de texto)."""
    tipos = decisiones[f"{agregado}_modelo"]
    fechas = tipos.index
    ancho = pd.Timedelta(days=31)
    for f, t in tipos.items():
        ax.axvspan(f, f + ancho, color=COLOR_MODELO[t], linewidth=0)
    # etiqueta en el centro de cada tramo continuo
    tramo = (tipos != tipos.shift()).cumsum()
    for _, grupo in tipos.groupby(tramo):
        if len(grupo) >= 4:
            centro = grupo.index[0] + (grupo.index[-1] - grupo.index[0]) / 2
            ax.text(centro, 0.5, grupo.iloc[0].upper(), ha="center", va="center", fontsize=8,
                    color="#ffffff", fontweight="semibold", transform=ax.get_xaxis_transform())
    ax.set_yticks([]); ax.set_ylabel(agregado, rotation=0, ha="right", va="center", color=TINTA)
    ax.grid(False)
    ax.set_xlim(fechas.min(), fechas.max() + ancho)


def evolucion_contrastes(reg, criticos: dict, fecha_tfg=None):
    """Bounds Test y modelo elegido mes a mes para cada agregado."""
    estilo_produccion()
    fig = plt.figure(figsize=(13, 8.5))
    gs = fig.add_gridspec(4, 1, height_ratios=[4, 0.45, 0.45, 0.45], hspace=0.25)
    ax = fig.add_subplot(gs[0])
    c = reg.contrastes
    ax.axhspan(criticos["inferior"], criticos["superior"], color="#efefef", zorder=0)
    ax.axhline(criticos["superior"], color=TINTA_2, linewidth=0.8)
    ax.axhline(criticos["inferior"], color=TINTA_2, linewidth=0.8)
    ax.text(c.index[0], (criticos["superior"] + criticos["inferior"]) / 2,
            f"  zona inconclusa [{criticos['inferior']}, {criticos['superior']}]: por encima → cointegración, "
            f"por debajo → no cointegración", fontsize=8, color=TINTA_2, va="center")
    for m, color in zip(AGREGADOS, ["#257de0", "#f47230", "#00b894"]):
        ax.plot(c.index, c[f"bounds_F_{m}"], color=color, linewidth=2, label=m)
        ax.annotate(m, (c.index[-1], c[f"bounds_F_{m}"].iloc[-1]), xytext=(6, 0), textcoords="offset points",
                    color=TINTA, fontsize=9, va="center")
    if fecha_tfg is not None:
        ax.axvline(pd.Timestamp(fecha_tfg), color=TINTA, linewidth=0.8)
        ax.text(pd.Timestamp(fecha_tfg), ax.get_ylim()[1], " fin muestra TFG", fontsize=8, color=TINTA, va="top")
    ymax = max(c[[f"bounds_F_{m}" for m in AGREGADOS]].max().max(), criticos["superior"]) * 1.12
    ax.set_ylim(0, ymax)
    ax.set_title("Bounds Test de Pesaran (Caso III) recalculado cada mes", loc="left")
    ax.set_ylabel("Estadístico F")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncols=3)
    ax.tick_params(labelbottom=False)
    for i, m in enumerate(AGREGADOS):
        axm = fig.add_subplot(gs[i + 1], sharex=ax)
        _franja_modelos(axm, reg.decisiones, m)
        if i < 2:
            axm.tick_params(labelbottom=False)
    fig.text(0.5, 0.005, "Modelo elegido cada mes:  MCE (cointegración) · ARDL en incrementos · ARI (sin Euríbor)",
             ha="center", fontsize=8.5, color=TINTA_2)
    return fig


def evolucion_pvalores(reg, alpha: float = 0.05):
    """p-valores de los contrastes de especificación a lo largo del tiempo."""
    estilo_produccion()
    c, ind = reg.contrastes, reg.indicadores
    paneles = [
        ("Exogeneidad (Granger, 18 retardos)\nH0: el agregado no causa al Euríbor", {m: c[f"granger_p_{m}"] for m in AGREGADOS}),
        ("Significación conjunta del Euríbor\nen el ARDL en incrementos", {m: c[f"eur_p_{m}"] for m in AGREGADOS}),
        ("ADF en diferencias\nH0: raíz unitaria", {m: c[f"adf_p_d_ln{m}"] for m in AGREGADOS}),
        ("Ljung-Box del modelo elegido\nH0: sin autocorrelación", {m: ind[f"{m}_lb_p"] for m in AGREGADOS}),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 7), sharex=True)
    for ax, (titulo, series) in zip(axes.flat, paneles):
        for (m, s), color in zip(series.items(), ["#257de0", "#f47230", "#00b894"]):
            ax.plot(s.index, s.values, color=color, linewidth=1.6, label=m)
        ax.axhline(alpha, color=CRITICO, linewidth=1)
        ax.text(s.index[0], alpha, f" α = {alpha}", color=CRITICO, fontsize=8, va="bottom")
        ax.set_title(titulo, fontsize=10)
        ax.set_ylim(0, 1)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.suptitle("¿Siguen valiendo los supuestos del TFG con cada dato nuevo?", fontsize=12, color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncols=3)
    return fig


def evolucion_indicadores(reg, valores_tfg: dict | None = None, fecha_tfg=None):
    """Indicadores clave del TFG reestimados cada mes."""
    estilo_produccion()
    ind = reg.indicadores
    fig, axes = plt.subplots(2, 2, figsize=(13, 7), sharex=True)
    paneles = [
        ("M1_efecto_lp", "Efecto a largo plazo θ* (MCE)\nbanda: ± 1,96 errores típicos (método delta)", 1),
        ("M1_velocidad", "Velocidad de ajuste −α₀ (MCE)", 1),
        ("M1_efecto_total_ardl", "Efecto total β₂/(1−Σα) (ARDL en incrementos)", 1),
        ("M1_retardo_medio", "Retardo medio (meses, horizonte de 13 meses)", 1),
    ]
    for ax, (col, titulo, _) in zip(axes.flat, paneles):
        ax.plot(ind.index, ind[col], color="#257de0", linewidth=2, label="Reestimado cada mes")
        if col == "M1_efecto_lp":
            se = ind["M1_efecto_lp_se"]
            ax.fill_between(ind.index, ind[col] - 1.96 * se, ind[col] + 1.96 * se, color=AZUL_BANDAS[0], linewidth=0)
        if valores_tfg and col in valores_tfg:
            ax.axhline(valores_tfg[col], color="#f47230", linewidth=1.4, label=f"TFG: {valores_tfg[col]:.4g}")
        if fecha_tfg is not None:
            ax.axvline(pd.Timestamp(fecha_tfg), color=TINTA, linewidth=0.8)
        ax.set_title(titulo, fontsize=10)
        ax.legend(loc="best", fontsize=8)
    fig.suptitle("Resultados del TFG (M1) recalculados con la información disponible cada mes", fontsize=12, color=TINTA)
    fig.tight_layout()
    return fig


def _interanual(tabla: pd.DataFrame, ln_hist: pd.Series, cols) -> pd.DataFrame:
    """Convierte niveles en log a crecimiento interanual (%) usando el dato real de hace 12 meses."""
    base = ln_hist.reindex(tabla.index - pd.DateOffset(months=12)).to_numpy()
    return pd.DataFrame({c: (tabla[c].to_numpy() - base) * 100 for c in cols}, index=tabla.index)


def abanico(df: pd.DataFrame, predicciones: pd.DataFrame, agregado: str, meses_historia: int = 48, ax=None,
            leyenda: bool = True):
    """Fan chart del crecimiento interanual previsto de un agregado."""
    estilo_produccion()
    if ax is None:
        fig, ax = plt.subplots(figsize=(11, 4.2))
    else:
        fig = ax.figure
    ln = df[f"ln{agregado}"]
    hist = (ln - ln.shift(12)).dropna() * 100
    hist = hist.iloc[-meses_historia:]
    ax.plot(hist.index, hist.values, color=TINTA, linewidth=1.8, label="Dato publicado")

    p = predicciones[predicciones["serie"] == agregado]
    ad = p[p["metodo"] == "adaptativo"].set_index("fecha")
    cols = ["punto", "q05", "q25", "q75", "q95"]
    g = _interanual(ad, ln, cols)
    # empalme visual con el último dato
    ult = pd.DataFrame({c: [hist.iloc[-1]] for c in cols}, index=[hist.index[-1]])
    g = pd.concat([ult, g])
    ax.fill_between(g.index, g["q05"], g["q95"], color=AZUL_BANDAS[0], linewidth=0, label="Banda 90 %")
    ax.fill_between(g.index, g["q25"], g["q75"], color=AZUL_BANDAS[1], linewidth=0, label="Banda 50 %")
    ax.plot(g.index, g["punto"], color=COLOR_METODO["adaptativo"], linewidth=2, linestyle="--", label=ETIQUETA_METODO["adaptativo"])
    for metodo in ("congelado", "ingenuo"):
        sub = p[p["metodo"] == metodo].set_index("fecha")
        if sub.empty:
            continue
        gm = pd.concat([ult[["punto"]], _interanual(sub, ln, ["punto"])])
        ax.plot(gm.index, gm["punto"], color=COLOR_METODO[metodo], linewidth=1.6, linestyle="--", label=ETIQUETA_METODO[metodo])
    ax.axhline(0, color=EJE, linewidth=0.8)
    ax.axvline(hist.index[-1], color=TINTA_2, linewidth=0.8)
    ax.annotate(f"{g['punto'].iloc[-1]:.1f} %", (g.index[-1], g["punto"].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", fontsize=9, color=TINTA, va="center")
    ax.set_title(f"{agregado}: crecimiento interanual observado y previsto (%)")
    ax.set_ylabel("% interanual")
    if leyenda:
        ax.legend(loc="upper left", fontsize=8)
    return fig


def abanico_euribor(df: pd.DataFrame, predicciones: pd.DataFrame, meses_historia: int = 48, ax=None,
                    leyenda: bool = True):
    estilo_produccion()
    if ax is None:
        fig, ax = plt.subplots(figsize=(11, 3.6))
    else:
        fig = ax.figure
    hist = df["euribor"].iloc[-meses_historia:]
    ax.plot(hist.index, hist.values, color=TINTA, linewidth=1.8, label="Dato publicado")
    e = predicciones[(predicciones["serie"] == "euribor") & (predicciones["metodo"] == "adaptativo")].set_index("fecha")
    ult = pd.DataFrame({c: [hist.iloc[-1]] for c in ["punto", "q05", "q25", "q75", "q95"]}, index=[hist.index[-1]])
    e = pd.concat([ult, e[["punto", "q05", "q25", "q75", "q95"]]])
    ax.fill_between(e.index, e["q05"], e["q95"], color=AZUL_BANDAS[0], linewidth=0, label="Banda 90 %")
    ax.fill_between(e.index, e["q25"], e["q75"], color=AZUL_BANDAS[1], linewidth=0, label="Banda 50 %")
    ax.plot(e.index, e["punto"], color=COLOR_METODO["adaptativo"], linewidth=2, linestyle="--", label="Proyección AR(1) en diferencias")
    ax.axvline(hist.index[-1], color=TINTA_2, linewidth=0.8)
    ax.set_title("Euríbor 6m: trayectoria usada para condicionar las predicciones (%)")
    if leyenda:
        ax.legend(loc="upper left", fontsize=8)
    return fig


def panel_prevision(df: pd.DataFrame, predicciones: pd.DataFrame, meses_historia: int = 36):
    """Panel 2×2 con la previsión de M1, M2, M3 y la trayectoria del Euríbor (portada del repositorio)."""
    estilo_produccion()
    fig, axes = plt.subplots(2, 2, figsize=(14, 8))
    for ax, m in zip(axes.flat[:3], AGREGADOS):
        abanico(df, predicciones, m, meses_historia, ax=ax, leyenda=False)
        ax.set_title(f"{m} — crecimiento interanual (%)")
    abanico_euribor(df, predicciones, meses_historia, ax=axes.flat[3], leyenda=False)
    axes.flat[3].set_title("Euríbor 6m (%) — trayectoria supuesta")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    ultimo = df.index[-1]
    fig.suptitle(f"Previsión a 12 meses con datos hasta {ultimo:%m/%Y}", fontsize=13, color=TINTA)
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    fig.legend(handles, labels, loc="lower center", ncols=3, fontsize=9)
    return fig


# Estilo de cada método en los gráficos de evaluación. El congelado se dibuja el último y
# discontinuo: cuando coincide con el adaptativo se ve una línea azul con trazos naranjas
# encima, en lugar de que una tape a la otra.
_ESTILO_EVAL = {
    "ingenuo": dict(linestyle=":", linewidth=1.8, zorder=2),
    "adaptativo": dict(linestyle="-", linewidth=2.6, zorder=3),
    "congelado": dict(linestyle=(0, (5, 3)), linewidth=1.6, zorder=4),
}
_NOMBRE_CORTO = {"adaptativo": "Adaptativo", "congelado": "Congelado (TFG)", "ingenuo": "Ingenuo"}


def real_vs_previsto(ev: pd.DataFrame, df: pd.DataFrame, agregado: str, h: int, ax=None):
    """Crecimiento interanual real frente al previsto h meses antes, por método.

    La leyenda incluye el RMSE de cada método en el periodo mostrado, y el pie la
    diferencia media entre adaptativo y congelado (si es muy pequeña, sus líneas se
    superponen porque la regla ha elegido el mismo modelo que el TFG).
    """
    estilo_produccion()
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 4))
    else:
        fig = ax.figure
    ln = df[f"ln{agregado}"]
    real = ((ln - ln.shift(12)) * 100).dropna()
    sub = ev[(ev["serie"] == agregado) & (ev["h"] == h)]
    inicio = sub["fecha"].min()
    real = real[real.index >= inicio - pd.DateOffset(months=6)]
    ax.plot(real.index, real.values, color=TINTA, linewidth=2.2, label="Dato publicado", zorder=5)
    puntos = {}
    for metodo in ("ingenuo", "adaptativo", "congelado"):
        s = sub[sub["metodo"] == metodo].set_index("fecha").sort_index()
        if s.empty:
            continue
        g = _interanual(s, ln, ["punto"])["punto"]
        puntos[metodo] = s["punto"]
        rmse = float(np.sqrt((s["error"] ** 2).mean())) if "error" in s else np.nan
        etiqueta = f"{_NOMBRE_CORTO[metodo]} — RMSE {rmse:.2f} %".replace(".", ",")
        ax.plot(g.index, g.values, color=COLOR_METODO[metodo], label=etiqueta, **_ESTILO_EVAL[metodo])
    if {"adaptativo", "congelado"} <= set(puntos):
        a, c = puntos["adaptativo"].align(puntos["congelado"], join="inner")
        dif = float((a - c).abs().mean() * 100)
        ax.text(0.99, 0.03, f"Diferencia media adaptativo–congelado: {dif:.3f} % del nivel".replace(".", ","),
                transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color=TINTA_2)
    ax.set_title(f"{agregado}: crecimiento interanual real vs. previsto {h} {'mes' if h == 1 else 'meses'} antes (%)")
    ax.set_ylabel("% interanual")
    ax.legend(loc="upper left", fontsize=8)
    return fig


def panel_evaluacion(ev: pd.DataFrame, df: pd.DataFrame, h: int = 1):
    """Los tres agregados, real frente a previsto, en una sola figura (portada del repositorio)."""
    estilo_produccion()
    fig, axes = plt.subplots(3, 1, figsize=(12, 11), sharex=True)
    for ax, m in zip(axes, AGREGADOS):
        real_vs_previsto(ev, df, m, h, ax=ax)
        ax.set_title(f"{m}: crecimiento interanual (%)")
    inicio = ev["fecha"].min()
    fig.suptitle(f"Predicción a {h} {'mes' if h == 1 else 'meses'} vista frente al dato publicado, "
                 f"desde {inicio:%m/%Y} (solo meses posteriores al TFG)", fontsize=12, color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    return fig


def rmse_movil_grafico(rm: pd.DataFrame, agregado: str, h: int):
    estilo_produccion()
    fig, ax = plt.subplots(figsize=(12, 3.6))
    for metodo in ("adaptativo", "congelado", "ingenuo"):
        if metodo in rm:
            ax.plot(rm.index, rm[metodo], color=COLOR_METODO[metodo], linewidth=1.8, label=ETIQUETA_METODO[metodo])
    ax.set_title(f"{agregado}: RMSE móvil de 12 meses, horizonte {h} (% del nivel)")
    ax.set_ylabel("RMSE (%)")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", fontsize=8)
    return fig
