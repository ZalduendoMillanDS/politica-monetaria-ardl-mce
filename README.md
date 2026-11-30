# Política monetaria y agregados monetarios en la eurozona: del TFG a producción

[![Tests](https://github.com/ZalduendoMillanDS/politica-monetaria-ardl-mce/actions/workflows/tests.yml/badge.svg)](https://github.com/ZalduendoMillanDS/politica-monetaria-ardl-mce/actions/workflows/tests.yml)
[![Producción mensual](https://github.com/ZalduendoMillanDS/politica-monetaria-ardl-mce/actions/workflows/produccion-mensual.yml/badge.svg)](https://github.com/ZalduendoMillanDS/politica-monetaria-ardl-mce/actions/workflows/produccion-mensual.yml)

**Autor:** [ZalduendoMillanDS](https://github.com/ZalduendoMillanDS) · Adaptación de mi Trabajo de Fin de Grado en
Economía.

¿Cómo afectan las subidas y bajadas del **Euríbor a 6 meses** al dinero en circulación (**M1, M2 y M3**) en la
eurozona? Este repositorio contiene el análisis del TFG (modelos ARDL y de corrección del error, 2003–2024) y lo
lleva un paso más allá: el mismo modelo **puesto en producción**, que cada mes descarga los datos nuevos
del BCE, repite los contrastes, decide la especificación, se reestima y publica una previsión.

> *English summary:* Bachelor's thesis in Economics estimating the effect of the 6-month Euribor on euro-area monetary
> aggregates (M1, M2, M3) with ARDL / error-correction models, plus a production pipeline that re-runs the tests,
> re-selects the model and forecasts every month with fresh ECB data.

## Previsión actual

<!-- PREVISION:INICIO -->
### Previsión con datos hasta octubre de 2026

*Actualizado automáticamente por la tarea mensual. Crecimiento interanual de cada agregado; entre corchetes, banda del 90 %.*

| | M1 | M2 | M3 |
|---|---|---|---|
| Último dato publicado (oct-2026) | 3,4 % | 3,9 % | 3,9 % |
| Previsión a 3 meses (ene-2027) | **1,6 %** [0,1 – 3,5] | **3,1 %** [2,0 – 4,1] | **3,5 %** [2,3 – 4,7] |
| Previsión a 6 meses (abr-2027) | **0,9 %** [-1,8 – 4,2] | **3,3 %** [1,3 – 5,5] | **3,7 %** [1,5 – 5,9] |
| Previsión a 12 meses (oct-2027) | **0,0 %** [-5,1 – 6,5] | **4,2 %** [0,5 – 8,2] | **4,1 %** [0,2 – 8,4] |
| Modelo elegido este mes | MCE (corrección del error) | ARI (sin Euríbor) | ARI (sin Euríbor) |

Trayectoria supuesta del Euríbor 6m: 2,97 % en oct-2026 → 3,15 % en oct-2027 (AR(1) en diferencias; si ya hay Euríbor publicado de meses posteriores, se usa el dato real).

![Previsión a 12 meses](outputs/figuras/prevision_panel.png)

**Alertas este mes:** ninguna.

→ Informe completo: [`outputs/ULTIMA_PREVISION.md`](outputs/ULTIMA_PREVISION.md)

### Cómo ha predicho en producción (oct-2024 – oct-2026)

*Solo predicciones para meses posteriores al TFG: 25 meses evaluados a 1 mes vista. Modelo elegido por la regla del TFG en cada mes de producción: M1: MCE en 26 de 26; M2: ARI en 26 de 26; M3: ARI en 26 de 26.*

![Predicción a 1 mes frente al dato publicado](outputs/figuras/evaluacion_panel.png)

**Error medio (RMSE, % del nivel del agregado).** En negrita, el menor de cada agregado y horizonte.

| | 1 mes | 3 meses | 6 meses | 12 meses |
|---|---|---|---|---|
| M1 · Adaptativo | **0,32** | **0,70** | **1,33** | 2,65 |
| M1 · Congelado (TFG) | 0,34 | 0,79 | 1,53 | 3,05 |
| M1 · Ingenuo | 0,34 | 0,79 | 1,37 | **2,01** |
| M2 · Adaptativo | **0,19** | **0,49** | **0,96** | 1,21 |
| M2 · Congelado (TFG) | **0,19** | **0,49** | **0,96** | **1,19** |
| M2 · Ingenuo | 0,24 | 0,60 | 1,07 | 1,59 |
| M3 · Adaptativo | **0,22** | **0,44** | 0,83 | 1,30 |
| M3 · Congelado (TFG) | **0,22** | **0,44** | **0,82** | **1,28** |
| M3 · Ingenuo | 0,23 | 0,50 | 0,90 | 1,47 |

**Cobertura de la banda del 90 %** (% de meses en que el dato real cayó dentro; lo ideal es ≈ 90 %).

| | 1 mes | 3 meses | 6 meses | 12 meses |
|---|---|---|---|---|
| M1 · Adaptativo | 92 % | 100 % | 100 % | 100 % |
| M1 · Congelado (TFG) | 92 % | 100 % | 100 % | 100 % |
| M2 · Adaptativo | 96 % | 100 % | 100 % | 100 % |
| M2 · Congelado (TFG) | 96 % | 100 % | 100 % | 100 % |
| M3 · Adaptativo | 100 % | 100 % | 100 % | 100 % |
| M3 · Congelado (TFG) | 100 % | 100 % | 100 % | 100 % |

**Contraste de Diebold-Mariano** (estadístico y p-valor). Negativo = el adaptativo comete menos error; en negrita, diferencias significativas al 5 %.

| | 1 mes | 3 meses | 6 meses | 12 meses |
|---|---|---|---|---|
| M1: adaptativo vs. congelado (TFG) | **-2,49 (p = 0,020)** | **-2,76 (p = 0,011)** | **-3,46 (p = 0,003)** | n.d. |
| M2: adaptativo vs. congelado (TFG) | 0,27 (p = 0,793) | -0,01 (p = 0,989) | 0,39 (p = 0,703) | n.d. |
| M3: adaptativo vs. congelado (TFG) | -0,10 (p = 0,924) | 0,56 (p = 0,579) | 1,06 (p = 0,304) | 1,02 (p = 0,325) |
| M1: adaptativo vs. ingenuo | -0,30 (p = 0,768) | -0,26 (p = 0,796) | -0,07 (p = 0,942) | n.d. |
| M2: adaptativo vs. ingenuo | **-2,36 (p = 0,027)** | -0,92 (p = 0,370) | -0,42 (p = 0,681) | n.d. |
| M3: adaptativo vs. ingenuo | -0,69 (p = 0,497) | -0,54 (p = 0,596) | -0,52 (p = 0,607) | n.d. |

*n.d.: no disponible por falta de observaciones. Con pocos meses fuera de muestra, los resultados a 6 y 12 meses deben leerse con prudencia; ganan fiabilidad con cada ejecución mensual.*
<!-- PREVISION:FIN -->

## Resultados del TFG (feb-2003 – sep-2024)

| | M1 | M2 | M3 |
|---|---|---|---|
| Orden de integración (ADF) | I(1) | I(1) | I(1) |
| Cointegración con el Euríbor (Engle-Granger) | No | No | No |
| Cointegración con el Euríbor (Bounds Test de Pesaran, Caso III) | **Sí** (F = 7,81 > 5,73) | No (F = 1,95) | No (F = 1,48) |
| Euríbor exógeno (Granger, 18 retardos) | Sí (p = 0,08) | Sí (p = 0,13) | Sí (p = 0,66) |
| Modelo | MCE + ARDL(4,2) en incrementos | ARI(3,1) | ARI(3,1) |

Para **M1**, una subida de 1 punto del Euríbor:

- reduce M1 un **0,53 %** el mismo mes (efecto impacto);
- tiene un efecto a largo plazo de **−0,29** en logaritmos (≈ −25 % en el nivel de equilibrio);
- deja el nivel de M1 un **2,1 %** por debajo de forma acumulada (modelo en incrementos);
- se corrige muy despacio: solo el **0,37 %** del desequilibrio se cierra cada mes;
- llega con un **retardo medio de unos 4,4 meses** (5,2 si se considera todo el horizonte): la política monetaria
  actúa con retraso.

#### Cómo se reparte el efecto en el tiempo

![Respuesta de M1 a una subida permanente de 1 punto del Euríbor](docs/figuras/respuesta_dinamica_m1.png)

- **Corto plazo (modelo en incrementos).** El Euríbor no afecta a M1 ni en el mes de la subida ni en el siguiente;
  el mayor golpe llega a los dos meses (−0,9 %) y en menos de un año ya se ha producido el 90 % del efecto total
  (−2,1 %). Es lo que resume el retardo medio de 4,4 meses.
- **Largo plazo (MCE).** El impacto inmediato es pequeño (−0,5 %), pero la relación de equilibrio sigue empujando
  hacia abajo: −3 % al cabo de un año, −9 % a los cinco y alrededor de la mitad del efecto de largo plazo (−26 %)
  tras unos diez años. Es la traducción gráfica de una velocidad de ajuste de solo el 0,37 % mensual.
- Los dos modelos responden a preguntas distintas: el de incrementos mide cuánto se frena el crecimiento de M1 en
  los meses siguientes; el MCE, hacia qué nivel tiende M1 si la subida se mantiene indefinidamente.

*Figura generada con las estimaciones del cuaderno 01 en Python (`python scripts/figuras_tfg.py`), muy próximas a las de Gretl del TFG: por ejemplo, efecto a largo plazo −0,30 en Python frente a −0,29 en Gretl.*

Para **M2 y M3** el Euríbor no es significativo ni a corto ni a largo plazo: la subida de tipos recompone el dinero
*dentro* de los agregados amplios (de depósitos a la vista a depósitos a plazo o fondos monetarios) en lugar de
reducirlo.

→ Análisis completo: [`notebooks/01_analisis_tfg.ipynb`](notebooks/01_analisis_tfg.ipynb)

## El modelo en producción

Un modelo estimado una sola vez no se desplaza en el tiempo. En producción, cada mes:

```
datos nuevos del BCE ─► validación y revisiones ─► contrastes del TFG ─► regla de decisión ─► reestimación ─► previsión 1-12 meses ─► alertas
                                                   (ADF, Granger,          (MCE / ARDL / ARI)
                                                    Bounds Test…)
```

La regla de decisión es la del TFG: si el Bounds Test detecta cointegración se usa un **MCE**; si no, y el Euríbor es
significativo, un **ARDL en incrementos**; si no, un **ARI**. El cuaderno compara este modelo *adaptativo* con el
modelo del TFG *congelado* y con una referencia ingenua, **solo con datos posteriores al TFG**, que el modelo nunca
había visto (sin filtración de información):

| Fechas | |
|---|---|
| Estimación del modelo congelado (TFG) | feb-2003 – sep-2024 |
| Primer mes de producción | sep-2024 (primera predicción evaluada: oct-2024) |
| Último mes | el último publicado por el BCE; la tarea mensual lo actualiza sola |
| Previsión | los 12 meses siguientes al último dato |

→ [`notebooks/02_modelo_en_produccion.ipynb`](notebooks/02_modelo_en_produccion.ipynb) ·
**Última previsión (se actualiza cada mes):** [`outputs/ULTIMA_PREVISION.md`](outputs/ULTIMA_PREVISION.md)

## Estructura

```
├── notebooks/
│   ├── 01_analisis_tfg.ipynb          # el TFG: modelo estático, fiel al trabajo original
│   └── 02_modelo_en_produccion.ipynb  # producción desde el fin del TFG y previsión
├── src/monetaria/                     # código reutilizable
│   ├── datos.py           # carga, transformación, descarga (API BCE) y validación
│   ├── contrastes.py      # análisis previo, ADF, Engle-Granger, Granger
│   ├── modelos.py         # MCE / ARDL / ARI, Bounds Test, efectos, multiplicadores
│   ├── prediccion.py      # predicción recursiva con bandas por bootstrap
│   ├── produccion.py      # ciclo mensual: contrastar, decidir, reestimar, predecir, alertar
│   ├── monitorizacion.py  # errores, cobertura, Diebold-Mariano
│   ├── informe.py         # informe mensual en Markdown
│   └── graficos.py
├── scripts/               # ejecución desde la línea de comandos (+ comprobar_seguridad.sh)
├── config/config.yaml     # todas las decisiones metodológicas, a la vista
├── docs/figuras/          # figuras del TFG para la portada
├── data/                  # datos del TFG (congelados) y datos actualizados
├── outputs/               # registro de predicciones, figuras e informe mensual
├── tests/                 # incluye la reproducción exacta de los resultados del TFG
├── .githooks/pre-commit   # comprobación de seguridad antes de cada commit
└── .github/workflows/     # tests, comprobación de seguridad y ejecución mensual automática
```

## Puesta en marcha

### Opción A — En GitHub, sin instalar nada (recomendada para producción)

GitHub Actions hace de "servidor de producción": el día 2 de cada mes descarga los datos del BCE, repite los
contrastes, reestima, predice, actualiza el cuaderno 02 y la sección *Previsión actual* de esta página.

1. Pestaña **Actions** → **Producción mensual** → **Run workflow** (la primera vez, para no esperar al día 2).
2. En 2–3 minutos aparece un commit de `github-actions[bot]` con los resultados.
3. Si algo falla, el registro de la ejecución explica en qué paso.

### Opción B — En tu ordenador

Requiere [Python 3.11 o superior](https://www.python.org/downloads/) (probado con 3.13) y Git.

```bash
git clone https://github.com/ZalduendoMillanDS/politica-monetaria-ardl-mce.git
cd politica-monetaria-ardl-mce
python -m venv .venv
.venv\Scripts\activate            # Windows (PowerShell);  en Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
git config core.hooksPath .githooks   # activa la comprobación de seguridad antes de cada commit
```

Después, según lo que quieras hacer:

| Quiero… | Comando |
|---|---|
| Comprobar que se reproducen los resultados del TFG | `pytest` |
| Descargar los últimos datos y generar la previsión | `python scripts/ejecutar_mes.py` |
| Abrir los cuadernos | `jupyter lab notebooks/` |
| Revisar que no se va a publicar nada indebido | `sh scripts/comprobar_seguridad.sh --todo` |

> Si usas la opción A, no ejecutes también `ejecutar_mes.py` en local y lo subas: haz `git pull` antes de trabajar
> para recibir los resultados de la tarea mensual y evitar conflictos.

### Opción C — En Google Colab

En una celda nueva de Colab:

```
!git clone https://github.com/ZalduendoMillanDS/politica-monetaria-ardl-mce.git
%cd politica-monetaria-ardl-mce
!pip install -q -r requirements.txt
%cd notebooks
```

Si Colab pide reiniciar la sesión tras instalar, reiníciala y vuelve a ejecutar solo `%cd politica-monetaria-ardl-mce/notebooks`.
Con las versiones fijadas de `requirements.txt` los números coinciden con los del cuaderno.

## Notas metodológicas

- Los resultados de referencia del TFG se obtuvieron con **Gretl**. Python reproduce las conclusiones, con pequeñas
  diferencias numéricas en algunos estadísticos, sobre todo en la selección automática de retardos del ADF. Las tablas
  del texto recogen los valores de Gretl.
- Todos los cambios respecto al cuaderno original, y los supuestos añadidos para la producción, están documentados en
  [`CAMBIOS.md`](CAMBIOS.md).

## Licencia

| Qué | Licencia |
|---|---|
| Código (`src/`, `scripts/`, `tests/`, celdas de código de los cuadernos) | [MIT](LICENSE) |
| Textos y figuras propias (análisis de los cuadernos, README, documentación) | [CC BY 4.0](LICENCIA-CONTENIDO.md): se pueden reutilizar citando la autoría |
| Datos | Condiciones del BCE y de Eurostat: uso libre citando la fuente ([`data/README.md`](data/README.md)). Euríbor® es una marca registrada de EMMI; uso no comercial |
| Figura del mecanismo de transmisión (cuaderno 01) | © Banco Central Europeo, reproducida citando la fuente |

Si usas este trabajo, por favor cítalo.

## Referencias principales

- Pesaran, M. H., Shin, Y. y Smith, R. J. (2001). Bounds Testing Approaches to the Analysis of Level Relationships.
  *Journal of Applied Econometrics*, 16(3), 289–326.
- Engle, R. F. y Granger, C. W. J. (1987). Co-Integration and Error Correction. *Econometrica*, 55(2), 251–276.
- Diebold, F. X. y Mariano, R. S. (1995). Comparing Predictive Accuracy. *Journal of Business & Economic Statistics*,
  13(3), 253–263.
