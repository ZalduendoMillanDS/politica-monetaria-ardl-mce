# Datos

| Fichero | Contenido | Cómo se genera |
|---|---|---|
| `raw/datos_tfg.csv` | Muestra exacta del TFG (Euríbor 6m, M1, M2, M3, IPCA), feb-2003 – sep-2024 | `python scripts/convertir_excel.py "datos unidos.xlsx"` (una sola vez) |
| `processed/datos_actualizados.csv` | Euríbor 6m, M1, M2 y M3 desde 2003 hasta el último mes publicado | `python scripts/actualizar_datos.py` o la ejecución mensual automática |

Los datos del TFG se descargaron el 1 de octubre de 2024 (BCE y Eurostat), según la hoja
«fuentes» del Excel original. Están **congelados**: son la base de los resultados del cuaderno 01 y no se modifican. Los datos
actualizados se descargan cada mes y son la base de la parte de producción (cuaderno 02).

## Series

| Variable | Descripción | Fuente | Clave |
|---|---|---|---|
| `euribor` | Euríbor a 6 meses, media mensual de datos diarios (%) | BCE (ECB Data Portal) | `FM.M.U2.EUR.RT.MM.EURIBOR6MD_.HSTA` |
| `M1` | M1, saldos vivos, desestacionalizado (millones de €) | BCE | `BSI.M.U2.Y.V.M10.X.1.U2.2300.Z01.E` |
| `M2` | M2, saldos vivos, desestacionalizado (millones de €) | BCE | `BSI.M.U2.Y.V.M20.X.1.U2.2300.Z01.E` |
| `M3` | M3, saldos vivos, desestacionalizado (millones de €) | BCE | `BSI.M.U2.Y.V.M30.X.1.U2.2300.Z01.E` |
| `IPCA` | Índice de Precios de Consumo Armonizado, 2015 = 100 (solo en los datos del TFG; no se usa en los modelos) | Eurostat | `prc_hicp_midx` |

La descarga usa la API pública del [ECB Data Portal](https://data.ecb.europa.eu), que no requiere registro ni clave.

## Condiciones de uso

- **Estadísticas del BCE (M1, M2, M3):** reutilización libre y gratuita citando la fuente («Fuente: estadísticas del
  BCE») y sin modificar las estadísticas. Ver la
  [política de reutilización del SEBC](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html).
- **Eurostat (IPCA):** reutilización libre citando la fuente e indicando los cambios
  ([aviso de copyright de Eurostat](https://ec.europa.eu/eurostat/help/copyright-notice)).
- **Euríbor®** es una marca registrada del European Money Markets Institute (EMMI). Las medias mensuales proceden del
  BCE y se usan aquí con fines académicos y no comerciales. Cualquier uso comercial de los datos del Euríbor
  requiere licencia de EMMI.

Cambios respecto a los datos de origen: en `datos_tfg.csv` el valor de M2 de septiembre de 2024 se ha dejado vacío
porque en el Excel contenía un dato erróneo (0,0044); M3 e IPCA de ese mes ya estaban vacíos. Las transformaciones
(logaritmos y primeras diferencias) se calculan en el código, no en los ficheros.
