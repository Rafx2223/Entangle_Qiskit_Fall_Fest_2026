# Resumen de resultados (generado por qpu/figura_principal.py)

Exacto (statevector, solo referencia): 0.6953. Combinación: `combinado_20261128_183832.json`.

| Ejecución | Backend | Sin mitigar | SLC+TREX sin PS | SLC edge+TREX | |error| vs exacto | Espejo corto (z) | Válida |
|---|---|---|---|---|---|---|---|
| sim. ruido | FakeTorino | 0.6318 ± 0.0171 | — | 0.6933 ± 0.0182 | 0.0020 | 1.0122 (1.6σ) | — |
| ejecución 1 (`dc5fi4dhdvas73br3c2g`) | ibm_fez | 0.5272 ± 0.0033 | 0.6743 ± 0.0210 | 0.7138 ± 0.0223 | 0.0185 | 0.9836 (0.8σ) | sí |
| miguel_1 (`dc5gsamq4uuc73aa95r0`) | ibm_kingston | no medido | 0.6577 ± 0.0071 | 0.6871 ± 0.0074 | 0.0082 | 1.0093 (1.3σ) | sí |
| rafa_2 (`dc5funthdvas73br3q30`) | ibm_kingston | 0.5848 ± 0.0032 | 0.6614 ± 0.0100 | 0.6963 ± 0.0107 | 0.0009 | 0.9920 (0.8σ) | sí |
| rafa_3 (`dc5gehlhdvas73br4drg`) | ibm_kingston | no medido | 0.6359 ± 0.0083 | 0.6696 ± 0.0088 | 0.0258 | 0.9792 (2.7σ) | no |
| **COMBINADO** | — | — | — | **0.6918 ± 0.0059** | **0.0036** | χ²/gl = 0.77 | 3 válidas |
