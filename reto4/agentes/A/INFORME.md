# INFORME · agente A

## Configuración recomendada (A5 reducido, solo CPU)

- **`bias_tolerance = 0,001`** (o 0, prácticamente igual). El sesgo acotado queda ≤ 0,001, por debajo
  del umbral de los 100 puntos (|error| ≤ 0,001). Subir a 0,01 solo ahorra un 12 % de disparos en
  `circuit` (γ² 3,20 → 2,81) y un 8 % en el espejo corto (2,42 → 2,23), a cambio de hasta 0,01 de
  sesgo, que ya cuesta puntos. Como los disparos escalan con γ², ese ahorro equivale a reducir la
  barra estadística solo un 6 %: no compensa.
- **`timeout = 60`** para las cotas. Con 300 s salen exactamente los mismos γ y sesgos: en `circuit` y
  el espejo corto las cotas terminan en < 30 s. Solo en el espejo completo se agota el timeout
  (aviso en la salida), lo que puede sobreestimar su γ.
- **Aleatorizaciones necesarias (para C):**

  **N ≈ γ² · s² / ε²**

  - N: número de aleatorizaciones (en simulación, 1 disparo por aleatorización).
  - ε: barra de error que se quiere en el valor mitigado.
  - γ: el de SLC con el **modelo aprendido en la QPU** (`metadatos["circuitos"][...]["gamma"]` de
    `preparar_items`). En la QPU será distinto del de FakeTorino.
  - s: desviación típica de un estimador por aleatorización **sin el factor γ** (signo de PEC ×
    paridad Z6Z7 media de sus disparos). Medida en simulación (s = σ/γ, con σ = error × √N de las
    ejecuciones hechas): **`circuit` s = 0,922** (4 × 2048), **espejo corto s = 0,757** (8192),
    espejo completo s = 0,968 (2 × 8192). Con 1 disparo por aleatorización, s ≤ 1, así que
    N ≤ γ²/ε² es una cota segura. Con más disparos por aleatorización, s puede bajar algo, pero
    la parte del signo de PEC no baja.
  - La barra la domina el signo de PEC, que varía por aleatorización: conviene **muchas
    aleatorizaciones con pocos disparos cada una**.

  Ejemplo con el γ de FakeTorino + modelo de A3 (**en la QPU γ cambiará**; predicción, no
  convergencia medida):

  | Circuito | γ | s | N para ε = 0,02 | N para ε = 0,01 |
  |---|---|---|---|---|
  | espejo corto (4 + 4 pasos) | 1,553 | 0,757 | ≈ 3 500 | ≈ 14 000 |
  | espejo completo (8 + 8) | 4,116 | 0,968 | ≈ 40 000 | ≈ 159 000 |
  | `circuit` | 1,789 | 0,922 | ≈ 6 800 | ≈ 27 200 |

  Para validar en la QPU, el **espejo corto** es viable; el completo necesita ~10 veces más.
- **Post-selección:** variante principal de `posprocesar` = «node» + TREX + γ (celda 46 del
  laboratorio). También devuelve «edge» y sin post-selección, con y sin TREX, y para cada variante
  `fraccion_disparos_aceptados`. En la QPU, el integrador elige la variante con el espejo corto. En
  simulación la fracción aceptada es 1,000 (no hay errores de lectura ni fugas): con rechazos reales no
  está comprobada.
- Datos: `resultados/slc/barrido_bias_{circuit,espejo_corto}_t{60,300}.json`,
  `resultados/slc/a5_resumen.json`; figura `resultados/slc/figuras/a5_gamma2_frente_sesgo.png`.
- Fuera de A5 reducido por falta de tiempo: barrido medido de aleatorizaciones y SLC + DD.

## Resultados en simulador

Modelo de A3 inyectado (único ruido), FakeTorino, Aer MPS sin truncamiento, SLC con las opciones del
laboratorio (`bias_tolerance=1e-6`), 1 disparo por aleatorización, sin TREX (no hay ruido de lectura).

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|
| Sin mitigar (A3, circuito compacto) | FakeTorino + modelo A3 | 0,7190 ± 0,0039 | 0,6162 ± 0,0021 | (no se escribe aquí el exacto) | 1 semilla | 1 | 10 000 por circuito | no estimado | Aer statevector, ruido tras cada capa |
| SLC, espejo corto 4+4 | FakeTorino + modelo A3 | 1,0145 ± 0,0130 (sin mitigar 0,8667 ± 0,0055) | — | 0,0145 (1,1σ) | 1 semilla | γ 1,553 (γ² 2,41) | 8192 × 1 (+ 8192 sin mitigar) | no estimado | |
| SLC, espejo completo 8+8 | FakeTorino + modelo A3 | 1,0330 ± 0,0311 (s1235 1,0229 ± 0,0440; s1236 1,0430 ± 0,0440) | — | 0,033 (1,06σ) | 2 semillas (0,014) | γ 4,116 (γ² 16,9) | 2 × 8192 × 1 | no estimado | 3.ª semilla (s1234) parada por decisión del integrador |
| Sin mitigar, `circuit` (Executor) | FakeTorino + modelo A3 | — | 0,6318 ± 0,0171 | 0,064 | 1 semilla | 1 | 2048 × 1 | no estimado | Coincide con A3 (0,91σ): las dos formas de inyectar el ruido son equivalentes |
| **SLC, `circuit`** | FakeTorino + modelo A3 | — | **0,6933 ± 0,0182** | **0,0020 (0,11σ)** | 4 bloques con semillas 2001–2004: 0,039 | γ 1,789 (γ² 3,20) | 4 × 2048 × 1 = 8192 | no estimado | Bloques: 0,7321 / 0,6430 / 0,6832 / 0,7147 (± 0,036 cada uno) |

«Tiempo de QPU estimado»: **no estimado; lo calcula C con el backend real** (decisión del vigilante).

**Sobre los valores exactos:** la referencia exacta (`resultados/comun/referencia_local.json`,
`Statevector`) se usa **solo para calibrar el simulador** (columna |error|). El valor que se envía
con `check_result` sale de los job IDs de la QPU, no de aquí.

## Preparación común (A2)

- Layout FakeTorino (nivel 3): `[60, 61, 62, 63, 73, 82, 81, 80, 92, 99, 100, 101, 102, 103, 93]`.
- 2 capas únicas de CZ (7 CZ, 14 qubits cada una) + caja de medidas; `circuit` y espejo comparten
  las mismas refs. Referencia exacta del espejo: 1,000000 (solo calibrar).

## Modelo de ruido inyectado (A3)

- Despolarizante por CZ (opción 1, receta en `resultados/comun/modelo_ruido_FakeTorino.json`):
  105 tasas no nulas por capa, γ por capa 1,064 y 1,069.
- Sin mitigar con el modelo inyectado (Aer, 10 000 disparos, 1 semilla): espejo 0,7190 ± 0,0039;
  `circuit` 0,6162 ± 0,0021. Validado con muestreo independiente (0,003 σ).

## Riesgos al pasar a la QPU real

- (provisional) La convención de índices locales del modelo aprendido en hardware no está
  comprobada sin QPU; ver `PROGRESO.md`, A2.
