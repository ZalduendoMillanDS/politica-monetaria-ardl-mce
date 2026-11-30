"""Carga, transformación, descarga y validación de los datos.

Dos fuentes de datos conviven en el proyecto:

1. **Datos congelados del TFG** (``data/raw/datos_tfg.csv``): la muestra exacta usada en
   el trabajo (feb-2003 a sep-2024). Es la base del modelo estático y no se toca.
2. **Datos actualizados** (``data/processed/datos_actualizados.csv``): se descargan de
   la API pública del BCE (sin clave). Es la base del modelo en producción.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd

from .config import cargar_config, ruta_repo

AGREGADOS = ("M1", "M2", "M3")
COLUMNAS_BASE = ["euribor", "M1", "M2", "M3", "IPCA"]

# Nombres de columna del Excel original del TFG ("datos unidos.xlsx", hoja "datos")
_RENOMBRAR_EXCEL = {
    "euribor a 6 meses": "euribor",
    "M1 en niveles (M€)": "M1",
    "M2 en niveles (M€)": "M2",
    "M3 en niveles (M€)": "M3",
    "IPCA indice": "IPCA",
}


# =============================================================================
#  Datos del TFG
# =============================================================================
def leer_excel_original(ruta: str | Path, hoja: str = "datos") -> pd.DataFrame:
    """Lee el Excel original del TFG con la misma lógica que el cuaderno de Colab.

    Devuelve las cinco series en niveles con índice mensual. Solo se usa para
    convertir el Excel a CSV una vez (ver ``scripts/convertir_excel.py``).
    """
    df_raw = pd.read_excel(ruta, sheet_name=hoja, index_col=0)
    df_raw = df_raw.rename(columns=_RENOMBRAR_EXCEL)
    df = df_raw[COLUMNAS_BASE].copy()
    df.index = pd.to_datetime(df.index, format="%b %Y", errors="coerce")
    df = df[df.index.notna()]          # filas sueltas sin fecha al final de la hoja
    df.index.name = "fecha"
    df = df.sort_index()
    for col in COLUMNAS_BASE:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def guardar_csv(df: pd.DataFrame, ruta: str | Path) -> Path:
    """Guarda las series en CSV plano (sin metadatos de autor, a diferencia de un .xlsx)."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    salida = df.copy()
    salida.index = salida.index.strftime("%Y-%m-%d")
    salida.index.name = "fecha"
    salida.to_csv(ruta, float_format="%.10g")
    return ruta


def leer_csv(ruta: str | Path) -> pd.DataFrame:
    """Lee un CSV de series con columna ``fecha``."""
    df = pd.read_csv(ruta, index_col="fecha", parse_dates=["fecha"])
    df.index.name = "fecha"
    return df.sort_index()


def cargar_datos_tfg(cfg: dict | None = None, transformar_series: bool = True) -> pd.DataFrame:
    """Carga la muestra del TFG exactamente como el cuaderno original.

    Pasos idénticos al cuaderno: filtro feb-2003 a sep-2024, conversión numérica,
    logaritmos, primeras diferencias y eliminación de filas con valores ausentes.
    """
    cfg = cfg or cargar_config()
    df = leer_csv(ruta_repo(cfg["datos"]["tfg"]))
    inicio = pd.Timestamp(cfg["muestra_tfg"]["inicio"])
    fin = pd.Timestamp(cfg["muestra_tfg"]["fin"])
    df = df[(df.index >= inicio) & (df.index <= fin)]
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return transformar(df) if transformar_series else df


def transformar(df: pd.DataFrame) -> pd.DataFrame:
    """Añade logaritmos y primeras diferencias, y elimina las filas incompletas.

    Mismos nombres de variable que el cuaderno original:
    ``lnM1``, ``d_lnM1``, ``d_eur``, etc.
    """
    df = df.copy()
    for m in AGREGADOS:
        df[f"ln{m}"] = np.log(df[m])
    df["d_eur"] = df["euribor"].diff()
    for m in AGREGADOS:
        df[f"d_ln{m}"] = df[f"ln{m}"].diff()
    return df.dropna()


# =============================================================================
#  Datos actualizados (API del BCE)
# =============================================================================
def descargar_serie_ecb(clave: str, inicio: str = "2003-01", cfg: dict | None = None) -> pd.Series:
    """Descarga una serie mensual del ECB Data Portal en formato CSV.

    ``clave`` tiene la forma ``"FLUJO/CLAVE"``, p. ej. ``"BSI/M.U2.Y.V.M10.X.1.U2.2300.Z01.E"``.
    La API es pública: no hace falta ninguna clave ni credencial.
    """
    import requests  # import local: el análisis del TFG no necesita conexión

    cfg = cfg or cargar_config()
    url = f"{cfg['fuentes']['ecb_url']}/{clave}"
    resp = requests.get(
        url,
        params={"format": "csvdata", "startPeriod": inicio},
        timeout=cfg["fuentes"].get("timeout_s", 60),
        headers={"Accept": "text/csv"},
    )
    resp.raise_for_status()
    tabla = pd.read_csv(io.StringIO(resp.text))
    if not {"TIME_PERIOD", "OBS_VALUE"} <= set(tabla.columns):
        raise ValueError(f"Respuesta inesperada de la API para {clave}: columnas {list(tabla.columns)[:10]}")
    serie = pd.Series(
        pd.to_numeric(tabla["OBS_VALUE"], errors="coerce").to_numpy(),
        index=pd.to_datetime(tabla["TIME_PERIOD"], format="%Y-%m"),
    ).sort_index()
    serie.index.name = "fecha"
    return serie.dropna()


