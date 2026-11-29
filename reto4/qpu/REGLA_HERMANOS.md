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

## Regla v3 y ejecución de CONFIRMACIÓN (fijadas 29/11 ~00:45, ANTES de cualquier dato nuevo)
Contexto, dicho tal cual: a las 00:15, conociendo ya el exacto y la nota 60,8, se corrigieron dos fallos de
la regla anterior (condición de signo en vez de significancia; sesgo estimado por separado en cada método
aunque comparten chip y modelo) y se envió 0,6953 (nota 100). Esta ejecución sirve para comprobar esa
corrección con datos que el método no ha visto.

Ejecución (cuenta3): (1) SLC + hermanos con aprendizaje NUEVO en una cadena DISTINTA (se excluyen los 15
qubits de la cadena [28..46]); (2) PNA + hermanos (v4) reutilizando ese aprendizaje y esa cadena.

Variantes FIJAS (las elegidas por los hermanos anteriores; no se vuelven a elegir): SLC edge_trex;
PNA node_sin_trex.

Regla v3 (valor final):
1. Sesgo interpolado en π/4 de cada ejecución con hermanos: b = (b(3π/16) + b(5π/16)) / 2, σ = ½·√(σ₁² + σ₂²).
2. Sesgo conjunto b̂ = media ponderada (1/σ²) de TODAS las ejecuciones con hermanos (SLC y PNA, antiguas y
   nueva), con σ inflada por √(χ²/gl) si > 1.
3. Se corrige si |b̂| > 2σ(b̂) (significancia; sin condición de signo).
4. Valor = combinado de SLC (edge_trex, |M−1| ≤ 0,05, todas las ejecuciones) y PNA (node_sin_trex, ídem),
   efectos aleatorios entre métodos (τ = 0 si son compatibles), menos b̂ si toca; σ total = σ ⊕ σ(b̂).

Criterios de CONFIRMACIÓN (sin exacto del objetivo):
- C1 · Reproducibilidad: el sesgo conjunto SOLO de la ejecución nueva es compatible (≤ 2σ) con el de las
  anteriores (−0,0104 ± 0,0025).
- C2 · Signo y tamaño: el sesgo nuevo es negativo y significativo (> 2σ) por sí solo.
Si C1 y C2 se cumplen, la corrección queda confirmada. Si C1 falla, no es reproducible: se informa y el
valor defendible es el de la regla sin corrección. Evaluación final (solo informativa, después): |valor − exacto|.
No se envía nada al grader sin decisión explícita del equipo.

## Cambio ANTES de la confirmación (29/11 ~00:50, sin datos nuevos todavía)
- La confirmación pasa a ser 2 ejecuciones SOLO de SLC (lotes confirmacion_1 y confirmacion_2), cada una con
  aprendizaje nuevo y en una cadena distinta de todas las anteriores, y 4 hermanos: rx = 3π/16, 7π/32, 9π/32
  y 5π/16 (QPU_HERMANOS=4; la mitad de aleatorizaciones cada uno). Motivo: el valor final pesa 80 % SLC y el
  sesgo corregido salía 80 % de PNA; esto mide el sesgo de SLC por sí solo, en 2 cadenas nuevas.
- Sesgo en π/4 de cada ejecución: ajuste lineal ponderado (1/σ²) del sesgo frente a θ, evaluado en π/4
  (con 2 hermanos simétricos es el punto medio, idéntico a la regla v3).
- C1, C2 y la regla v3 no cambian: «nueva» = lotes confirmacion_*.
- Descriptivo (no decide nada): con ≥ 3 hermanos se compara sesgo constante frente a proporcional al valor.

## Lo que NO se hará
- Mirar el exacto del objetivo para elegir, ni el grader.
- Añadir candidatas, cambiar el orden o el umbral después de ver los hermanos.

