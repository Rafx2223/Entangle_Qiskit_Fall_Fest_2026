# INFORME · agente B

## Configuración recomendada

**`max_err_terms` = `max_obs_terms` = 1000, `inject_noise_before=False`, medir en la base Z todos los
términos de Õ diagonales en Z, 2048 × 1 mitigado + 512 × 1 sin mitigar** (lo que usa
`src/pna/pipeline.py` por defecto). Justificación (B4 reducido, solo CPU,
`resultados/pna/b4_barrido_max_obs.json`, figura `resultados/pna/figuras/b4_max_obs.png`):

| Elemento | max_obs_terms | CPU (s, 4 proc.) | Términos | ‖Õ‖₁ | coef. Z6Z7 | Diagonales en Z | ‖Õ_Z‖₁ (medido) | X/Y top 10 |
|---|---|---|---|---|---|---|---|---|
| espejo corto | 1 000 | 19,1 | 1 000 | 1,442 | 1,16670 | 33 (81,8 %) | 1,1803 | 4,8 % |
| espejo corto | 10 000 | 33,2 | 10 000 | 1,511 | 1,16682 | 98 (78,3 %) | 1,1831 | 5,0 % |
| espejo corto | 50 000 | 93,1 | 49 999 | 1,548 | 1,16700 | 187 (76,7 %) | 1,1869 | **5,7 %** |
| `circuit` | 1 000 | 17,7 | 1 000 | 1,414 | 1,20836 | 19 (85,8 %) | 1,2138 | 3,9 % |
| `circuit` | 10 000 | 39,1 | 10 000 | 1,601 | 1,20850 | 72 (76,4 %) | 1,2222 | 4,7 % |
| `circuit` | 50 000 | 133,1 | 50 000 | 1,780 | 1,20870 | 177 (68,9 %) | 1,2258 | 4,9 % |

- El coeficiente de Z6Z7, que domina lo que se mide, cambia menos de 3·10⁻⁴ entre 1 000 y 50 000.
- La norma de lo que se mide (‖Õ_Z‖₁) cambia menos de un 1 % (0,007 en el espejo corto y 0,012 en
  `circuit`); la variación del valor medido queda acotada, orientativamente, por ese orden.
- Subir `max_obs_terms` multiplica el tiempo de CPU por 5–7 y hace crecer ‖Õ‖₁ con términos X/Y que no
  medimos; con 50 000 el espejo corto supera el umbral del 5 % del vigilante (el pipeline se pararía).
- No hecho (B4 reducido por el integrador): barrido de `max_err_terms`, `search_step` y nº de términos
  medidos, y simular las configuraciones (el efecto real sobre el valor no está comprobado).

## Resultados en simulador

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|
| B2 · sin mitigar, 6 q / 2 pasos | ninguno: Aer `density_matrix` + modelo PL sintético conocido | 0,85651 | 0,68991 (exacto 0,75000) | 0,06009 | — (precisión 0, 1 modelo, determinista) | 1 | — (valor exacto, sin disparos) | — | Modelo `resultados/pna/modelo_sintetico_b2.json` |
| B2 · PNA (quickstart: err/obs 100 000, atol 1e‑5), 6 q / 2 pasos | ídem | 0,99967 | 0,74989 | 0,00011 (espejo 0,00033) | — (ídem) | norma‑1 obs. mitigado: 1,114 (circuit, 4 términos); 1,298 (espejo, 32 términos) | — | — | CPU 4,3 s / 4,9 s con 4 procesos. Mismo modelo para ruido y mitigación (caso ideal) |
| B3 · sin mitigar, 15 q, espejo corto 4+4 y `circuit` | FakeTorino, Aer MPS sin truncamiento, ruido = modelo de A3 | 0,8398 ± 0,0240 | 0,5820 ± 0,0360 (exacto 0,6953) | 0,1602 (espejo corto); 0,1133 (`circuit`) | 1 semilla (1234); barra por aleatorización | 1 | 512 × 1 | ver nota | Elemento sin mitigar del contrato (base Z) |
| B3 · PNA (err/obs 1000, base Z con todos los términos diagonales), 15 q, **media de 3 semillas** | FakeTorino, Aer MPS sin truncamiento, ruido = modelo de A3 | **1,0130 ± 0,0072** | **0,7356 ± 0,0122** | 0,0130 (1,8 σ) espejo corto; **0,0403 (3,3 σ)** `circuit` | 3 semillas: 0,0057 (espejo corto), 0,0023 (`circuit`) | ‖Õ_Z‖₁ 1,180 / 1,214 (varianza × ~1,4–1,5) | 2048 × 1 + 512 × 1 por circuito y semilla | ≈ 5–8 s por circuito (ver nota, no comprobado) | Sesgo sistemático en `circuit` (ver abajo) |
| B3 · PNA, 15 q, semilla 1234 (primera ejecución) | ídem | **1,0183 ± 0,0123** | **0,7379 ± 0,0211** | 0,0183 (1,5 σ) espejo corto; 0,0426 (2,0 σ) `circuit` | 1 semilla (1234) | ‖Õ_Z‖₁ medido 1,180 (espejo corto: Õ 1000 términos, ‖Õ‖₁ 1,442, 33 diagonales = 81,8 %) y 1,214 (`circuit`: ‖Õ‖₁ 1,414, 19 diagonales = 85,8 %) | 2048 × 1 por circuito | ver nota | Propagación 19,8 s / 18,8 s (4 procesos); Executor 23 s / 674 s. X/Y del top 10 = 4,8 % / 3,9 % de ‖Õ‖₁ (< 5 %) → solo base Z |

