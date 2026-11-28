# INFORME · agente B

## Configuración recomendada

(pendiente)

## Resultados en simulador

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|
| B2 · sin mitigar, 6 q / 2 pasos | ninguno: Aer `density_matrix` + modelo PL sintético conocido | 0,85651 | 0,68991 (exacto 0,75000) | 0,06009 | — (precisión 0, 1 modelo, determinista) | 1 | — (valor exacto, sin disparos) | — | Modelo `resultados/pna/modelo_sintetico_b2.json` |
| B2 · PNA (quickstart: err/obs 100 000, atol 1e‑5), 6 q / 2 pasos | ídem | 0,99967 | 0,74989 | 0,00011 (espejo 0,00033) | — (ídem) | norma‑1 obs. mitigado: 1,114 (circuit, 4 términos); 1,298 (espejo, 32 términos) | — | — | CPU 4,3 s / 4,9 s con 4 procesos. Mismo modelo para ruido y mitigación (caso ideal) |
| B3 · sin mitigar, 15 q, espejo corto 4+4 y `circuit` | FakeTorino, Aer MPS sin truncamiento, ruido = modelo de A3 | 0,8398 ± 0,0240 | 0,5820 ± 0,0360 (exacto 0,6953) | 0,1602 (espejo corto); 0,1133 (`circuit`) | 1 semilla (1234); barra por aleatorización | 1 | 512 × 1 | ver nota | Elemento sin mitigar del contrato (base Z) |
| B3 · PNA (err/obs 1000, base Z con todos los términos diagonales), 15 q, espejo corto | ídem | **1,0183 ± 0,0123** | **0,7379 ± 0,0211** | 0,0183 (1,5 σ) espejo corto; 0,0426 (2,0 σ) `circuit` | 1 semilla (1234) | ‖Õ_Z‖₁ medido 1,180 (espejo corto: Õ 1000 términos, ‖Õ‖₁ 1,442, 33 diagonales = 81,8 %) y 1,214 (`circuit`: ‖Õ‖₁ 1,414, 19 diagonales = 85,8 %) | 2048 × 1 por circuito | ver nota | Propagación 19,8 s / 18,8 s (4 procesos); Executor 23 s / 674 s. X/Y del top 10 = 4,8 % / 3,9 % de ‖Õ‖₁ (< 5 %) → solo base Z |

Nota sobre `circuit`: PNA (0,738) queda por encima del exacto (0,695) a 2,0 σ, con una sola semilla.
Posibles causas, **no comprobadas**: ruido estadístico (el sin mitigar, con 512 disparos, tiene
± 0,036), o el sesgo de no medir los términos con X/Y de Õ (14 % de ‖Õ‖₁ en `circuit`, cuyo estado no
es diagonal en Z, a diferencia del espejo). Más semillas o medir K = 10 con sus bases lo aclararían.

Tiempo de QPU estimado (fórmula): PNA no añade circuitos; por circuito son 2 elementos (2048 + 512
aleatorizaciones × 1 disparo = 2560 ejecuciones). Con la cifra orientativa de ~2–3 ms por ejecución
en Heron (no comprobado aquí, la fija C con su tabla de tiempos), ≈ 5–8 s de QPU por circuito.

Control: el quickstart oficial (10 q, 3 pasos, rzz) da exactamente lo publicado: 207 términos;
ideal 0,8073, ruidoso 0,6431, PNA 0,8071 (7,4 s). Datos: `resultados/pna/b2_pna_pequeno.json`.

## Riesgos al pasar a la QPU real

(pendiente)
