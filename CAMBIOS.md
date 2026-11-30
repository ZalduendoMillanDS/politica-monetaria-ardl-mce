# Cambios respecto al cuaderno original de Colab

Este documento recoge **todo** lo que cambia entre el cuaderno original del TFG (Google Colab) y este repositorio. El
criterio ha sido no alterar la metodología: las especificaciones, los contrastes y las reglas de decisión son las del TFG. Un
test automático (`tests/test_reproduccion_tfg.py`) comprueba que el código reproduce **exactamente** (al cuarto
decimal) todas las salidas guardadas en el cuaderno original de Colab.

## 1. Seguridad y limpieza

| Cambio | Motivo |
|---|---|
| Eliminadas todas las salidas guardadas de Colab y sus metadatos (identificadores de celda, `outputId`, `base_uri`) | Restos internos de Colab sin utilidad pública |
| Eliminado `from google.colab import files; files.upload()` y su salida (widget con JavaScript y el aviso «Saving datos unidos.xlsx») | Dependía de Colab y de subir un fichero a mano en cada sesión |
| Eliminada la celda `pip install arch` y su salida (rutas internas del entorno de Colab) | Las dependencias están en `requirements.txt`, con versiones fijadas |
| El Excel original se sustituye por un CSV (`data/raw/datos_tfg.csv`) y los `.xlsx` quedan excluidos en `.gitignore` | Un `.xlsx` guarda metadatos ocultos (autor, empresa, fechas, a veces rutas locales); el CSV solo contiene las series |
| Del Excel solo se publican las cinco series que usa el trabajo (Euríbor 6m, M1, M2, M3, IPCA). Se descartan las demás columnas (Euríbor 1m y 3m, tipos del mercado monetario, curva de tipos) y las filas sueltas sin fecha del final de la hoja | No se usan en el análisis |
| El texto alternativo de la figura del BCE pasa de «Captura de pantalla 2026-08-13 115035.png» a una descripción | Más informativo y accesible; no revela nombres de ficheros locales |

## 2. Organización del código

| Cambio | Motivo |
|---|---|
| El código pasa a módulos en `src/monetaria/` (datos, contrastes, modelos, predicción, producción, monitorización, gráficos) | El mismo código sirve al análisis del TFG y a la producción |
| Los modelos se definen con una única clase `Especificacion` (retardos de Δln M, retardos de ΔEuríbor, niveles sí/no) | Construye exactamente las mismas matrices y nombres de variables que el cuaderno |
| Las decisiones metodológicas (especificación de cada ADF, retardos, valores críticos) están en `config/config.yaml` | Quedan visibles y en un solo sitio |
| Eliminadas las celdas duplicadas: el ADF y el contraste de Granger se ejecutaban dos veces | La primera copia del ADF mostraba además una salida antigua que no correspondía a su código (estadísticos de las series en diferencias distintos de los de la segunda copia) |
| Las tablas de resultados se muestran como tablas (`DataFrame`) en lugar de texto impreso | Se leen mejor en GitHub; los valores son los mismos |
| El análisis previo de las 8 series se resume en una tabla y los correlogramas se agrupan en dos figuras (niveles y diferencias) | Menos salida repetida; mismos contrastes y valores |
| La etiqueta del Ljung-Box pasa de «Q*(12-7)» a «Q(12)» | El p-valor se calcula con 12 grados de libertad (igual que Gretl), y la etiqueta anterior sugería otra cosa |

## 3. Reproducibilidad del cuaderno original

**Las salidas guardadas en Colab procedían de dos estados distintos de la sesión.** Los contrastes de una sola serie
(análisis previo, ADF, Engle-Granger) y los descriptivos se reproducen exactamente ejecutando el cuaderno de arriba
abajo. En cambio, las salidas de Granger, MCE, Bounds Test, ARDL y ARI corresponden a una muestra que empieza un mes
más tarde (primera diferencia en abril de 2003 en lugar de marzo), porque esas celdas se ejecutaron después de
re-ejecutar parte del cuaderno fuera de orden. La primera copia (duplicada) del ADF mostraba, para las series en
diferencias, cifras de ese mismo estado.