## Hermanos CLIFFORD y confirmación de la corrección por ejecución (fijado 29/11 ~07:50, ANTES de cualquier dato; commit 91ed68f)
Contexto, dicho tal cual: la corrección por ejecución (01:15, envío 9, 0,6936 ± 0,0036) se decidió a
posteriori, conociendo el exacto. Esta ejecución sirve para (a) confirmarla con datos nuevos y una regla
escrita antes y (b) probar si unos hermanos que se pueden calcular a cualquier tamaño (ángulos de Clifford)
miden el mismo sesgo que los hermanos cercanos. Es la pregunta de escalabilidad de
«Aplicabilidad fuera del hackathon».

Ejecución: 2 lotes SOLO de SLC (`clifford_1`, `clifford_2`), cada uno con aprendizaje nuevo y en una cadena
distinta de todas las anteriores. Variante FIJA: edge_trex. Hermanos (QPU_HERMANOS=clifford, la mitad de
aleatorizaciones cada uno, como en la confirmación):
- cercanos: rx = 3π/16 (exacto 0,837844) y 5π/16 (exacto 0,541565);
- Clifford: rx = π/2 (exacto 0) y rx = π (exacto 1). Toda la capa de acoplo (S† ⊗ S†, CZ) ya es Clifford,
  así que con estos ángulos el circuito entero lo es.
Filtro del espejo: igual que hasta ahora (alarma si |M − 1| > 0,05; esa ejecución no cuenta).

Correcciones de cada ejecución (en π/4, ángulo objetivo):
- K (cercanos): sesgo b_K = media de los sesgos de 3π/16 y 5π/16 (ajuste lineal en θ evaluado en π/4,
  que con dos puntos simétricos es el punto medio); σ = ½·√(σ₁² + σ₂²). Valor corregido V_K = C − b_K,
  σ(V_K) = √(σ_C² + σ(b_K)²). Es la misma corrección por ejecución de las 01:15.
- L (Clifford): recta valor_mitigado = a·exacto + b con los dos Clifford: b = m(π/2), a = m(π) − m(π/2).
  Valor corregido V_L = (C − b)/a, σ por propagación lineal de C, m(π/2) y m(π) (independientes).
  Si a ≤ 0,5, la recta no es fiable: V_L se marca «no válido» y C4 no se cumple en esa ejecución.

Criterios (ninguno usa el exacto de π/4):
- C3 · Confirmación de la corrección por ejecución: se juntan los V_K de las ejecuciones nuevas válidas con los
  4 de las 01:15 (hermanos_1, PNA v3, confirmacion_1, confirmacion_2; mismo cálculo que analisis/figuras.py).
  Se cumple si (i) el χ² de los 6 valores respecto a su media ponderada da p ≥ 0,05 y (ii) la media ponderada
  de las nuevas es compatible (≤ 2σ combinada) con 0,6936 ± 0,0036.
- C4 · Escalabilidad (Clifford ≈ cercanos): en cada ejecución nueva, |V_L − V_K| ≤ 2·√(σ(V_L)² + σ(V_K)²)
  (σ independientes, aproximación). Se cumple si pasa en las dos. Antes de los datos se cambia el umbral de
  1σ (dicho en el chat a las 07:46) a 2σ: con 1σ fallaría una de cada tres veces aunque las dos correcciones
  fueran iguales. Se informa también |V_L − V_K| y el cociente σ(V_L)/σ(V_K), sin que decidan nada.

Valor que se defiende (y que se propondría al equipo para el grader; no se envía sin su decisión):
- Si C3 se cumple: media ponderada de los V_K de las 6 ejecuciones, con σ inflada por √(χ²/gl) si > 1.
- Si C3 falla: se informa; el valor defendible vuelve a ser el de la regla v3, recalculado con los C de las
  ejecuciones nuevas en la combinación de SLC; en el sesgo conjunto de la regla v3 solo cuentan los hermanos
  cercanos (los Clifford no entran).
- V_L no entra en el valor en ningún caso: solo responde a C4.
Implementación: `qpu/ejecutar_qpu.py` (QPU_HERMANOS=clifford), `qpu/posprocesar.py` y `qpu/regla_clifford.py`.
Evaluación final, solo informativa y después: |valor − exacto|.

