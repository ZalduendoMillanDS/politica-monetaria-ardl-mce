"""Lectura de la configuración del proyecto (config/config.yaml)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# Raíz del repositorio: src/monetaria/config.py -> ../../
RAIZ = Path(__file__).resolve().parents[2]
RUTA_CONFIG = RAIZ / "config" / "config.yaml"


def cargar_config(ruta: str | Path | None = None) -> dict[str, Any]:
    """Devuelve la configuración como diccionario."""
    ruta = Path(ruta) if ruta else RUTA_CONFIG
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def ruta_repo(relativa: str | Path) -> Path:
    """Convierte una ruta relativa a la raíz del repositorio en absoluta."""
    return RAIZ / relativa