### B3 con 3 semillas (1234, 1235, 1236) · `resultados/pna/b3_semillas.json`

Barra combinada = √(Σσᵢ²)/3 con las barras por aleatorización; dispersión = desv. típica entre semillas.

| Elemento | Valores por semilla | Media ± barra combinada | Dispersión | Exacto (solo calibrar) | \|error\| |
|---|---|---|---|---|---|
| espejo corto · PNA | 1,0183 / 1,0070 / 1,0137 | **1,0130 ± 0,0072** | 0,0057 | 1 | 0,0130 (1,8 σ) |
| espejo corto · sin mitigar | 0,8398 / 0,8398 / 0,8633 | 0,8477 ± 0,0135 | 0,0135 | 1 | 0,1523 |
| `circuit` · PNA | 0,7379 / 0,7356 / 0,7333 | **0,7356 ± 0,0122** | 0,0023 | 0,6953 | **0,0403 (3,3 σ)** |
| `circuit` · sin mitigar | 0,5820 / 0,5703 / 0,6328 | 0,5951 ± 0,0205 | 0,0332 | 0,6953 | 0,1003 |

(El sin mitigar del espejo corto da el mismo valor con 1234 y 1235: 512 disparos dan saltos de 1/512 y
la 1236 da otro; lo tomo como coincidencia, sin comprobar los datos en bruto.)

**`circuit` queda a 3,3 σ por encima del exacto con 3 semillas: es un sesgo, no ruido estadístico**
(las tres semillas coinciden a ± 0,002). PNA reduce el error de 0,100 a 0,040, pero no lo elimina.
Causa probable (**no comprobada**): los términos de Õ con X/Y que no medimos. En `circuit` pesan el
**14,2 % de ‖Õ‖₁ (≈ 0,20 de 1,414)**; como el estado de `circuit` no es diagonal en Z, sus valores
esperados no son nulos y su suma puede aportar un sesgo de este orden (cota |sesgo| ≤ 0,20). En el
espejo corto pesan el 18,2 % (≈ 0,26), pero el estado ideal es |0…0⟩ y los X/Y valen ≈ 0, por eso ahí
el sesgo es pequeño (0,013). La truncación de Õ influye menos: en B4 la parte medida (‖Õ_Z‖₁) cambia
< 0,012 al pasar de 1 000 a 50 000 términos.

Qué haría falta para corregirlo (no cambiado en el pipeline, por instrucción del vigilante): medir
también los términos con X/Y mayores de Õ, p. ej. los del top 10 o top 30 (6 o 16 bases; 512 × 1 cada
una), lo que obliga a tener varias bases en el elemento mitigado (eje de bases en `basis_changes`) o
más elementos que los 2 del contrato v2, y por tanto una decisión del integrador. Comprobarlo en
simulador costaría ~11 min por semilla de `circuit` y base extra.

Tiempo de QPU estimado (fórmula): PNA no añade circuitos; por circuito son 2 elementos (2048 + 512
aleatorizaciones × 1 disparo = 2560 ejecuciones). Con la cifra orientativa de ~2–3 ms por ejecución
en Heron (no comprobado aquí, la fija C con su tabla de tiempos), ≈ 5–8 s de QPU por circuito.

