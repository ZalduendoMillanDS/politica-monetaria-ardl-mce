"""Genera las figuras del TFG que se muestran en la portada del repositorio.

Usa los datos congelados del TFG, así que solo hace falta ejecutarlo si cambian los
modelos o el estilo de las figuras.

Uso:
    python scripts/figuras_tfg.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from monetaria import graficos as G  # noqa: E402
from monetaria import modelos as M  # noqa: E402
from monetaria.config import cargar_config, ruta_repo  # noqa: E402
from monetaria.datos import cargar_datos_tfg  # noqa: E402


def main() -> None:
    cfg = cargar_config()
    df = cargar_datos_tfg(cfg)
    mce = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "mce"))
    ardl = M.estimar(df, M.Especificacion.desde_config(cfg, "M1", "ardl"))
    retardo, _ = M.retardo_medio(M.multiplicadores(ardl, cfg["modelos"]["multiplicadores_horizonte"]))
    destino = ruta_repo("docs/figuras")
    destino.mkdir(parents=True, exist_ok=True)
    G.respuesta_dinamica(mce, ardl, retardo).savefig(destino / "respuesta_dinamica_m1.png", dpi=120, bbox_inches="tight")
    print("Figura: docs/figuras/respuesta_dinamica_m1.png")


if __name__ == "__main__":
    main()
