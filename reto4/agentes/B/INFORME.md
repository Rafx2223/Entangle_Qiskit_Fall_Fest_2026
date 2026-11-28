# INFORME · agente B

## Configuración recomendada

(pendiente)

## Resultados en simulador

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|
| B2 · sin mitigar, 6 q / 2 pasos | ninguno: Aer `density_matrix` + modelo PL sintético conocido | 0,85651 | 0,68991 (exacto 0,75000) | 0,06009 | — (precisión 0, 1 modelo, determinista) | 1 | — (valor exacto, sin disparos) | — | Modelo `resultados/pna/modelo_sintetico_b2.json` |
| B2 · PNA (quickstart: err/obs 100 000, atol 1e‑5), 6 q / 2 pasos | ídem | 0,99967 | 0,74989 | 0,00011 (espejo 0,00033) | — (ídem) | norma‑1 obs. mitigado: 1,114 (circuit, 4 términos); 1,298 (espejo, 32 términos) | — | — | CPU 4,3 s / 4,9 s con 4 procesos. Mismo modelo para ruido y mitigación (caso ideal) |

Control: el quickstart oficial (10 q, 3 pasos, rzz) da exactamente lo publicado: 207 términos;
ideal 0,8073, ruidoso 0,6431, PNA 0,8071 (7,4 s). Datos: `resultados/pna/b2_pna_pequeno.json`.

## Riesgos al pasar a la QPU real

(pendiente)