Control: el quickstart oficial (10 q, 3 pasos, rzz) da exactamente lo publicado: 207 términos;
ideal 0,8073, ruidoso 0,6431, PNA 0,8071 (7,4 s). Datos: `resultados/pna/b2_pna_pequeno.json`.

### Diagnóstico del sesgo (16:55, `src/pna/b6_sesgo.py` → `resultados/pna/b6_sesgo.json`)

Evaluando Õ (1000 términos) sobre el estado **ideal** con Statevector (solo calibrar, orden de
magnitud): la parte X/Y de `circuit` aporta solo **−0,0107**. Explica como mucho ~¼ del sesgo
observado (+0,040), así que **la hipótesis de los términos X/Y es incompleta**. Medir los K mayores
términos X/Y dejaría sin medir −0,0007 (K = 10, 8 bases), −0,00006 (K = 30, 18 bases).
Pista: el ruidoso exacto de A3 para `circuit` es 0,6162 ± 0,0021 → factor efectivo 0,6953/0,6162 ≈
1,128, mientras que el coeficiente de Z6Z7 en Õ es 1,208: apunta a **sobrecorrección** (origen no
comprobado: truncación de los generadores con `max_err_terms` = 1000 —B4 no la barrió—, o colocación
/orden del ruido en PNA frente al simulador). Comprobaciones propuestas: `max_err_terms` = 10 000,
`inject_noise_before=True` como control, y medir X/Y con K = 10.

### B6 · ¿De dónde sale el sesgo? (FakeTorino, modelo de A3; 18:00–18:15)

Decisión del vigilante (18:00): volver al modelo sintético y subir a 10 000 términos.
`src/pna/b6_torino.py clasico` → `resultados/pna/b6_torino_clasico.json`:

| Elemento | max_err / max_obs | inject_noise_before | coef. Z6Z7 | ‖Õ‖₁ | ‖Õ_Z‖₁ | CPU (s) |
|---|---|---|---|---|---|---|
| espejo corto | 1000 / 1000 | False | 1,16670 | 1,4421 | 1,1803 | 18 |
| espejo corto | 10 000 / 1000 | False | 1,16663 | 1,4438 | 1,1803 | 18 |
| espejo corto | 1000 / 1000 | True (control) | 1,16669 | 1,4439 | 1,1804 | 18 |
| `circuit` | 1000 / 1000 | False | 1,20836 | 1,4140 | 1,2138 | 19 |
| `circuit` | 10 000 / 1000 | False | 1,20917 | 1,4183 | 1,2146 | 25 |
| `circuit` | 1000 / 1000 | True (control) | 1,20836 | 1,4139 | 1,2142 | 19 |

→ **`max_err_terms` y `inject_noise_before` no son la causa** (el coeficiente de Z6Z7 cambia < 10⁻³).
(El argumento del factor efectivo 1,128 de 16:55 no era concluyente: el resto de términos de Õ también
corrige.) Comprobado además que las semillas del Executor local son independientes
(`src/pna/b6_semillas_check.py`: 49 % de bits iguales, 0 aleatorizaciones idénticas): la poca dispersión
de las 3 semillas de `circuit` es casualidad (~1 %).

Valor de Õ sobre el estado **ideal** de `circuit` (Statevector; solo calibrar, indica cómo cambia Õ):

| max_err / max_obs | ⟨Õ⟩ | ⟨Õ_Z⟩ | ⟨Õ_XY⟩ |
|---|---|---|---|
| 1000 / 1000 | 0,8273 | 0,8380 | −0,0107 |
| 10 000 / 1000 | 0,8276 | 0,8386 | −0,0110 |
| 1000 / 10 000 | 0,8186 | 0,8346 | −0,0160 |
| 10 000 / 10 000 | 0,8187 | 0,8351 | −0,0164 |
| 10 000 / 50 000 | 0,8112 | 0,8319 | −0,0207 |