El repositorio muestra la **ejecución limpia de arriba abajo**, que es la única reproducible. Las diferencias son
pequeñas y ninguna conclusión cambia:

| Resultado (Python) | Salida guardada en Colab | Ejecución limpia |
|---|---|---|
| Bounds Test M1 (F) | 7,58 | 7,31 |
| Efecto a largo plazo θ* | −0,296 | −0,302 |
| Velocidad de ajuste | 0,0038 | 0,0037 |
| Efecto impacto | −0,0058 | −0,0055 |
| Efecto total (ARDL en incrementos) | −0,0212 | −0,0212 |
| Retardo medio | 4,38 meses | 4,38 meses |
| Granger M1 (p) | 0,089 | 0,088 |

El test `test_reproduccion_tfg.py` comprueba los dos casos: la ejecución limpia y las salidas originales con la
muestra desplazada.

**Muestra efectiva.** En el Excel, M3 e IPCA no tienen dato de septiembre de 2024, así que al eliminar las filas
incompletas (como hacía el cuaderno original) todas las estimaciones de Python terminan en agosto de 2024. Se mantiene
este comportamiento y se explica en una nota del cuaderno 01.

**Dato erróneo en M2.** El valor de M2 de septiembre de 2024 (0,0044) no es un saldo en millones de euros. Se deja
vacío en el CSV. No afecta a ningún resultado, porque esa fila ya se descartaba.

**Fuente del Euríbor.** El Euríbor a 6 meses procede del ECB Data Portal (serie `FM.M.U2.EUR.RT.MM.EURIBOR6MD_.HSTA`),
no de Eurostat como figuraba en la descripción de los datos. Se corrige.

**Diferencias con Gretl.** Con todos los datos disponibles (desde enero de 2002) las estimaciones de Python quedan a
menos de un 2 % de las de Gretl (por ejemplo, Ljung-Box del MCE 12,05 frente a 12,09), lo que apunta a que buena parte
de la discrepancia se debe a la muestra más que a las librerías. La muestra del cuaderno no se ha cambiado.

## 4. Correcciones de cálculo aplicadas

| Cambio | Efecto |
|---|---|
| **FACP calculada por Durbin-Levinson** (`method="ywm"`), como Gretl. El original usaba el valor por defecto de statsmodels (`"ywadjusted"`) | En las series en niveles el método anterior daba autocorrelaciones parciales imposibles (14,26 o −4,56, cuando deben estar entre −1 y 1). No cambia ningún contraste ni conclusión |
| **Etiquetas de los subperiodos del gráfico de M3**: el original estaba desplazado un tramo (2003–2008 aparecía como «Crisis financiera global») | Ahora coinciden con la descripción del propio texto del TFG |
| **Signo del efecto total del ARDL en incrementos**: se presenta como β₂/(1−Σα) = −0,0212 en lugar de −β₂/(1−Σα) = +0,0212 | Mismo número, con el signo que corresponde a una caída |
| Texto del efecto impacto: «un incremento del 1 % en el Euríbor» → «de 1 punto porcentual» | El Euríbor ya está en %; una subida de 1 punto (no del 1 %) es lo que mide el coeficiente |
| **Efecto total del ARDL en incrementos: 21,4 % → 2,1 %** (texto tras el ARDL y conclusiones) | Con los coeficientes de Gretl del TFG, β₂/(1 − α₁ − α₃ − α₄) = −0,0092 / (1 − 0,2604 − 0,1598 − 0,1479) = −0,0213. La cifra −0,2137 tenía la coma desplazada un lugar. El cuaderno incluye una nota visible con la corrección |
| **Retardo medio:** se mantienen los 4,4 meses del TFG y se añade una nota con el valor de horizonte completo (5,2 meses) | El cálculo del TFG trunca la distribución a 13 meses, que recogen el 94 % del efecto |
| Efecto a largo plazo en el texto: «(−0,296)» → «(−0,29 en el TFG)» y «26–30 %» → «25–30 %» | −0,296 era la cifra de la salida antigua de Colab; exp(−0,29) − 1 = −25 % |

