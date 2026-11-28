# Resumen de resultados (generado por qpu/figura_principal.py)

Exacto (statevector, solo referencia): 0.6953. Combinación: `combinado_20261128_232830.json`.

| Ejecución | Backend | Sin mitigar | SLC+TREX sin PS | SLC edge+TREX | |error| vs exacto | Espejo corto (z) | Válida |
|---|---|---|---|---|---|---|---|
| sim. ruido | FakeTorino | 0.6318 ± 0.0171 | — | 0.6933 ± 0.0182 | 0.0020 | 1.0122 (1.6σ) | — |
| ejecución 1 (`dc5fi4dhdvas73br3c2g`) | ibm_fez | 0.5272 ± 0.0033 | 0.6743 ± 0.0210 | 0.7138 ± 0.0223 | 0.0185 | 0.9836 (0.8σ) | sí |
| hermanos_1 (`dc5l78uq4uuc73aafeq0`) | ibm_kingston | no medido | 0.6565 ± 0.0073 | 0.6795 ± 0.0077 | 0.0159 | 0.9614 (5.5σ) | sí |
| miguel_1 (`dc5gsamq4uuc73aa95r0`) | ibm_kingston | no medido | 0.6577 ± 0.0071 | 0.6871 ± 0.0074 | 0.0082 | 1.0093 (1.3σ) | sí |
| miguel_2 (`dc5h57ts2omc738gotlg`) | ibm_kingston | no medido | 0.6496 ± 0.0066 | 0.6770 ± 0.0070 | 0.0183 | 0.9884 (1.7σ) | sí |
| miguel_3 (`dc5hu02nj2vs73dlho60`) | ibm_kingston | no medido | 0.6745 ± 0.0062 | 0.6923 ± 0.0064 | 0.0030 | 0.9753 (4.1σ) | sí |
| rafa_2 (`dc5funthdvas73br3q30`) | ibm_kingston | 0.5848 ± 0.0032 | 0.6614 ± 0.0100 | 0.6963 ± 0.0107 | 0.0009 | 0.9920 (0.8σ) | sí |
| rafa_3 (`dc5gehlhdvas73br4drg`) | ibm_kingston | no medido | 0.6359 ± 0.0083 | 0.6696 ± 0.0088 | 0.0258 | 0.9792 (2.7σ) | sí |
| PNA v1 (`dc5i7sanj2vs73dlie1g`, otro método, fuera del combinado) | ibm_kingston | — | — | 0.7145 ± 0.0074 (node_sin_trex) | 0.0192 | 1.0045 | — |
| PNA v2 (`dc5jbrmq4uuc73aad3k0`, otro método, fuera del combinado) | ibm_kingston | — | — | 0.7022 ± 0.0042 (node_trex) | 0.0069 | 1.0019 | — |
| PNA v3 (`dc5lo0eq4uuc73aag6ag`, otro método, fuera del combinado) | ibm_kingston | — | — | 0.7302 ± 0.0043 (node_trex) | 0.0349 | 1.0160 | — |
| **COMBINADO** | — | — | — | **0.6842 ± 0.0031** | **0.0111** | χ²/gl = 1.50 | 7 válidas |
