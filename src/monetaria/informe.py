"""Informe mensual de producción en Markdown (se publica en outputs/ULTIMA_PREVISION.md)."""

from __future__ import annotations

import pandas as pd

from .datos import AGREGADOS

MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
NOMBRE_MODELO = {"mce": "MCE (corrección del error)", "ardl": "ARDL en incrementos", "ari": "ARI (sin Euríbor)"}


def num(x: float, d: int = 1) -> str:
    """Número con coma decimal (formato español)."""
    return f"{x:.{d}f}".replace(".", ",")


def prevision_interanual(df: pd.DataFrame, preds: pd.DataFrame, metodo: str = "adaptativo",
                         horizontes=(1, 3, 6, 12)) -> pd.DataFrame:
    """Crecimiento interanual previsto (%) con banda del 90 % para cada agregado y horizonte."""
    filas = []
    for m in AGREGADOS:
        p = preds[(preds["serie"] == m) & (preds["metodo"] == metodo) & (preds["h"].isin(horizontes))]
        for _, r in p.iterrows():
            base = df[f"ln{m}"].get(r["fecha"] - pd.DateOffset(months=12))
            if base is None or pd.isna(base):
                continue
            fila = {"Agregado": m, "Mes": r["fecha"].strftime("%Y-%m"), "h": int(r["h"]),
                    "Previsión (% interanual)": (r["punto"] - base) * 100}
            if "q05" in r and pd.notna(r["q05"]):
                fila["Banda 90 %"] = f"[{num((r['q05'] - base) * 100)} – {num((r['q95'] - base) * 100)}]"
            filas.append(fila)
    return pd.DataFrame(filas)


def _tabla_md(df: pd.DataFrame, decimales: int = 2) -> str:
    """Tabla Markdown sin dependencias externas."""
    cab = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    filas = []
    for _, r in df.iterrows():
        celdas = [num(v, decimales) if isinstance(v, float) else str(v) for v in r]
        filas.append("| " + " | ".join(celdas) + " |")
    return "\n".join([cab, sep, *filas])


def informe_markdown(reg, df: pd.DataFrame, euribor_adelantado: pd.Series | None = None,
                     fecha_ejecucion: str | None = None) -> str:
    origen = reg.decisiones.index.max()
    dec = reg.decisiones.loc[origen]
    con = reg.contrastes.loc[origen]
    ind = reg.indicadores.loc[origen]
    preds = reg.predicciones[reg.predicciones["origen"] == origen]
    alertas = reg.alertas[reg.alertas["origen"] == origen]
    fecha_ejecucion = fecha_ejecucion or pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC")

    l = [f"# Previsión de agregados monetarios — datos hasta {MESES[origen.month]} de {origen.year}", "",
         f"*Generado automáticamente el {fecha_ejecucion}. No es una recomendación de inversión.*", "",
         "## Datos", "",
         f"- Último mes con M1, M2 y M3 publicados: **{origen:%Y-%m}** ({int(con['n_obs'])} observaciones desde 2003).",
         f"- Último Euríbor 6m publicado: **{df['euribor'].index[-1] if euribor_adelantado is None or euribor_adelantado.empty else euribor_adelantado.index[-1]:%Y-%m}**"
         + ("" if euribor_adelantado is None or euribor_adelantado.empty else
            f" (se usa el dato observado de {', '.join(f'{d:%Y-%m}' for d in euribor_adelantado.index)} en lugar de proyectarlo)."),
         "", "## Modelo elegido este mes (regla de decisión del TFG)", "",
         "| Agregado | Modelo | Motivo |", "|---|---|---|"]
    for m in AGREGADOS:
        l.append(f"| {m} | {NOMBRE_MODELO[dec[f'{m}_modelo']]} | {dec[f'{m}_motivo']} |")
    l += ["", "## Contrastes", "",
          "| Agregado | Bounds F (Caso III) | Granger p (exogeneidad) | Euríbor p (ARDL) | Ljung-Box p | CUSUM p |",
          "|---|---|---|---|---|---|"]
    for m in AGREGADOS:
        l.append(f"| {m} | {con[f'bounds_F_{m}']:.2f} | {con[f'granger_p_{m}']:.3f} | {con[f'eur_p_{m}']:.3f} | "
                 f"{ind[f'{m}_lb_p']:.3f} | {ind[f'{m}_cusum_p']:.3f} |")
    l += ["", "## Resultados del TFG reestimados con los datos de este mes (M1)", "",
          f"- Efecto a largo plazo θ*: **{ind['M1_efecto_lp']:.4f}** (error típico {ind['M1_efecto_lp_se']:.4f})",
          f"- Velocidad de ajuste: **{ind['M1_velocidad']:.4f}** por mes",
          f"- Efecto impacto: **{ind['M1_impacto']:.5f}**",
          f"- Efecto total (ARDL en incrementos): **{ind['M1_efecto_total_ardl']:.4f}**",
          f"- Retardo medio: **{ind['M1_retardo_medio']:.2f}** meses (horizonte 13) · {ind['M1_retardo_medio_exacto']:.2f} (exacto)",
          "", "## Alertas", ""]
    if alertas.empty:
        l.append("Sin alertas este mes.")
    else:
        l += [f"- **{a.tipo}**: {a.mensaje}" for a in alertas.itertuples()]
    tabla = prevision_interanual(df, preds)
    l += ["", "## Previsión (crecimiento interanual, modelo adaptativo)", "", _tabla_md(tabla, 2) if not tabla.empty else "—",
          "", "![M1](figuras/prevision_M1.png)", "", "![Euríbor](figuras/prevision_euribor.png)", ""]
    return "\n".join(l)


