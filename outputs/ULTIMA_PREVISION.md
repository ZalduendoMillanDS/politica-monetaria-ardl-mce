# Previsión de agregados monetarios — datos hasta octubre de 2026

*Generado automáticamente el 2026-12-03 07:34 UTC. No es una recomendación de inversión.*

## Datos

- Último mes con M1, M2 y M3 publicados: **2026-10** (284 observaciones desde 2003).
- Último Euríbor 6m publicado: **2026-11** (se usa el dato observado de 2026-11 en lugar de proyectarlo).

## Modelo elegido este mes (regla de decisión del TFG)

| Agregado | Modelo | Motivo |
|---|---|---|
| M1 | MCE (corrección del error) | Bounds F = 7.85 > límite superior → cointegración → MCE |
| M2 | ARI (sin Euríbor) | Bounds F = 1.88 (no cointegración); Euríbor no significativo (p = 0.264) → ARI |
| M3 | ARI (sin Euríbor) | Bounds F = 1.02 (no cointegración); Euríbor no significativo (p = 0.121) → ARI |

## Contrastes

| Agregado | Bounds F (Caso III) | Granger p (exogeneidad) | Euríbor p (ARDL) | Ljung-Box p | CUSUM p |
|---|---|---|---|---|---|
| M1 | 7.85 | 0.083 | 0.001 | 0.350 | 0.380 |
| M2 | 1.88 | 0.102 | 0.264 | 0.142 | 0.063 |
| M3 | 1.02 | 0.596 | 0.121 | 0.221 | 0.083 |

## Resultados del TFG reestimados con los datos de este mes (M1)

- Efecto a largo plazo θ*: **-0.3237** (error típico 0.0978)
- Velocidad de ajuste: **0.0029** por mes
- Efecto impacto: **-0.00543**
- Efecto total (ARDL en incrementos): **-0.0204**
- Retardo medio: **4.41** meses (horizonte 13) · 5.23 (exacto)

## Alertas

Sin alertas este mes.

## Previsión (crecimiento interanual, modelo adaptativo)

| Agregado | Mes | h | Previsión (% interanual) | Banda 90 % |
|---|---|---|---|---|
| M1 | 2026-11 | 1 | 3,13 | [2,4 – 3,7] |
| M1 | 2027-01 | 3 | 1,64 | [0,1 – 3,5] |
| M1 | 2027-04 | 6 | 0,90 | [-1,8 – 4,2] |
| M1 | 2027-10 | 12 | 0,05 | [-5,1 – 6,5] |
| M2 | 2026-11 | 1 | 3,63 | [3,2 – 4,1] |
| M2 | 2027-01 | 3 | 3,07 | [2,0 – 4,1] |
| M2 | 2027-04 | 6 | 3,33 | [1,3 – 5,5] |
| M2 | 2027-10 | 12 | 4,18 | [0,5 – 8,2] |
| M3 | 2026-11 | 1 | 3,69 | [3,2 – 4,2] |
| M3 | 2027-01 | 3 | 3,49 | [2,3 – 4,7] |
| M3 | 2027-04 | 6 | 3,72 | [1,5 – 5,9] |
| M3 | 2027-10 | 12 | 4,12 | [0,2 – 8,4] |

![M1](figuras/prevision_M1.png)

![Euríbor](figuras/prevision_euribor.png)
