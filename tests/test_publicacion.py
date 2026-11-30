"""Tests de lo que se publica: la sección automática del README y la comprobación de seguridad."""

import shutil
import subprocess
from pathlib import Path

import pytest

from monetaria.config import RAIZ
from monetaria.informe import MARCA_FIN, MARCA_INICIO, actualizar_readme, num

SCRIPT = RAIZ / "scripts" / "comprobar_seguridad.sh"
hay_shell = shutil.which("sh") is not None and shutil.which("git") is not None


def test_formato_espanol():
    assert num(3.14159, 2) == "3,14" and num(-0.5) == "-0,5"


def test_actualizar_readme(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(f"# Título\n\n{MARCA_INICIO}\nmarcador\n{MARCA_FIN}\n\n## Resto\n", encoding="utf-8")
    assert actualizar_readme(readme, "### Previsión nueva")
    texto = readme.read_text(encoding="utf-8")
    assert "### Previsión nueva" in texto and "marcador" not in texto
    assert texto.startswith("# Título") and texto.rstrip().endswith("## Resto")
    assert not actualizar_readme(readme, "### Previsión nueva")     # sin cambios → no reescribe


def test_readme_del_repositorio_tiene_marcas():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert texto.count(MARCA_INICIO) == 1 and texto.count(MARCA_FIN) == 1


def _repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / "comprobar_seguridad.sh")
    return tmp_path


def _comprobar(repo: Path, *ficheros: str) -> subprocess.CompletedProcess:
    subprocess.run(["git", "add", "-f", *ficheros], cwd=repo, check=True)
    return subprocess.run(["sh", "scripts/comprobar_seguridad.sh", "--staged"], cwd=repo, capture_output=True, text=True)


@pytest.mark.skipif(not hay_shell, reason="requiere sh y git")
def test_seguridad_permite_ficheros_normales(tmp_path):
    repo = _repo(tmp_path)
    (repo / "analisis.py").write_text("import pandas as pd\nruta = 'data/raw/datos_tfg.csv'\n", encoding="utf-8")
    assert _comprobar(repo, "analisis.py").returncode == 0


@pytest.mark.skipif(not hay_shell, reason="requiere sh y git")
@pytest.mark.parametrize("nombre,contenido", [
    ("datos.xlsx", "x"),
    (".env", "CLAVE=1"),
    ("ruta.py", "f = r'C:" + "\\Users\\alguien\\Desktop\\datos.csv'\n"),   # partida para no dispararse a sí mismo
    ("token.txt", "ghp_" + "a" * 36 + "\n"),
])
def test_seguridad_bloquea(tmp_path, nombre, contenido):
    repo = _repo(tmp_path)
    (repo / nombre).write_text(contenido, encoding="utf-8")
    r = _comprobar(repo, nombre)
    assert r.returncode == 1 and "BLOQUEADO" in r.stdout


@pytest.mark.skipif(not hay_shell, reason="requiere sh y git")
def test_seguridad_patrones_privados(tmp_path):
    repo = _repo(tmp_path)
    (repo / ".patrones_privados").write_text("# mis datos\nnombre_secreto\n", encoding="utf-8")
    (repo / "notas.md").write_text("Autor: Nombre_Secreto\n", encoding="utf-8")
    assert _comprobar(repo, "notas.md").returncode == 1


def test_seccion_evaluacion_readme():
    """La portada incluye RMSE, cobertura y Diebold-Mariano solo con meses posteriores al origen."""
    import numpy as np
    import pandas as pd

    from monetaria import monitorizacion as MO
    from monetaria import produccion as P
    from monetaria.config import cargar_config
    from monetaria.datos import transformar
    from monetaria.informe import seccion_readme

    cfg = cargar_config()
    rng = np.random.default_rng(5)
    fechas = pd.date_range("2003-02-01", "2016-12-01", freq="MS", name="fecha")
    n = len(fechas)
    cols = {"euribor": 2 + np.cumsum(rng.normal(0, 0.1, n))}
    for m in ("M1", "M2", "M3"):
        cols[m] = np.exp(14 + np.cumsum(0.004 + rng.normal(0, 0.004, n)))
    df = transformar(pd.DataFrame(cols, index=fechas))
    cong = P.ModelosCongelados.estimar(df[df.index <= "2014-12-01"], cfg)
    reg = P.ejecutar_periodo(df, pd.date_range("2014-12-01", "2016-11-01", freq="MS"), cfg, cong,
                             n_sim=50, progreso=False)
    ev = MO.evaluar(reg.predicciones, df)
    ev = ev[ev["fecha"] > pd.Timestamp("2014-12-01")]
    texto = seccion_readme(reg, df, ev=ev)
    for titulo in ("Error medio (RMSE", "Cobertura de la banda del 90 %", "Diebold-Mariano", "evaluacion_panel.png"):
        assert titulo in texto
    assert "dic-2014" not in texto.split("### Cómo ha predicho")[1].split("\n")[0]   # el origen no se evalúa