# =============================================================================
#  Sección automática del README
# =============================================================================
MARCA_INICIO = "<!-- PREVISION:INICIO -->"
MARCA_FIN = "<!-- PREVISION:FIN -->"


def seccion_readme(reg, df: pd.DataFrame, fecha_ejecucion: str | None = None,
                   ev: pd.DataFrame | None = None) -> str:
    """Resumen de la última previsión para la portada del repositorio."""
    origen = reg.decisiones.index.max()
    dec = reg.decisiones.loc[origen]
    preds = reg.predicciones[reg.predicciones["origen"] == origen]
    alertas = reg.alertas[reg.alertas["origen"] == origen]
    fecha_ejecucion = fecha_ejecucion or pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
    tabla = prevision_interanual(df, preds, horizontes=(3, 6, 12))
    mes = lambda f: f"{MESES[f.month][:3]}-{f.year}"

    filas = {}
    ult = {m: (df[f"ln{m}"].iloc[-1] - df[f"ln{m}"].iloc[-13]) * 100 for m in AGREGADOS}
    filas[f"Último dato publicado ({mes(origen)})"] = {m: f"{num(ult[m])} %" for m in AGREGADOS}
    for h in (3, 6, 12):
        sub = tabla[tabla["h"] == h].set_index("Agregado")
        if sub.empty:
            continue
        objetivo = pd.Timestamp(sub["Mes"].iloc[0] + "-01")
        filas[f"Previsión a {h} meses ({mes(objetivo)})"] = {
            m: f"**{num(sub.loc[m, 'Previsión (% interanual)'])} %** {sub.loc[m, 'Banda 90 %'] if 'Banda 90 %' in sub else ''}"
            for m in AGREGADOS}
    filas["Modelo elegido este mes"] = {m: NOMBRE_MODELO[dec[f"{m}_modelo"]] for m in AGREGADOS}

    eur = preds[(preds["serie"] == "euribor") & (preds["metodo"] == "adaptativo")].sort_values("h")
    l = [f"### Previsión con datos hasta {MESES[origen.month]} de {origen.year}", "",
         "*Actualizado automáticamente por la tarea mensual. "
         "Crecimiento interanual de cada agregado; entre corchetes, banda del 90 %.*", "",
         "| | M1 | M2 | M3 |", "|---|---|---|---|"]
    l += [f"| {nombre} | " + " | ".join(v[m] for m in AGREGADOS) + " |" for nombre, v in filas.items()]
    if not eur.empty:
        l += ["", f"Trayectoria supuesta del Euríbor 6m: {num(df['euribor'].iloc[-1], 2)} % en "
                  f"{mes(origen)} → {num(eur['punto'].iloc[-1], 2)} % en {mes(eur['fecha'].iloc[-1])} "
                  "(AR(1) en diferencias; si ya hay Euríbor publicado de meses posteriores, se usa el dato real)."]
    l += ["", "![Previsión a 12 meses](outputs/figuras/prevision_panel.png)", ""]
    if alertas.empty:
        l.append("**Alertas este mes:** ninguna.")
    else:
        l.append("**Alertas este mes:** " + "; ".join(f"{a.mensaje}" for a in alertas.itertuples()) + ".")
    l += ["", "→ Informe completo: [`outputs/ULTIMA_PREVISION.md`](outputs/ULTIMA_PREVISION.md)"]
    if ev is not None and not ev.empty:
        l += ["", seccion_evaluacion(reg, ev)]
    return "\n".join(l)