## Cambio ANTES de los datos (v2 de la regla Clifford, 29/11 ~08:10, commit c95ea88; sin ninguna ejecución clifford_* enviada)
Motivo: revisión de la potencia estadística y del coste antes de gastar QPU. Lo que cambia y por qué:
1. **Sin espejo corto** en los lotes clifford_* (QPU_HERMANOS=clifford ya no lo incluye). Nuestros datos muestran
   que no predice el circuito (r = 0,15); seguía ocupando ~33 s de QPU por ejecución (−16 %: ≥ 176 s por
   ejecución en vez de ≥ 210 s, cota inferior de la prueba en seco). La **alarma de fallos gruesos** pasa a los
   hermanos, que tienen respuesta conocida: una ejecución nueva no cuenta si algún hermano cercano tiene
   |sesgo| > 0,05 o algún Clifford se aleja más de 0,10 de su exacto. En las 4 ejecuciones con hermanos que
   ya tenemos, el mayor |sesgo| de un hermano cercano es 0,025. Para las ejecuciones antiguas no cambia nada.
2. **σ de V_L − V_K con el valor del circuito compartido.** La fórmula anterior trataba V_L y V_K como
   independientes y daba ~±0,013 por ejecución; C entra en los dos y casi se cancela (∂Δ/∂C = 1/a − 1). Ahora
   se propaga Δ = V_L − V_K con sus derivadas respecto a C, m(π/2), m(π) y b_K (independientes entre sí).
3. **C4 con tres resultados posibles** y la potencia dicha de antemano. Con Δ_r de cada ejecución nueva válida:
   - REFUTADO (los Clifford no miden el mismo sesgo que los cercanos) si |Δ̄| > 2σ(Δ̄) o si
     χ² = Σ (Δ_r/σ_r)² con n gl da p < 0,05;
   - APOYADO si no está refutado y 2σ(Δ̄) ≤ δ = 0,008. δ es la dispersión cuadrática media del sesgo por
     ejecución b_K en las 4 ejecuciones de las 01:15 (−0,0037; +0,0025; +0,0095; −0,0121), calculada ahora:
     solo con esa precisión un resultado compatible distingue «los Clifford siguen el sesgo de cada ejecución»
     de «los Clifford no ven ese sesgo»;
   - NO CONCLUYENTE en cualquier otro caso.
   Potencia esperada (σ medidas en hardware: circuito ±0,007, hermano a 4096 aleatorizaciones ±0,010):
   σ(Δ_r) ≈ 0,010, así que σ(Δ̄) ≈ 0,0074 con 2 ejecuciones y ≈ 0,006 con 3. Lo previsible es REFUTADO o
   NO CONCLUYENTE; APOYADO solo si los Clifford salen bastante más precisos que los cercanos (su γ es menor).
4. **Número de ejecuciones:** 3 si caben con margen, si no 2. Coste por ejecución = uso real de confirmacion_1
   (aprendizaje + Executor, en la web de IBM) × 0,84 (176/210, el ahorro de quitar el espejo). Se fija antes de
   enviar la primera y no se cambia al ver resultados. (Precisado a las ~08:20, sin datos: «≥ 11 min» podía no
   bastar si el uso real se parece a la fórmula de IBM, ~4,1 min por ejecución.)
5. **C3 no cambia**, pero se dice su límite: es una prueba de «no contradicción». Una media nueva sin corregir
   también podría caer dentro de ±2σ de 0,6936, así que C3 no distingue por sí sola corregir de no corregir.
6. **Evaluación con el exacto (solo informativa, fijada ahora, después de los datos, no decide nada):** en las
   ejecuciones nuevas, Σ((V_K − E)/σ_VK)² frente a Σ((C − E)/σ_C)² y la pendiente de (C − E) frente a b_K
   (la hipótesis de la corrección por ejecución predice pendiente 1; «sin sesgo por ejecución», 0). Lo mismo
   con las 7 ejecuciones juntas, marcando que las 4 antiguas ya se vieron.