## 5. Erratas conocidas

- **Tabla del Bounds Test, M3, Caso V: «3.00 < 5.56».** El límite inferior del Caso V con k = 1 al 5 % es 6,56, como en
  la fila de M2. La conclusión (no cointegración) no cambia, y la tabla se mantiene como en el TFG.

## 6. Añadidos nuevos (no estaban en el TFG)

| Añadido | Dónde |
|---|---|
| Cuaderno de producción: solo con datos posteriores al TFG (primera predicción evaluada: oct-2024), para evitar filtración de información; previsión con bandas | `notebooks/02_modelo_en_produccion.ipynb` |
| Ciclo mensual: contrastes → decisión → reestimación → predicción → alertas | `src/monetaria/produccion.py` |
| Descarga y validación de datos desde la API pública del BCE, con control de revisiones | `src/monetaria/datos.py` |
| Respuesta dinámica de M1 a una subida permanente de 1 pp del Euríbor según los dos modelos del TFG (multiplicadores acumulados del ARDL en incrementos y simulación del MCE), mostrada en la portada | `modelos.respuesta_mce`, `graficos.respuesta_dinamica`, `scripts/figuras_tfg.py` |
| Error típico del efecto a largo plazo por el método delta | `modelos.efectos_mce` |
| Efecto a largo plazo exacto, exp(θ*) − 1, y vida media del desequilibrio | `modelos.efectos_mce` |
| Ejecución automática mensual con GitHub Actions (datos, previsión, informe y re-ejecución del cuaderno 02) | `.github/workflows/produccion-mensual.yml` |
| Alertas de producción. La de raíz unitaria en diferencias se emite solo cuando cambia el estado, porque en Python el ADF de Δln M2 y Δln M3 queda cerca del 5 % durante casi toda la muestra (discrepancia ya anotada con Gretl) | `produccion.paso_mensual` |
| Tests automáticos, incluida la reproducción exacta de los resultados del TFG | `tests/` |
| Sección *Previsión actual* en la portada (tabla, panel de figuras y alertas) y evaluación fuera de muestra desde oct-2024 (gráficos de real frente a previsto, RMSE, cobertura y Diebold-Mariano), reescritas automáticamente cada mes | `README.md`, `informe.seccion_readme`, `informe.seccion_evaluacion` |
| Comprobación de seguridad antes de cada commit (hook local), en cada push y antes de cada guardado mensual: bloquea ficheros Excel/Word/PDF/credenciales, ficheros de más de 5 MB, rutas personales, tokens y los textos de `.patrones_privados` | `scripts/comprobar_seguridad.sh`, `.githooks/pre-commit` |
| Licencias separadas: MIT para el código y CC BY 4.0 para textos y figuras propias | `LICENSE`, `LICENCIA-CONTENIDO.md` |

### Supuestos introducidos para la producción

- **M2 y M3, Bounds Test y significación del Euríbor.** El TFG recoge los resultados de estos contrastes (F = 1,95 /
  1,48 y p = 0,29 / 0,32), pero no sus especificaciones. Para repetirlos cada mes se usa el ARI(3,1) del TFG más
  ΔEuríbor en t, t−1 y t−2 (y los niveles retardados para el Bounds Test). El cuaderno 02 comprueba que, con la muestra
  del TFG, estas especificaciones llevan a las mismas conclusiones.
- **M1 sin Euríbor.** Si algún mes el Euríbor dejara de ser significativo para M1, el modelo de reserva es el ARDL en
  incrementos sin el término del Euríbor (retardos 1, 3 y 4 de Δln M1).
- **Proyección del Euríbor.** AR(1) en diferencias sin constante, justificado por la FACP de ΔEuríbor, el contraste de
  media nula y la exogeneidad de Granger del propio TFG.
- **Bandas de predicción.** Bootstrap conjunto de residuos (2.000 trayectorias). No incluyen la incertidumbre de los
  parámetros.