def seccion_evaluacion(reg, ev: pd.DataFrame, horizontes=(1, 3, 6, 12)) -> str:
    """Precisión fuera de muestra: RMSE, cobertura y Diebold-Mariano (solo meses posteriores al TFG)."""
    from .monitorizacion import tabla_cobertura, tabla_diebold_mariano, tabla_rmse

    h1 = ev[(ev["h"] == 1) & ev["serie"].isin(AGREGADOS) & (ev["metodo"] == "adaptativo")]
    ini, fin = h1["fecha"].min(), h1["fecha"].max()
    mes = lambda f: f"{MESES[f.month][:3]}-{f.year}"
    cab = "| | " + " | ".join(f"{h} {'mes' if h == 1 else 'meses'}" for h in horizontes) + " |"
    sep = "|---|" + "---|" * len(horizontes)
    nombre = {"adaptativo": "Adaptativo", "congelado": "Congelado (TFG)", "ingenuo": "Ingenuo"}

    elegidos = "; ".join(
        f"{m}: " + ", ".join(f"{t.upper()} en {n} de {len(reg.decisiones)}"
                             for t, n in reg.decisiones[f"{m}_modelo"].value_counts().items())
        for m in AGREGADOS)
    l = [f"### Cómo ha predicho en producción ({mes(ini)} – {mes(fin)})", "",
         f"*Solo predicciones para meses posteriores al TFG: {len(h1) // len(AGREGADOS)} meses evaluados a 1 mes vista. "
         f"Modelo elegido por la regla del TFG en cada mes de producción: {elegidos}.*", "",
         "![Predicción a 1 mes frente al dato publicado](outputs/figuras/evaluacion_panel.png)", "",
         "**Error medio (RMSE, % del nivel del agregado).** En negrita, el menor de cada agregado y horizonte.", "",
         cab, sep]
    rmse = tabla_rmse(ev, horizontes)
    for m in AGREGADOS:
        if m not in rmse.index.get_level_values(0):
            continue
        bloque = rmse.loc[m]
        for metodo in ("adaptativo", "congelado", "ingenuo"):
            if metodo not in bloque.index:
                continue
            celdas = []
            for h in horizontes:
                v = bloque.loc[metodo, f"h={h}"] if f"h={h}" in bloque else float("nan")
                txt = "—" if pd.isna(v) else num(v, 2)
                minimo = num(bloque[f"h={h}"].min(), 2)       # empates al redondear: todos en negrita
                celdas.append(f"**{txt}**" if pd.notna(v) and txt == minimo else txt)
            l.append(f"| {m} · {nombre[metodo]} | " + " | ".join(celdas) + " |")

    l += ["", "**Cobertura de la banda del 90 %** (% de meses en que el dato real cayó dentro; lo ideal es ≈ 90 %).", "",
          cab, sep]
    cob = tabla_cobertura(ev, horizontes)
    for m in AGREGADOS:
        for metodo in ("adaptativo", "congelado"):
            if (m, metodo) in cob.index:
                fila = cob.loc[(m, metodo)]
                l.append(f"| {m} · {nombre[metodo]} | " + " | ".join(
                    "—" if pd.isna(fila.get(f"h={h}")) else f"{num(fila[f'h={h}'], 0)} %" for h in horizontes) + " |")

    l += ["", "**Contraste de Diebold-Mariano** (estadístico y p-valor). Negativo = el adaptativo comete menos error; "
          "en negrita, diferencias significativas al 5 %.", "", cab, sep]
    for ref in ("congelado", "ingenuo"):
        dm = tabla_diebold_mariano(ev, ref, horizontes)
        for m in AGREGADOS:
            celdas = []
            for h in horizontes:
                if (m, h) not in dm.index or pd.isna(dm.loc[(m, h), "DM"]):
                    celdas.append("n.d.")
                    continue
                d, p = dm.loc[(m, h), "DM"], dm.loc[(m, h), "p_valor"]
                txt = f"{num(d, 2)} (p = {num(p, 3)})"
                celdas.append(f"**{txt}**" if p < 0.05 else txt)
            l.append(f"| {m}: adaptativo vs. {nombre[ref][0].lower() + nombre[ref][1:]} | " + " | ".join(celdas) + " |")
    l += ["", "*n.d.: no disponible por falta de observaciones. Con pocos meses fuera de muestra, los resultados a "
              "6 y 12 meses deben leerse con prudencia; ganan fiabilidad con cada ejecución mensual.*"]
    return "\n".join(l)


def actualizar_readme(ruta, seccion: str) -> bool:
    """Sustituye el bloque entre las marcas PREVISION del README. Devuelve True si cambió."""
    from pathlib import Path
    ruta = Path(ruta)
    texto = ruta.read_text(encoding="utf-8")
    if MARCA_INICIO not in texto or MARCA_FIN not in texto:
        raise ValueError("El README no tiene las marcas de la sección de previsión.")
    antes, resto = texto.split(MARCA_INICIO, 1)
    _, despues = resto.split(MARCA_FIN, 1)
    nuevo = f"{antes}{MARCA_INICIO}\n{seccion}\n{MARCA_FIN}{despues}"
    if nuevo != texto:
        ruta.write_text(nuevo, encoding="utf-8")
        return True
    return False