7. **Potencia comprobada con datos sintéticos antes de enviar** (qpu/regla_clifford.py sobre lotes inventados, que
   se borraron después). Con 3 ejecuciones y las σ de arriba: si los Clifford ven el mismo sesgo, sale
   NO CONCLUYENTE (2σ(Δ̄) ≈ 0,012 > δ); si NO ven nada y los sesgos por ejecución son de ±0,01, también sale
   NO CONCLUYENTE (p = 0,26). C4 solo puede REFUTAR diferencias de ≳ 0,012 en media o muy dispersas, y solo
   puede APOYAR si los hermanos salen con σ ≲ 0,004 (sintético: APOYADO). Se envía sabiéndolo: una
   diferencia grande es físicamente posible (con rx = π el estado es de la base computacional y solo le afectan
   los errores X/Y), y en ese caso la prueba la detecta.

## Cambio ANTES de los datos (v3 de la regla Clifford, 29/11 ~08:24, commit d1513a5; sin ninguna ejecución clifford_* enviada)
Motivo: hay unos 20 min de QPU y una simulación de Monte Carlo de la regla v2 (20 000 repeticiones; sesgo por
ejecución b ~ N(0; 0,008), σ medidas en hardware) encontró un fallo en ella:
1. **Se elimina APOYADO.** Si los Clifford NO vieran nada y el sesgo por ejecución tuviera signo aleatorio, la
   media Δ̄ seguiría saliendo ≈ 0: con 4 ejecuciones y hermanos a 8192 aleatorizaciones, la v2 habría declarado
   APOYADO el 63 % de las veces en ese caso. Una media no distingue «los Clifford siguen el sesgo» de «no lo ven».
   C4 queda con dos resultados: **REFUTADO** (|Δ̄| > 2σ o χ² de los Δ_r con p < 0,05) o **NO REFUTADO**, que no
   significa apoyado. Potencia simulada con 4 ejecuciones: refuta el 24 % de las veces si los Clifford no ven
   nada; falsa alarma 8 %.
2. **Número de ejecuciones: 4**, que maximiza las ejecuciones independientes (el efecto que medimos está ENTRE
   ejecuciones). Reparto como en la v2 (circuito 8192; los 4 hermanos a 4096; sin espejo): ≥ 176 s por
   ejecución, ~4,1 min con la fórmula de IBM, ~16,4 min en total. Si el coste real por ejecución
   (uso real de confirmacion_1 × 0,84) pasa de 4,5 min, se hacen 3. Se fija antes de enviar la primera.
3. **Potencia de la pregunta 1** (simulada, solo con las ejecuciones nuevas): la pendiente de (C − E) frente a b_K
   sale > 0 a 2σ el 32 % de las veces si el sesgo por ejecución existe y lo siguen los hermanos (2 % si no
   existe); la corrección mejora el χ² frente al exacto el 81 % de las veces (50 % si no hay nada que corregir).
   Con estos minutos ninguna de las dos preguntas puede quedar demostrada; la tanda aporta una replicación fuera
   de muestra y el análisis conjunto de 8 ejecuciones (4 ya vistas, se dirá así).
Alternativas descartadas, con la misma simulación: 3 ejecuciones con hermanos a 8192 (mejor para C4 en media,
peor para la pregunta 1); 5 ejecuciones sin Clifford (pregunta 1 algo mejor, 38 %, pero pierde la pregunta 2).

## PRUEBA DE INYECCIÓN DE SESGO (fijada 29/11 ~08:34, commit 672f900, ANTES de cualquier dato; sustituye a los lotes clifford_*)
Motivo: con el sesgo natural por ejecución (~±0,008, del orden del ruido de cada ejecución) ninguna tanda que
quepa en ~20 min de QPU distingue nada (Monte Carlo de la v3). En vez de esperar a un sesgo natural pequeño,
se FABRICA uno grande y conocido en la misma ejecución, «manipulando el ruido» como propone Barron et al.
(arXiv:2607.25998): además de mitigar con el modelo aprendido (s = 1), se mitiga con ese modelo escalado por
s = 0,7 (noise_scales = −0,7 en vez de −1; γ(s) = γ(1)^s, comprobado). Eso deja un sesgo de ~−0,045 en el
objetivo (estimación; unas 5σ por ejecución).

