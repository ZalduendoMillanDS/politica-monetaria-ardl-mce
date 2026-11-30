"""Convierte el Excel original del TFG en un CSV limpio (sin metadatos).

Uso:
    python scripts/convertir_excel.py "ruta/a/datos unidos.xlsx"

Un .xlsx guarda metadatos ocultos (autor, empresa, fechas, a veces rutas de tu
ordenador). El CSV solo contiene las series, así que es lo que se publica.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from monetaria.config import cargar_config, ruta_repo  # noqa: E402
from monetaria.datos import guardar_csv, leer_excel_original  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("excel", help="Ruta al Excel original (hoja 'datos')")
    parser.add_argument("--hoja", default="datos")
    args = parser.parse_args()

    cfg = cargar_config()
    df = leer_excel_original(args.excel, args.hoja)
    # Un agregado monetario en millones de € nunca vale menos de 1.000: un valor así
    # es un error de copia (p. ej. una tasa pegada en la columna de niveles).
    for col in ("M1", "M2", "M3"):
        malos = df.index[df[col] < 1000]
        for fecha in malos:
            print(f"AVISO: {col} de {fecha:%Y-%m} = {df.loc[fecha, col]} no es un nivel plausible; se deja vacío.")
        df.loc[malos, col] = float("nan")
    destino = guardar_csv(df, ruta_repo(cfg["datos"]["tfg"]))
    print(f"Guardado {destino.relative_to(ruta_repo('.'))}: {len(df)} filas, "
          f"{df.index.min():%Y-%m} a {df.index.max():%Y-%m}")
    print(df.describe().T[["count", "mean", "min", "max"]])
    print("\nRecuerda: el .xlsx está en .gitignore y no se subirá a GitHub.")


if __name__ == "__main__":
    main()
