"""Ejecución mensual de producción.

1. Descarga los datos más recientes (API del BCE) y los valida.
2. Para cada mes nuevo desde el final de la muestra del TFG (sep-2024) que aún no
   esté en el registro: repite los contrastes, elige modelo, reestima y predice.
3. Añade los resultados al registro (los meses ya registrados no se reescriben,
   igual que en un sistema real: una predicción emitida no se cambia).
4. Genera las figuras, el informe ``outputs/ULTIMA_PREVISION.md`` y actualiza la
   sección de previsión de la portada (README.md).

Uso:
    python scripts/ejecutar_mes.py                 # descarga + ejecución
    python scripts/ejecutar_mes.py --sin-descarga  # usa data/processed/datos_actualizados.csv
    python scripts/ejecutar_mes.py --reconstruir   # rehace el registro desde sep-2024
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from monetaria import graficos as G  # noqa: E402
from monetaria import monitorizacion as MO  # noqa: E402
from monetaria.config import cargar_config, ruta_repo  # noqa: E402
from monetaria.datos import (actualizar_datos, cargar_datos_actualizados,  # noqa: E402
                             cargar_datos_tfg, preparar_produccion)
from monetaria.informe import actualizar_readme, informe_markdown, seccion_readme  # noqa: E402
from monetaria.produccion import ModelosCongelados, Registro, ejecutar_periodo  # noqa: E402

PREFIJO = "produccion"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sin-descarga", action="store_true", help="No descargar; usar los datos ya guardados")
    parser.add_argument("--reconstruir", action="store_true", help="Rehacer todo el registro de producción")
    args = parser.parse_args()
    cfg = cargar_config()

    # 1. Datos -------------------------------------------------------------------
    if args.sin_descarga:
        niveles = cargar_datos_actualizados(cfg)
        if niveles is None:
            sys.exit("No hay datos actualizados. Ejecuta primero sin --sin-descarga.")
    else:
        niveles, informe = actualizar_datos(cfg)
        print(f"Datos descargados: Euríbor hasta {informe['ultimo_mes_euribor']}, "
              f"agregados hasta {informe['ultimo_mes_agregados']}")
        print(informe["revisiones_vs_tfg"].to_string(index=False))
    df, euribor_adelantado = preparar_produccion(niveles, cfg)

    # 2. Modelo congelado = el modelo del TFG exactamente (datos y muestra del TFG)
    congelados = ModelosCongelados.estimar(cargar_datos_tfg(cfg), cfg)

    # 3. Meses pendientes -------------------------------------------------------
    carpeta = ruta_repo("outputs/registro")
    previo = None
    if Registro.existe(carpeta, PREFIJO) and not args.reconstruir:
        previo = Registro.cargar(carpeta, PREFIJO)
    hechos = previo.decisiones.index if previo is not None else pd.DatetimeIndex([])
    todos = pd.date_range(pd.Timestamp(cfg["muestra_tfg"]["fin"]), df.index[-1], freq="MS")
    pendientes = todos.difference(hechos)
    if pendientes.empty:
        print(f"No hay meses nuevos (último registrado: {hechos.max():%Y-%m}).")
        reg = previo
    else:
        print(f"Meses a procesar: {len(pendientes)} ({pendientes[0]:%Y-%m} → {pendientes[-1]:%Y-%m})")
        nuevo = ejecutar_periodo(df, pendientes, cfg, congelados, euribor_adelantado, previo=previo)
        reg = previo.anadir(nuevo) if previo is not None else nuevo
        reg.guardar(carpeta, PREFIJO)

    # 4. Figuras e informe ------------------------------------------------------
    figuras = ruta_repo("outputs/figuras")
    figuras.mkdir(parents=True, exist_ok=True)
    ultimo = reg.decisiones.index.max()
    preds = reg.predicciones[reg.predicciones["origen"] == ultimo]
    for m in ("M1", "M2", "M3"):
        G.abanico(df, preds, m).savefig(figuras / f"prevision_{m}.png", dpi=130, bbox_inches="tight")
        plt.close("all")
    G.abanico_euribor(df, preds).savefig(figuras / "prevision_euribor.png", dpi=130, bbox_inches="tight")
    G.panel_prevision(df, preds).savefig(figuras / "prevision_panel.png", dpi=120, bbox_inches="tight")
    G.evolucion_contrastes(reg, cfg["contrastes"]["bounds_criticos"]["caso_III"]).savefig(
        figuras / "produccion_contrastes.png", dpi=130, bbox_inches="tight")
    plt.close("all")
    texto = informe_markdown(reg, df, euribor_adelantado)
    (ruta_repo("outputs") / "ULTIMA_PREVISION.md").write_text(texto, encoding="utf-8")
    print(f"Informe: outputs/ULTIMA_PREVISION.md (datos hasta {ultimo:%Y-%m})")
    # Evaluación fuera de muestra: solo predicciones para meses posteriores al TFG
    ev = MO.evaluar(reg.predicciones, df)
    ev = ev[ev["fecha"] > pd.Timestamp(cfg["muestra_tfg"]["fin"])]
    if not ev.empty:
        G.panel_evaluacion(ev, df, h=1).savefig(figuras / "evaluacion_panel.png", dpi=110, bbox_inches="tight")
        plt.close("all")
    # La portada solo se reescribe si su contenido cambia (el texto no lleva fecha de ejecución)
    if actualizar_readme(ruta_repo("README.md"), seccion_readme(reg, df, ev=ev)):
        print("README actualizado con la última previsión y la evaluación.")


if __name__ == "__main__":
    main()
