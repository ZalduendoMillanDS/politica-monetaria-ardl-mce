"""Descarga los datos más recientes del ECB Data Portal (API pública, sin clave).

Uso:
    python scripts/actualizar_datos.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from monetaria.datos import actualizar_datos  # noqa: E402


def main() -> None:
    df, informe = actualizar_datos()
    print(f"Último Euríbor:    {informe['ultimo_mes_euribor']}")
    print(f"Últimos agregados: {informe['ultimo_mes_agregados']}")
    with pd.option_context("display.width", 140):
        print("\nComparación con los datos del TFG (revisiones):")
        print(informe["revisiones_vs_tfg"].to_string(index=False))
        if "revisiones_vs_anterior" in informe:
            print("\nComparación con la descarga anterior:")
            print(informe["revisiones_vs_anterior"].to_string(index=False))


if __name__ == "__main__":
    main()