→ **La causa más probable es la truncación de Õ por `max_obs_terms` + los términos X/Y no medidos.**
⟨Õ⟩ no converge con `max_obs_terms` (baja ~0,008 por década, sin estabilizarse en 50 000), y con
50 000 términos lo que medimos (Õ_Z de 1000) se aleja del Õ completo en ≈ 0,027 sobre el estado ideal
(≈ 0,024 en el ruidoso, orientativo). Eso explica algo más de la mitad del +0,040 observado; el resto,
probablemente la cola que sigue truncada más allá de 50 000. **No comprobado con simulación.**
Consecuencia: para quitar el sesgo, PNA necesita `max_obs_terms` grande **y** medir muchos términos X/Y
(muchas bases), lo que encarece mucho la medida.

**Simulación de comprobación (18:49)** — `circuit`, FakeTorino + A3, MPS, semilla 1234,
`max_err_terms` = `max_obs_terms` = 10 000, **K = 10** (7 bases; queda sin medir el 19,4 % de ‖Õ‖₁ = 1,61):
`resultados/pna/b6_torino_circuit_e10000_o10000_K10_s1234.json`, 2043 s (Executor 1976 s).

| | Valor | Barra | \|error\| vs 0,6953 |
|---|---|---|---|
| PNA, K = 10, 10 000 términos | **0,7274** | 0,0212 | 0,032 (1,5 σ) |
| (B3) PNA, solo Z, 1000 términos, misma semilla | 0,7379 | 0,0211 | 0,043 |
| (B3) media de 3 semillas | 0,7356 | 0,0122 | 0,040 (3,3 σ) |
| sin mitigar (512 × 1) | 0,6445 | 0,0338 | — |

Por base: la principal (Z) da 0,7374 y las 6 extra suman **−0,0099** (la mayor, −0,0074). Encaja con la
estimación en el estado ideal (parte X/Y ≈ −0,016). Con una sola semilla y ± 0,021 no se puede afirmar más:
el resultado se mueve hacia el exacto en la cantidad esperada, pero queda un exceso de ~0,02–0,03 que,
según la tabla de ⟨Õ⟩ ideal, vendría de la cola de Õ todavía truncada (no comprobado).

**Coste frente a SLC (punto 4 de B6)** — desviación por disparo de cada base (de esta simulación):
0,956 en la principal y 0,005–0,020 en las extra. Con reparto óptimo (N_b ∝ desviación: ~94 % de los
disparos a la base principal), σ ≈ Σ s_b / √N: con 6 144 disparos 0,013 (el reparto 2048/512 dio 0,019);
**con 262 144 disparos, σ ≈ 0,002**, frente a ± 0,0107 de SLC (edge+TREX, Kingston, mismos disparos).
Estadísticamente PNA es ~5 veces más preciso, pero su **sesgo** en simulación con el modelo exacto
(0,02–0,04) es mayor que toda la barra de SLC. Las desviaciones por disparo son de FakeTorino + A3, no de
Kingston (no comprobado allí).

### B6 · Ejecución única propuesta en hardware: curva sesgo–varianza de PNA (19:15–19:26)

Idea (vigilante, 19:15): una sola ejecución que dé la curva sesgo–varianza que pide el cuaderno. Se
mide el top K = 300 de Õ (más los términos libres) y `posprocesar` calcula, **con los mismos datos**, PNA
con solo los K' mayores términos (`variantes["por_K"]`, K' = 1, 10, 30, 100, 300; node/edge, con/sin TREX).

Configuración (`src/pna/b6_curva.py`): Kingston, layout del modelo, `max_err_terms` = `max_obs_terms` =
10 000, K = 300, `QuantumProgram(shots=16)`, base principal 4096 aleatorizaciones, cada base extra 39,
sin mitigar 512. Prueba en seco con el modelo real de Kingston (`resultados/pna/b6_curva_seco.json`):

| Circuito | Bases | Elementos | Sin medir (‖Õ‖₁) | Disparos | Parte clásica |
|---|---|---|---|---|---|
| `circuit` | 108 | 109 | 8,9 % (de 1,460) | 140 496 | 50 s |
| espejo corto | 102 | 103 | 5,1 % (de 1,354) | 136 752 | 56 s |
| **Total** | | **212** | | **277 248** | 106 s |

(Para quedarse en 262 144 como SLC basta con bajar el sin mitigar a 32 aleatorizaciones o la base
principal a ~3600.) Barra esperada por circuito ≈ ± 0,005 (estimada con las desviaciones por disparo de
FakeTorino; no comprobado en Kingston).