Ejecución: lotes `inyeccion_1`, `inyeccion_2` (QPU_HERMANOS=inyeccion), SLC edge_trex, ibm_kingston, aprendizaje
nuevo y cadena nueva en cada uno (QPU_EXCLUIR_QUBITS = qpu/qubits_usados.py). Elementos por ejecución, todos
del mismo aprendizaje: con s = 1, objetivo (8192 aleatorizaciones) y hermanos 3π/16, 5π/16, π/2, π (4096 cada
uno); con s = 0,7, los mismos cinco circuitos (4096 cada uno). Sin espejo; alarma con los hermanos de s = 1
(como en la v2). Coste: ≥ 260 s por ejecución (cota inferior de la prueba en seco), ~6 min con la fórmula de
IBM; = uso real de confirmacion_1 × 1,24. **Número: 3 si 3 × ese coste ≤ 17 min; si no, 2.** Se fija antes de
enviar la primera.

Cantidades (qpu/regla_inyeccion.py; σ por Monte Carlo de todos los valores medidos, independientes):
- δC = C(s) − C(1): sesgo inducido en el objetivo (sin exacto: diferencia de dos medidas).
- δb_K = b_K(s) − b_K(1): el que miden los cercanos (b_K = media de los sesgos de 3π/16 y 5π/16).
- δb_L = b_L(s) − b_L(1): el que miden los Clifford (b_L = C − V_L, V_L = (C − m(π/2)) / (m(π) − m(π/2))).
- f = δb / δC con las medias ponderadas de las ejecuciones válidas: fracción del sesgo inducido que miden.

Veredictos (para cercanos = pregunta 1 y Clifford = pregunta 2, por separado):
- SIN SEÑAL si |δC| ≤ 3σ: la prueba no informa.
- NO SIGUEN el sesgo si |f − 1| > 2σ(f).
- SIGUEN el sesgo si |f − 1| ≤ 2σ(f) y f > 3σ(f).
- NO CONCLUYENTE en otro caso.
Potencia (datos sintéticos con las σ medidas en hardware, 2 ejecuciones): σ(f) ≈ 0,2–0,25. Si los Clifford solo
vieran el 40 % del daño, sale NO SIGUEN (f ≈ 0,4 ± 0,2); si lo ven entero, SIGUEN (f ≈ 1,0 ± 0,2).
Alcance, dicho de antemano: escalar todo el modelo por igual es un error de modelo CONTROLADO y uniforme. Si los
Clifford no lo siguen ni así, la refutación es sólida; si lo siguen, es apoyo para este tipo de error, no para
cualquier error de término a término.

Además, la parte con s = 1 de estos lotes es exactamente la de la regla Clifford v3: C3, C4 y el valor que se
defiende se calculan con `qpu/regla_clifford.py inyeccion_`. Los elementos con s = 0,7 NO entran nunca en el valor.
Si el Executor fallara por la escala (noise_scales = −0,7 no se ha probado en hardware), el aprendizaje queda
guardado y se relanza el Executor con QPU_HERMANOS=clifford reutilizándolo.

## Plan final de la prueba de inyección (fijado 29/11 ~09:15, ANTES de enviar nada)
Coste real medido en la web de IBM (confirmacion_1 y _2, idénticos): aprendizaje 1,44 RU (cota inferior ×1,13),
Executor 2,81 RU (×1,26). Cada ejecución tiene que caber en UNA cuenta (el Executor reutiliza el aprendizaje).
Cuenta disponible: `cuenta4`, nueva, 10 RU. Decisión, antes de datos:
- **2 ejecuciones de inyección en cuenta4** (`inyeccion_1`, `inyeccion_2`), en vez de 1 de inyección + 1 solo con
  s = 1: la pregunta de la inyección es la que puede dar un resultado claro, y con una sola ejecución σ(f) ≈ 0,3.
- Para que quepan: **los 10 elementos con 3584 aleatorizaciones** (objetivo y hermanos, con s = 1 y con s = 0,7).
  Prueba en seco: ≥ 222 s por ejecución; real estimado 1,44 + 146 s × 1,26 = **4,5 min por ejecución, 9,0 min las
  dos** (margen ~1 min). σ de cada elemento ×1,07 respecto a 4096: σ(f) ≈ 0,24 con las dos.