def descargar_datos(cfg: dict | None = None, inicio: str = "2003-01") -> pd.DataFrame:
    """Descarga Euríbor 6m, M1, M2 y M3 y los une en una tabla mensual."""
    cfg = cfg or cargar_config()
    series = {
        nombre: descargar_serie_ecb(clave, inicio=inicio, cfg=cfg)
        for nombre, clave in cfg["fuentes"]["series"].items()
    }
    df = pd.DataFrame(series)
    df.index.name = "fecha"
    return df.sort_index()


def validar_datos(df: pd.DataFrame) -> list[str]:
    """Comprobaciones básicas de calidad. Devuelve una lista de problemas (vacía si todo va bien)."""
    problemas: list[str] = []
    if df.index.has_duplicates:
        problemas.append("Hay fechas duplicadas.")
    if not df.index.is_monotonic_increasing:
        problemas.append("Las fechas no están ordenadas.")
    completo = pd.date_range(df.index.min(), df.index.max(), freq="MS")
    faltan = completo.difference(df.index)
    if len(faltan):
        problemas.append(f"Faltan {len(faltan)} meses: {[d.strftime('%Y-%m') for d in faltan[:5]]}...")
    for m in AGREGADOS:
        if m in df and (df[m].dropna() <= 0).any():
            problemas.append(f"{m} tiene valores no positivos (no se puede tomar logaritmo).")
    if "euribor" in df and (df["euribor"].dropna().abs() > 25).any():
        problemas.append("Euríbor fuera de rango plausible (|x| > 25 %).")
    return problemas


def comparar_vintages(antiguo: pd.DataFrame, nuevo: pd.DataFrame, cfg: dict | None = None) -> pd.DataFrame:
    """Compara dos versiones de los datos en las fechas comunes (revisiones).

    Para los agregados se mide la diferencia en %, para el Euríbor en puntos.
    """
    cfg = cfg or cargar_config()
    tol = cfg["fuentes"]["tolerancia_revision"]
    filas = []
    for col in ["euribor", *AGREGADOS]:
        if col not in antiguo or col not in nuevo:
            continue
        a, n = antiguo[col].align(nuevo[col], join="inner")
        mask = a.notna() & n.notna()
        a, n = a[mask], n[mask]
        if a.empty:
            continue
        if col == "euribor":
            dif = (n - a).abs()
            umbral, unidad = tol["euribor_pp"], "pp"
        else:
            dif = ((n / a) - 1).abs() * 100
            umbral, unidad = tol["agregados_pct"], "%"
        filas.append(
            {
                "serie": col,
                "meses_comunes": int(mask.sum()),
                "dif_media": dif.mean(),
                "dif_maxima": dif.max(),
                "fecha_dif_maxima": dif.idxmax().strftime("%Y-%m"),
                "unidad": unidad,
                "meses_sobre_umbral": int((dif > umbral).sum()),
            }
        )
    return pd.DataFrame(filas)


def actualizar_datos(cfg: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Descarga los datos más recientes, los valida y los guarda.

    Devuelve los datos y un informe con el último mes disponible, problemas de
    calidad y revisiones respecto a la descarga anterior y respecto al TFG.
    """
    cfg = cfg or cargar_config()
    ruta = ruta_repo(cfg["datos"]["actualizados"])
    nuevo = descargar_datos(cfg)
    problemas = validar_datos(nuevo.dropna(how="all"))
    informe: dict = {
        "ultimo_mes_euribor": nuevo["euribor"].last_valid_index().strftime("%Y-%m"),
        "ultimo_mes_agregados": nuevo[list(AGREGADOS)].dropna().index.max().strftime("%Y-%m"),
        "problemas": problemas,
        "revisiones_vs_tfg": comparar_vintages(leer_csv(ruta_repo(cfg["datos"]["tfg"])), nuevo, cfg),
    }
    if ruta.exists():
        informe["revisiones_vs_anterior"] = comparar_vintages(leer_csv(ruta), nuevo, cfg)
    if problemas:
        raise ValueError("Los datos descargados no pasan la validación:\n- " + "\n- ".join(problemas))
    guardar_csv(nuevo, ruta)
    return nuevo, informe


def cargar_datos_actualizados(cfg: dict | None = None) -> pd.DataFrame | None:
    """Carga los datos actualizados si existen (None si aún no se han descargado)."""
    cfg = cfg or cargar_config()
    ruta = ruta_repo(cfg["datos"]["actualizados"])
    return leer_csv(ruta) if ruta.exists() else None


def preparar_produccion(df_niveles: pd.DataFrame, cfg: dict | None = None) -> tuple[pd.DataFrame, pd.Series]:
    """Prepara los datos para producción.

    Devuelve:
    - ``df``: muestra desde feb-2003 hasta el último mes con *todas* las series,
      transformada igual que en el TFG.
    - ``euribor_adelantado``: meses de Euríbor ya publicados posteriores a ese
      último mes (el Euríbor se publica antes que los agregados monetarios).
    """
    cfg = cfg or cargar_config()
    inicio = pd.Timestamp(cfg["muestra_tfg"]["inicio"])
    base = df_niveles[df_niveles.index >= inicio][["euribor", *AGREGADOS]]
    completos = base.dropna()
    ultimo = completos.index.max()
    adelantado = base.loc[base.index > ultimo, "euribor"].dropna()
    return transformar(completos), adelantado