Validación del código (FakeTorino + A3, espejo corto, MPS, pocas aleatorizaciones: principal 512, extras
8, sin mitigar 64; 97 bases; `resultados/pna/b6_curva_sim.json`): principal 1,0031 ± 0,0291;
K' = 1: 1,0118 · 10: 1,0068 · 30: 1,0032 · 100: 1,0030 · 300: 1,0033 (± 0,026–0,029). La curva sale de
los mismos datos y K' = 300 coincide con el principal (salvo los términos libres).

### B6 · Resultado en HARDWARE: PNA en ibm_kingston (28/11, 19:52–20:02)

Lanzado por la persona con `src/pna/qpu_pna.py` (instrucciones en `agentes/B/LANZAR_PNA.md`).
- Trabajo 1 · NoiseLearnerV3 **`dc5i605hdvas73br6vv0`** (19:52), cadena
  `[50, 51, 58, 71, 70, 69, 78, 89, 90, 91, 98, 111, 110, 109, 108]`, opciones de C (32 × 128, 1/2/4/8).
- Trabajo 2 · Executor **`dc5i7sanj2vs73dlie1g`** (19:56): 219 elementos, 266 256 disparos (16 por
  aleatorización; base principal 4096, extras 39, sin mitigar 32), Õ con 10 000 términos y K = 300.
- Archivos en `resultados/pna/qpu/`: `jobs_pna.json`, `modelo_kingston_dc5i605hdvas73br6vv0.json`,
  `metadatos_20261128_195642.json`, `crudo_dc5i7sanj2vs73dlie1g.npz` (datos en bruto) y
  `posprocesado_dc5i7sanj2vs73dlie1g.json`.

| Variante | Espejo corto (ideal 1) | `circuit` |
|---|---|---|
| Sin mitigar (32 × 16) | 0,8008 ± 0,0280 | 0,5469 ± 0,0411 |
| PNA sin post-selección, sin TREX | 0,9135 ± 0,0032 | 0,6521 ± 0,0041 |
| **PNA node, sin TREX** | **1,0045 ± 0,0053** | **0,7145 ± 0,0074** |
| PNA edge, sin TREX | 0,9672 ± 0,0033 | 0,6884 ± 0,0045 |
| PNA node + TREX | 1,1975 ± 0,0062 | 0,7669 ± 0,0080 |
| PNA edge + TREX | 1,1531 ± 0,0039 | 0,7390 ± 0,0049 |

**Curva sesgo–varianza (mismos datos; node sin TREX):**

| K' (términos medidos) | 1 | 10 | 30 | 100 | 300 |
|---|---|---|---|---|---|
| espejo corto | 1,0215 ± 0,0043 | 1,0021 ± 0,0052 | 1,0044 ± 0,0053 | 1,0042 ± 0,0053 | 1,0043 ± 0,0053 |
| `circuit` | 0,7409 ± 0,0069 | 0,7221 ± 0,0073 | 0,7151 ± 0,0073 | 0,7147 ± 0,0073 | 0,7145 ± 0,0073 |

Lectura (criterio del equipo: el espejo corto decide; el exacto local NO se usa con datos de hardware):
- **node sin TREX** deja el espejo corto en 1,0045 ± 0,0053 (0,8 σ de 1): pasa la validación del punto 3
  de B6, ahora en hardware. Su `circuit`: **0,7145 ± 0,0074**.
- La curva converge a partir de K' ≈ 30: medir más términos ya no cambia el valor (< 0,001) y la barra
  apenas sube (0,0069 → 0,0073). Con K' = 1 (solo reescalar Z6Z7) el espejo se pasa (1,0215).
