# Regla para elegir la mitigación con circuitos hermanos (fijada ANTES de tener datos)

Fijada por el integrador el 28/11/2026 ~20:20, antes de que exista ningún resultado de hermanos
(ni en simulador ni en hardware). El commit de este archivo es la prueba de la fecha.
Si algo de aquí cambia después de ver datos, se apunta como cambio, con fecha y motivo.

## Qué son los hermanos
El mismo circuito que el objetivo (mismas capas de 2 qubits, profundidad, layout y observable Z6Z7),
cambiando SOLO el ángulo de rx: θ = 3π/16 y θ = 5π/16 (el objetivo es θ = π/4, justo en medio). Comparten el modelo de
ruido aprendido. Su valor exacto (Statevector) SÍ se usa: para eso existen. El exacto del objetivo
sigue sin usarse para nada (regla 3).

## Datos
- Los hermanos van en los MISMOS trabajos del Executor que el objetivo (mismo aprendizaje de ruido).
- Para cada variante v y cada hermano j: media ponderada (1/σ²) sobre las ejecuciones que tengan
  hermanos → Ĉ(v, j) ± σ(v, j). Sesgo b(v, j) = Ĉ(v, j) − exacto(j).
- Validez de cada ejecución: la de combinar.py (regla v2, espejo corto |M − 1| ≤ 0,05), con el
  espejo de la variante v.

## Candidatas (7, ni una más)
En este ORDEN DE PREFERENCIA (de la más conservadora a la menos):
1. edge_trex (la actual)
2. node_trex
3. sin_ps_trex
4. edge_sin_trex
5. node_sin_trex
6. sin_ps_sin_trex
7. edge_trex normalizada por el espejo global (C/M con M combinado)

## Paso 1 · elegir variante
- Para cada candidata: error medio MAE(v) = media de |b(v, j)| sobre los 2 hermanos, con su σ propagada
  (σ_MAE = ½·sqrt(σ₁² + σ₂²)).
- v_min = la de menor MAE.
- Se queda la PRIMERA de la lista de preferencia cuya MAE sea compatible con la de v_min
  (diferencia ≤ 1σ de la diferencia). Es decir: solo cambiamos de la actual si la mejora es clara.

## Paso 2 · corrección de sesgo (opcional, con condición fijada)
- Con la variante elegida, sesgo interpolado en el ángulo del objetivo:
  b(π/4) = (b(3π/16) + b(5π/16)) / 2, con σ = ½·sqrt(σ₁² + σ₂²).
- Se aplica (valor final = Ĉ_objetivo − b(π/4)) SOLO si los dos sesgos tienen el mismo signo
  Y |b(π/4)| > 2σ. Si no, no se corrige.
- Error final = σ_objetivo ⊕ σ(b(π/4)) (más la inflación por χ² de combinar.py si la hay).
- Supuesto declarado: el sesgo depende suavemente del ángulo y es común a todas las ejecuciones
  del mismo chip (también a las que no llevaron hermanos).

## Valor del objetivo
Ĉ_objetivo = combinado de TODAS las ejecuciones válidas con la variante elegida (como combinar.py).

## Si algo falla
Si no hay datos de hermanos de hardware a tiempo, o algún hermano no pasa el espejo, o el código de
hermanos no supera la prueba en simulador: se envía el combinado actual (edge_trex, regla v2, sin
corrección). Sin improvisar.

## Cambios (todos ANTES de tener datos de hermanos)
- 28/11 ~20:35: ángulos π/8 y 3π/8 → 3π/16 y 5π/16. Motivo: exactos π/8 = 0,9187 y 3π/8 = 0,3235 quedan
  lejos del régimen del objetivo; 3π/16 = 0,8378 y 5π/16 = 0,5416 están más cerca y son simétricos
  respecto a π/4, así que la interpolación del sesgo es más fiable. Calculados con Statevector; ningún
  dato de hardware ni de simulación con ruido de los hermanos existía aún.
- Cada hermano lleva la mitad de aleatorizaciones que `circuit` (solo el elemento mitigado).
- 28/11 ~23:02: los hermanos pasan a llevar las MISMAS aleatorizaciones que `circuit` (~30 % más precisos,
  ~+35 s de QPU por ejecución). Motivo: menos ejecuciones para la misma precisión. Sin datos de hermanos en
  hardware todavía (solo la simulación de A9, que no se usa para elegir nada).
- Implementación: qpu/ejecutar_qpu.py (QPU_HERMANOS=si), qpu/posprocesar.py y qpu/evaluar_hermanos.py.

## PNA con hermanos (fijado 28/11 ~23:55, ANTES de tener datos de PNA con hermanos)
Ejecución: src/pna/qpu_pna.py con PNA_VERSION=v3 (configuración de la v2 + hermanos 3π/16 y 5π/16),
reutilizando el aprendizaje y la cadena del lote SLC hermanos_1 (misma cuenta).
- Candidatas PNA, en este orden de preferencia: node_trex (la que eligió B en la v2), edge_trex,
  node_sin_trex, edge_sin_trex, sin_ps_trex, sin_ps_sin_trex.
- Paso 1 y Paso 2: idénticos a los de SLC (MAE sobre los dos hermanos; primera compatible ≤ 1σ con la
  mejor; corrección del sesgo interpolado solo si los dos sesgos tienen el mismo signo y |b| > 2σ).
- Valor PNA: media ponderada (inflada por χ²) de TODAS las ejecuciones PNA (v1, v2, v3) con la variante
  elegida y espejo corto |M − 1| ≤ 0,05; si se corrige, se resta el sesgo interpolado (supuesto: común a
  las ejecuciones del mismo chip, como en SLC) y se suma su σ en cuadratura.
- Valor final: qpu/estimacion_final.py, efectos aleatorios (DerSimonian–Laird) entre SLC (su regla de
  hermanos) y PNA (esta regla). Si los dos métodos quedan compatibles, τ = 0 y es la media ponderada.
- Si la ejecución v3 no se hace o falla: PNA con la regla de B (espejo corto más cerca de 1), como en
  estimacion_final.py a las 23:35.

## Lo que NO se hará
- Mirar el exacto del objetivo para elegir, ni el grader.
- Añadir candidatas, cambiar el orden o el umbral después de ver los hermanos.