- El número queda en 2. No se añaden ejecuciones de inyección después de ver resultados, aunque aparezcan más
  minutos en otra cuenta.
- Todo lo demás, como en la sección anterior (veredictos, alarma con hermanos, C3/C4 con
  `qpu/regla_clifford.py inyeccion_`).
- (29/11 ~09:20, antes de enviar nada) Solo cambia la cuenta: `inyeccion_1` en cuenta4 e `inyeccion_2` en cuenta5
  (nueva, 10 RU), lanzadas en paralelo por el plazo de entrega (11:00). Diseño, número y veredictos, sin cambios.
- (29/11 ~09:25, aprendizajes enviados, ningún dato del Executor) La calibración de las 09:09 tenía 22 qubits con
  T1/T2 < 30 µs o lectura > 0,05 (8, 10, 12, 25, 43, 48, 60, 86, 88, 99, 112, 113, 115, 116, 121, 123, 125, 127,
  131, 137, 139, 146): con ellos y los 64 ya usados excluidos no queda ninguna cadena de 15 qubits. Se excluyen
  solo esos 22 (y la cadena de inyeccion_1 en inyeccion_2): inyeccion_1 = [57…128] (la misma cadena que
  confirmacion_1, con aprendizaje nuevo), inyeccion_2 = [15…93]. La prueba de inyección compara s = 0,7 con
  s = 1 DENTRO de cada ejecución, así que no necesita cadenas nuevas; para C3, que una cadena se repita se dirá.

## PRUEBA DE DERIVA: ¿de dónde viene el error del modelo? (fijada 29/11 ~09:50, ANTES de enviar nada)
Contexto, dicho tal cual: diseñada DESPUÉS de ver la prueba de inyección. El hermano π (Clifford, exacto 1) midió el
error del modelo con ±0,0025: sesgo +0,023 en inyeccion_1 (cuenta4, cadena [57…128]) y −0,031 en inyeccion_2
(cuenta5, cadena [15…93]). No se sabe si ese error es (i) del aprendizaje (estadística del modelo), (ii) de la deriva
del chip entre el aprendizaje y el Executor, o (iii) propio de la cadena (reproducible). Esta prueba lo separa.

En cada cuenta r (1 = cuenta4, 2 = cuenta5), sobre la MISMA cadena que inyeccion_r, mismos 10 elementos
(QPU_HERMANOS=inyeccion):
- A (`deriva_a{r}`): reutiliza el aprendizaje de inyeccion_r (09:25) y ejecuta ahora; 2048 aleatorizaciones.
- B (`deriva_b{r}`): aprendizaje NUEVO en la misma cadena (QPU_CADENA) y Executor; 1536 aleatorizaciones.
Coste estimado ~4,5 min por cuenta (A ≈ 1,8; B ≈ 1,4 + 1,3).

Cantidad principal: b = sesgo del hermano π con s = 1 (variante edge_trex), en «entonces» (inyeccion_r), A y B.
Dos medidas son DISTINTAS si |Δb| > 3σ(Δb) (σ independientes en cuadratura). Veredicto por cuenta:
- A ≈ entonces y B ≈ entonces → PROPIO DE LA CADENA (reproducible con aprendizaje nuevo y una hora después).
- A ≈ entonces y B ≠ A        → DEL APRENDIZAJE (cada aprendizaje trae su error).
- A ≠ entonces y B ≈ A        → DERIVA DEL CHIP (el modelo caduca; el aprendizaje nuevo coincide con el viejo usado ahora).
- A ≠ entonces y B ≠ A        → MEZCLA (se cuantifican las dos partes).
Conclusión global: la de las dos cuentas si coinciden; si no, se dicen las dos. Descriptivo (no decide nada): lo mismo
con el hermano π/2, los cercanos y el objetivo, y el s* en que el hermano π sale sin sesgo (con s = 1 y s = 0,7).
Estas ejecuciones NO entran en el valor que se defiende (0,6934 ± 0,0033 queda como está).
Implementación: QPU_CADENA y QPU_ALEAT en qpu/ejecutar_qpu.py; análisis en qpu/regla_deriva.py.