- **TREX sobrecorrige** (espejo corto 1,08–1,20 y saltos en `circuit` con K' = 100/300): con este reparto
  de disparos y bases X/Y los factores de TREX no son fiables. No comprobado por qué; no usarlo.
- edge sin TREX deja el espejo en 0,967 (≈ 10 σ por debajo de 1): peor que node.
- Barra: ± 0,0074 en `circuit` con ~133 000 disparos, frente a ± 0,0107 de SLC (edge+TREX, Kingston,
  262 144 disparos).

**Corrección (20:45): la sobrecorrección de TREX era un fallo de implementación nuestro.**
`executor_expectation_values` aplica los factores de TREX **por posición** a los términos del reverser
virtual, pero los calculábamos (`trex_factors`) sobre el observable canónico de
`map_observable_virtual_to_canonical` + `get_measurement_bases`, que ordena los términos de otra forma:
solo 5 de 38 (espejo corto) y 1 de 42 (`circuit`) quedaban en su sitio. Cada término recibía el factor de
otro (p. ej. Z6Z7, que pesa ~1,15, recibía el de un término de peso 8). Con un solo término (SLC, Z6Z7) no
pasa. Arreglado en `pna/pipeline._prep_alineado` (canónico con `apply_layout`, que conserva el orden).
Prueba unitaria con un mapa de medida sintético: ahora cada término recibe su factor (antes, error de
hasta 0,64 en el factor). El reprocesado sin conexión (`qpu_pna.py reposprocesar`) reproduce exactamente
los valores sin TREX; para los de TREX falta el mapa de medida del aprendizaje (lo exporta la persona).
Los valores «+ TREX» de la tabla de arriba **no son válidos**.

**Reprocesado con TREX corregido (21:05; mapa de medida `medida_dc5i605hdvas73br6vv0.json`, exportado por
la persona; `posprocesado_dc5i7sanj2vs73dlie1g_v2.json`):**

| Variante (K = 300, mismos datos) | Espejo corto (ideal 1) | `circuit` |
|---|---|---|
| sin post-selección, sin TREX | 0,9135 ± 0,0032 | 0,6521 ± 0,0041 |
| **sin post-selección + TREX** | **0,9834 ± 0,0035** | **0,7021 ± 0,0044** |
| **node, sin TREX** | **1,0045 ± 0,0053** | **0,7145 ± 0,0074** |
| node + TREX | 1,0813 ± 0,0057 | 0,7693 ± 0,0079 |
| edge, sin TREX | 0,9672 ± 0,0033 | 0,6884 ± 0,0045 |
| edge + TREX | 1,0412 ± 0,0036 | 0,7412 ± 0,0049 |

- Con el alineamiento corregido desaparecen los saltos de K' = 100/300 y la contribución inflada de los
  términos libres (principal = K' = 300 en todas las variantes). Mapa de medida razonable: fidelidad Z por
  qubit 0,944–0,992 (Z6Z7: 0,929, factor 1,077).
- Aun así, **post-selección + TREX sobrecorrige** (espejo 1,04–1,08): parece que post-seleccionar y luego
  corregir la lectura con el mapa completo cuenta dos veces parte del error. No comprobado. En nuestro
  caso no se cumple lo del tutorial (PS + TREX como lo mejor).
- Según el espejo corto (criterio del equipo; sin usar el exacto), lo mejor sigue siendo **node sin TREX**
  (1,0045, 0,8 σ) → `circuit` 0,7145 ± 0,0074; a continuación, **TREX sin post-selección** (0,9834, 1,7 % por
  debajo) → `circuit` 0,7021 ± 0,0044.

### B6 · PNA v2 en HARDWARE (ibm_kingston, configuración del tutorial adaptada; 28/11 20:51–21:40)

Lanzada por la persona (`qpu_pna.py`, `PNA_VERSION=v2`). Aprendizaje **`dc5j1f5hdvas73br8b60`** (64 × 128),
Executor **`dc5jbrmq4uuc73aad3k0`** (34 elementos, 331 776 disparos, 64 por aleatorización), cadena nueva de
menor error `[54, 55, 59, 75, 74, 73, 79, 93, 92, 91, 98, 111, 110, 109, 108]`, Õ con `max_err_terms` 10 000 /
`max_obs_terms` 50 000 / `search_step` 8, K = 30 (`circuit` 14 bases, sin medir 14 % de ‖Õ‖₁ = 1,387;
espejo corto 18 bases, 8,9 % de 1,275), TREX con el alineamiento ya corregido. Archivos en
`resultados/pna/qpu/` (`jobs_pna_v2.json`, `crudo_dc5jbrmq4uuc73aad3k0.npz`, `medida_dc5j1f5hdvas73br8b60.json`,
`posprocesado_dc5jbrmq4uuc73aad3k0.json`).

| Variante | Espejo corto (ideal 1) | `circuit` |
|---|---|---|
| sin mitigar | 0,8623 ± 0,0072 | 0,5864 ± 0,0133 |
| sin PS, sin TREX | 0,9120 ± 0,0016 | 0,6411 ± 0,0024 |
| sin PS + TREX | 0,9410 ± 0,0017 | 0,6613 ± 0,0025 |
| node, sin TREX | 0,9711 ± 0,0022 | 0,6807 ± 0,0040 |
| **node + TREX** | **1,0019 ± 0,0023** | **0,7022 ± 0,0042** |
| edge, sin TREX | 0,9577 ± 0,0016 | 0,6695 ± 0,0027 |
| edge + TREX | 0,9881 ± 0,0016 | 0,6906 ± 0,0028 |

Curva (node + TREX): `circuit` K' = 1: 0,7161 · 10: 0,7069 · 30: 0,7022; espejo corto 1,0073 · 1,0016 · 1,0019.

Lectura (criterio del equipo: espejo corto; sin exacto):
- **node + TREX deja el espejo corto en 1,0019 ± 0,0023 (0,8 σ de 1)**: con TREX bien alineado y la
  configuración del tutorial, PNA + post-selección + TREX es la mejor variante, como en el tutorial.
  Valor de `circuit`: **0,7022 ± 0,0042**.
- Frente a v1 (node sin TREX, 0,7145 ± 0,0074): diferencia 0,012 (1,4 σ combinado), compatible.
- Frente a SLC en Kingston (rafa_2: edge+TREX 0,696 ± 0,011; node sin TREX 0,699 ± 0,012): compatible a < 1 σ,
  con una barra ~2,5 veces menor.
- Por qué en v1 PS + TREX sobrecorregía y en v2 no: no comprobado. Diferencias: cadena (v2 con menor error
  de lectura según la calibración), aprendizaje con el doble de aleatorizaciones y 64 disparos por
  aleatorización.

## Riesgos al pasar a la QPU real

Todo lo de arriba es simulador con el **mismo** modelo para el ruido y para la mitigación: comprueba
que el pipeline está bien conectado, no predice el error en hardware (CLAUDE.md §6).

1. **Modelo aprendido ≠ ruido real.** En la QPU, Õ se calcula con el modelo de `NoiseLearnerV3`, que
   solo tiene términos locales (peso ≤ 2 en aristas) y se aprende en un momento distinto de la
   ejecución (deriva). Lo que no esté en el modelo no se corrige y deja un sesgo. El espejo corto es la
   prueba: si PNA no lo deja cerca de 1, no fiarse de `circuit`.
2. **Ruido no modelado**: lectura (no está en las capas de CZ → usar TREX: `posprocesar` lo aplica si
   se le pasa el resultado de `NoiseLearnerV3`; como SLC, toma la caja de medidas como último elemento),
   puertas de 1 qubit, crosstalk y fugas (la post-selección "node" ayuda).
3. **Sesgo por no medir los términos X/Y de Õ** (B3): +0,040 en `circuit` en simulador (3,3 σ). En la
   QPU puede ser parecido; corregirlo exige medir más bases (decisión del integrador, ver arriba).
4. **Convención de índices del modelo.** PNA asigna el `PauliLindbladMap` de cada caja a sus qubits
   físicos en orden creciente, como el modelo de A. Que `NoiseLearnerV3Result.to_pauli_lindblad_map()`
   use esa misma convención **no está comprobado** (A2 tampoco pudo, sin QPU). Si no coincide, la
   anti-noise iría a qubits equivocados.
5. **`inject_noise_before=False`** solo es correcto porque `encajonar` usa `inject_noise_site="after"`.
   Si alguien cambia el encajonado, hay que cambiarlo también.
6. **El pipeline se para** (ValueError) si con el modelo aprendido los términos X/Y del top 10 pesan
   más del 5 % de ‖Õ‖₁ (regla del vigilante), o si la disposición final no coincide con `layout`. C debe
   tenerlo previsto para no perder la ventana de QPU: comprobarlo en local con el modelo aprendido
   antes de enviar.
7. **Varianza**: ‖Õ_Z‖₁ ≈ 1,2, así que con 2048 × 1 la barra es ≈ ± 0,02. No basta para la zona de
   puntuación alta (|error| ≤ 0,001); más disparos solo reducen la parte estadística, no el sesgo.
8. **Tiempos**: parte clásica ≈ 20 s por circuito (multiproceso: `if __name__ == "__main__":`). El
   tiempo de QPU (≈ 5–8 s por circuito) usa una cifra orientativa por ejecución **no comprobada**; la
   fija C con su tabla de tiempos.
