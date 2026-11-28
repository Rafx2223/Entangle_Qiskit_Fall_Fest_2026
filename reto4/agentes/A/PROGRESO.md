# PROGRESO · agente A

Una entrada por vuelta del bucle, la más reciente abajo: hora, tarea, qué se hizo, cifras,
archivos y siguiente paso. Cuando un commit deba llegar a los demás agentes, la entrada empieza por
`LISTO PARA SINCRONIZAR` e incluye el hash del commit.

## 28/11/2026 ~12:20 · A1 · hecha

- Rama `agente-a-slc` creada desde `main` (permiso del vigilante, ver `REVISAR.md`).
- `.venv` con CPython 3.12.16 (gestionado por uv; el vigilante lo descargó/creó). Versiones
  comprobadas con `uv pip list`: coinciden con `requirements.txt` (qiskit 2.6.2, runtime 0.52.1,
  aer 0.18.4, samplomatic 0.21.0, slc 0.2.0, pna 0.2.0, utils 0.4.0, numpy 2.2.6, qc-grader 2026.11.3).
- `src/comprobar_entorno.py`: `ENTORNO OK`. Espejo ideal 1,000000; espejo ruidoso sin mitigar
  (FakeTorino) 0,6305 en 9,3 s.
- Ojo: el `.venv` **no tiene pip** (creado por uv sin `--seed`), así que
  `.venv\Scripts\python.exe -m pip install ...` no funciona. Si hace falta instalar algo, preguntaré.
- Regla de commits (vigilante): `git add` solo de `src/comun`, `src/slc`, `resultados/comun`,
  `resultados/slc`, `agentes/A`.
- Siguiente: A2 (código común).

## LISTO PARA SINCRONIZAR · 28/11/2026 ~12:20 · A2 · hecha · commit `fb22d4c`

Código común en `src/comun/` (firmas de `INTERFAZ.md`, sección 2). Importar desde un script de
`src/` con `from comun.preparacion import ...` (cada módulo añade `src/` a `sys.path` e importa
`guardia_qpu`, así que también se pueden ejecutar directamente).

- `referencia.py` → `resultados/comun/referencia_local.json` (solo calibrar). Espejo exacto
  **1,000000**. `cargar_referencia()` devuelve `{"circuit", "circuit_mirror"}`.
- `preparacion.py`: `elegir_layout`, `transpilar`, `encajonar`, `observable_isa` (como en
  INTERFAZ) y un extra `qubits_por_ref(boxed, unique_2q)`.
  Prueba con FakeTorino: layout `[60, 61, 62, 63, 73, 82, 81, 80, 92, 99, 100, 101, 102, 103, 93]`
  (igual en 3 ejecuciones seguidas). `circuit`: 17 cajas; espejo: 33 cajas. `unique_2q` tiene
  **3** elementos en los dos: **2 capas únicas de CZ** (7 CZ cada una, pares par/impar, 14 qubits,
  refs `rcbaA` y `r1eaA`) **+ la caja de medidas** (15 qubits, sin InjectNoise; es la que el
  laboratorio usa para TREX con `noise_learner_result[-1]`). **El espejo tiene las mismas 2 capas
  con las mismas refs**, así que un único modelo vale para los dos circuitos.
- `modelo_ruido_io.py`: `guardar_modelo(ruta, modelo, metadatos)` / `cargar_modelo(ruta)`.
  `modelo` = `dict[ref -> PauliLindbladMap]` **local a la caja** (`num_qubits` = 14). Comprobado:
  el índice local k de SLC es el k-ésimo qubit físico de la caja **en orden creciente**
  (117/117 términos de peso 2 de `generate_noise_model_paulis` en aristas reales; con el orden
  interno de la caja solo 18/117). En el JSON, `qubits` = físicos ordenados y los índices de
  `generadores` son físicos (formato de INTERFAZ §3). `metadatos` al guardar necesita
  `backend`, `receta`, `layout` y `qubits_por_ref` (de `preparacion.qubits_por_ref`); `fecha`
  opcional. Ida y vuelta probada con un modelo de juguete.
- No comprobado: que `NoiseLearnerV3Result.to_pauli_lindblad_map()` del hardware use también 14
  qubits locales (no se puede sin QPU). Su docstring dice «indexed in physical qubit order», que
  encaja con la convención ordenada.
- Siguiente: A3 (modelo de ruido, vía c).

## 28/11/2026 ~12:35 · A3 · en curso

- Respuesta del vigilante a la receta (opción 1) apuntada en `REVISAR.md`. Parte opcional de
  `NoiseLearnerV3` en local: **no realizada por decisión del equipo**.
- `x_pulse_type` de `AddPostSelectionMeasures` (inspeccionado): solo `"xslow"` (por defecto,
  `XSlowGate`) y `"rx"` (20 × `RX(π/20)`). Comunicado al vigilante; se usa en A4.
- **Corriendo en segundo plano:** `src/comun/modelo_ruido.py` (construye, guarda e inyecta el modelo).

## LISTO PARA SINCRONIZAR · 28/11/2026 12:32 · A3 · hecha · commit `271f71a`

- `src/comun/modelo_ruido.py` → `resultados/comun/modelo_ruido_FakeTorino.json` (receta y derivación
  en el campo `receta`) y `resultados/comun/inyeccion_FakeTorino.json` (comprobaciones). 532 s.
- Modelo: refs `rcbaA` y `r1eaA`, 159 generadores cada una, **105 no nulos** (7 CZ × 15 Paulis),
  γ por capa (PEC completo) 1,0639 y 1,0690. Mismo modelo construido desde `circuit` y desde el
  espejo. Se carga con `cargar_modelo` y coincide término a término.
- Comprobaciones con el modelo **cargado del JSON**:
  - todo término con λ > 0 está dentro de un CZ de su capa (assert);
  - aplanado sin ruido = referencia exacta para los dos circuitos (diferencia < 1e-9);
  - espejo con `PauliLindbladError` en Aer (10 000 disparos, semilla 1234): **0,7190 ± 0,0039**;
    con muestreo independiente (`PauliLindbladMap.sample` + `Statevector`, 1550 muestras):
    0,7190 ± 0,0098; diferencia 0,003 σ;
  - `circuit` con ruido inyectado: 0,6162 ± 0,0021 (16 cajas con ruido; el espejo tiene 32).
- Para B y C: `from comun.modelo_ruido import construir_modelo, circuito_compacto` (el circuito
  compacto de 15 qubits con el ruido inyectado sirve como «QPU simulada» con modelo conocido).
- Siguiente: A4 (SLC), versión pequeña (6 qubits, 2 pasos) primero.

## 28/11/2026 ~12:50 · git · instrucciones del vigilante

- 12:45: a petición del vigilante, `git pull --no-rebase --no-edit origin main` (merge limpio; trae
  `e006fc7`: regla de `git add` solo de las rutas propias en `CLAUDE.md`).
- **INSTRUCCIÓN DEL EQUIPO (sustituye a la regla 7 sobre push):** push SOLO con la orden exacta
  `git push origin agente-a-slc`; nunca a main ni a upstream, nunca `--force`, nunca pull requests.
  Push cada vez que escriba `LISTO PARA SINCRONIZAR` y al final de la sesión. Antes de cada push,
  `git status`: nada fuera de mis carpetas y nada que parezca una credencial (repo público). No hace
  falta `git status` limpio; `.claude/` sin seguir no se añade nunca. No editar las instrucciones de
  `AGENTE.md`, solo marcar casillas. `git pull`: solo cuando lo pida el vigilante (regla 7).
- Nota: en A3 añadí a `AGENTE.md` la frase «(Parte opcional no realizada por decisión del equipo.)»,
  como pidió el vigilante. A partir de ahora solo marco casillas.
- Sin terminar ni commitear: `src/slc/nucleo.py` (A4, sin probar).
- 12:52 · Primer push hecho: `git push origin agente-a-slc` (`aaa7ca9..046ea8a`). Funciona.

## 28/11/2026 13:05 · A4 · versión pequeña hecha, A4 parada por una pregunta

- `src/slc/nucleo.py` (SLC portado del laboratorio) y `src/slc/prueba_pequena.py` (6 qubits, 2 pasos,
  observable Z2Z3, FakeTorino, layout `[36, 29, 28, 27, 17, 8]`, opciones del laboratorio:
  128 aleatorizaciones × 64 disparos, `bias_tolerance=1e-6`, `x_pulse_type="rx"`).
- **El `Executor` local acepta programas con samplex** (`Executor(mode=AerSimulator)` →
  `run_quantum_program` de `fake_provider`). 4 elementos ≈ 35–40 s. `x_pulse_type="rx"` funciona en
  simulación **sin copiar el target**: el `AerSimulator` genérico acepta `rx` (no se tocó FakeTorino).
- Ruido del simulador = solo el modelo de A3, como `PauliLindbladError` tras cada CZ (el modelo se
  factoriza exactamente por pares). Bug encontrado y corregido: el `NoiseModel` salía vacío (Paulis
  `II` por un `zip` al revés); ahora hay un assert que lo detecta.
- Semilla: el modo local ignora la del `AerSimulator`; se fija con
  `Executor(..., options={"simulator": {"seed_simulator": s}})`. Comprobado que es reproducible.
- SLC usa multiprocessing: en Windows, todo script que lo llame necesita `if __name__ == "__main__":`.
- Resultados (3 semillas, `resultados/slc/prueba_pequena.json`):
  - espejo: sin mitigar 0,9136; SLC **0,9934** (semillas 0,934 / 1,024 / 1,022; desv. 0,052).
  - `circuit`: sin mitigar 0,7190 (|error| 0,031); SLC 0,7563 (|error| 0,006). γ = 1,077 (circuit),
    1,224 (espejo); sesgo acotado 0. Post-selección node/edge = sin post-selección (no hay ruido de
    lectura ni fugas en el simulador, es lo esperado).
- **Problema:** la barra de error de `executor_expectation_values` trata los 8192 disparos como
  independientes, pero el signo de PEC va por aleatorización. Error real (desv. de los 128 valores por
  aleatorización / √128) en `circuit`: 0,010–0,014 frente a 0,0084; en el espejo la dispersión entre
  semillas es 0,05 frente a 0,0074. Pregunta en `REVISAR.md`.
- Curiosidad no explicada: las semillas 1235 y 1236 dan exactamente el mismo valor mitigado de
  `circuit` (0,758652) con datos distintos (3 y 9 aleatorizaciones con signo −). Probablemente
  coincidencia de la suma entera; no comprobado.

## 28/11/2026 13:30 · A4 · barra de error y semillas resueltas; A4 parada por pregunta (15 qubits)

- Respuesta del vigilante (opción 1 para la barra de error, investigar las semillas) en `REVISAR.md`.
- **Semillas 1235/1236:** los datos en bruto del elemento `circuit` son **distintos** (`meas` difiere
  en el 52 % de los bits, `measurement_flips` en el 54 %, `pauli_signs` en el 2 %; 113 de 128 valores
  por aleatorización distintos). La semilla llega a todo. La media coincide porque el estimador es
  γ·S/8192 con S = suma entera de paridades con signo, y S = 5772 en las dos (1235: 9 aleatorizaciones
  con signo −, S sin signo 5276; 1236: 3 con signo −, S sin signo 5656). Probabilidad ~0,3 %.
- **Barra de error** implementada en `nucleo.valor_item`: `error` = desv. (ddof=1) de los estimadores
  por aleatorización / √n; también `error_executor`, nº de aleatorizaciones usadas/excluidas,
  disparos aceptados mín./máx. y `aviso_ponderar`.
- Versión pequeña repetida (3 semillas, valores idénticos a los anteriores): espejo SLC
  **0,9934 ± 0,0200** (por ejecución ± 0,029–0,043; antes la librería daba ± 0,007–0,009);
  `circuit` SLC 0,7563 ± 0,0073 (|error| 0,006 = 0,9 σ). Sin aviso de ponderar (64/64 aceptados).
- **15 qubits, solo parte clásica** (modelo de A3, layout comprobado igual al del JSON):
  `circuit` γ = 1,789 (γ² 3,20; PEC completo γ² 7,83), 25 s; espejo γ = 4,116 (γ² 16,9; PEC completo
  γ² 61,3), 85 s; sesgo acotado ≈ 0. Plantilla con 24 qubits activos (15 + espectadores).
- **Tiempo de simulación (24 qubits):** `automatic` (statevector) 5,6 s/disparo; `matrix_product_state`
  80 ms/disparo (mismo valor con la misma semilla). Con 128 × 64, un elemento ≈ 11 min con MPS.
- `boxed_circuit` no conserva `.layout` (comprobado): `preparar_items` no puede deducir el layout.
- Pregunta en `REVISAR.md`.
- ~13:35 · Instrucción del vigilante: «cuando termines de hacer esto, haz un bucle de revisión para
  comprobar que todo es correcto y apuntas las preguntas que te plantees al final del bucle de
  revisión». Pendiente de hacer al terminar A4 (o antes, si el vigilante lo pide).

## 28/11/2026 ~14:05 · A4 · 15 qubits en curso

- Respuestas del vigilante (MPS, 8192 × 1, criterio a 2σ, espejo corto, contrato) en `REVISAR.md`.
  Siguiente después de A4: el bucle de revisión.
- **MPS sin truncamiento frente a statevector** (`src/slc/comprobar_mps.py`, espejo 6 qubits, 128 × 64,
  semilla 1234): **bits medidos idénticos**; espejo SLC 1,0212 ± 0,0325 y sin mitigar 0,9197 ± 0,0047
  con los dos métodos (diferencia 0 σ). → `resultados/slc/comprobar_mps.json`.
- `src/slc/pipeline.py`: `preparar_items` / `posprocesar` con el contrato aprobado (`boxed_espejo`,
  `boxed_espejo_corto`, `layout`, `observable` en `**opciones`, documentado en la docstring) y
  `espejo_corto()` (4 + 4 pasos). Metadatos JSON-serializables (reversers y resumen de post-selección
  incluidos); comprobado pasándolos por `json.dumps/loads`. Valor principal: post-selección
  "node" + TREX (si hay mapa de medida) + γ, como la celda 46 del laboratorio.
- **Espejo corto:** mismas 2 capas únicas de CZ (refs del modelo), **γ = 1,553 (γ² 2,41)**.
- **Corriendo en segundo plano (5 procesos en paralelo, `src/slc/prueba_15q.py`, 8192 × 1, MPS):**
  `circuit` s1234, espejo s1234, espejo corto s1234 (mitigado + sin mitigar); espejo s1235 y s1236
  (solo mitigado).
- ~14:00 · **Info del integrador (contrato, igual para SLC y PNA):** (1) espejo corto mitigado y sin
  mitigar, y `posprocesar` devuelve `"espejo_corto": {"valor", "error"}`; (2) los tres circuitos usan el
  mismo `observable_isa` y el mismo `layout`, y si la disposición final de alguno no coincide, error
  claro y preguntar; (3) `layout=` y `observable=` obligatorios; `boxed_espejo=` y
  `boxed_espejo_corto=` opcionales (None → no se añade y la clave vale None en `posprocesar`).
  **Aplicado en `pipeline.py`** y probado: layout OK en los tres circuitos; un espejo corto
  transpilado con el layout invertido da ValueError claro; sin `layout` da ValueError; con los
  opcionales None el programa tiene 2 elementos y `posprocesar` da `espejo: None`,
  `espejo_corto: None`. (Las 5 simulaciones en curso usan la versión anterior, que añade los mismos
  elementos: no cambia nada para ellas.)

## 28/11/2026 14:45 · A4 en curso + bucle de revisión (parte 1)

- 14:28 · Terminó el **espejo corto** (s1234, 8192 × 1, 2023 s): SLC **1,0145 ± 0,0130** (1,12σ de 1,
  compatible); sin mitigar 0,8667 ± 0,0055. Lo commiteó la copia (fork) de esta conversación
  (`5b4fe40`); aclarado con el vigilante, sigo yo.
- Siguen corriendo: `circuit` s1234, espejo s1234 (2 elementos) y espejo s1235 y s1236 (solo
  mitigado). ~123 ms por disparo con los 5 procesos a la vez: el espejo completo (32 capas) tardará más.
- **Revisión, comprobado:**
  - `elegir_layout` es determinista en FakeTorino: con `seed_transpiler` 1–5 sale siempre el mismo
    layout (`VF2Layout`: `SOLUTION_FOUND`, elige por errores del backend). En la QPU depende de la
    calibración: C debe llamar a `elegir_layout` **una sola vez** y reutilizar ese layout.
  - `nucleo.agregar_item` usaba solo `bases[0]` sin comprobarlo: añadido un ValueError si el
    observable necesita más de una base (Z6Z7 necesita 1; Z6Z7 + X6X7 necesitaría 2).
- 14:42 · Vigilante: «vale, espera hasta las 15:30». Si a las 15:30 no han terminado, preguntar qué
  hacer (opciones: pararlas y relanzar el espejo con menos aleatorizaciones, o quedarse con el espejo
  corto) antes de tocar nada.
- **Revisión, pendiente de las simulaciones:** comparar los valores sin mitigar del `Executor`
  con los de A3 (ver abajo).

## LISTO PARA SINCRONIZAR · 28/11/2026 14:50 · pipeline SLC utilizable (A4 AÚN NO CERRADA)

Commit: el de esta entrada (ver `git log`; código en `8735801` y anteriores). **A4 no está marcada:**
falta validar el espejo completo con 15 qubits (simulaciones en curso hasta las 15:30).

- **Para C:** `src/slc/pipeline.py` → `preparar_items(program, boxed_circuit, observable_isa, modelo,
  backend, layout=..., observable=..., boxed_espejo=..., boxed_espejo_corto=..., num_randomizations=...)`
  y `posprocesar(resultado, metadatos, resultado_aprendizaje)`. Contrato del integrador aplicado
  (espejos opcionales → None; layout comprobado en los tres circuitos). `espejo_corto()` crea el
  espejo 4 + 4. `QuantumProgram(shots=..., noise_maps=modelo)` lo crea C. Metadatos JSON-serializables.
  Uso de ejemplo: `src/slc/prueba_15q.py`.
- **Para B y C:** `slc.nucleo.simulador_con_modelo(modelo, qubits_por_ref, method="matrix_product_state")`
  (Aer cuyo único ruido es el modelo de A3); `slc.nucleo.valor_item` (barra de error por
  aleatorización). Semilla del `Executor` local: `options={"simulator": {"seed_simulator": s}}`.
  MPS sin truncamiento = statevector bit a bit y 70 veces más rápido con 24 qubits. Todo script que use
  SLC necesita `if __name__ == "__main__":`. Llamar a `elegir_layout` una sola vez.
- **Cifras (FakeTorino, modelo de A3):** γ de SLC: `circuit` 1,789 (γ² 3,2), espejo 4,116 (γ² 16,9),
  espejo corto 1,553 (γ² 2,41). Espejo corto, 8192 × 1: SLC 1,0145 ± 0,0130 (1,1σ de 1); sin mitigar
  0,8667 ± 0,0055. Con γ² ≈ 17, el espejo completo con 128 aleatorizaciones tendría una barra de ±0,35:
  conviene muchas aleatorizaciones con pocos disparos cada una.
- Tiempo de simulación con 8192 × 1 y 15 qubits: el espejo corto tarda ~17 min por elemento; `circuit`
  y el espejo completo, más de 4 veces eso (MPS crece con el entrelazamiento).
- ~14:50 · Terminó **espejo s1236 (solo mitigado)**: SLC **1,0430 ± 0,0440** (0,98σ de 1, compatible).
  Executor 4337 s (72 min) para 1 elemento. Aviso en la salida: «Reached user-specified time out of
  60 seconds!»: alguna cota de SLC del espejo agotó `timeout=60` (laboratorio). Las cotas no
  terminadas valen 2 (conservadoras), así que γ puede estar sobreestimado, sin sesgo. Para A5.
- ~14:52 · Terminó **espejo s1235 (solo mitigado)**: SLC **1,0229 ± 0,0440** (0,52σ de 1). 4353 s.
  Dos avisos de timeout de 60 s, pero el mismo γ = 4,1157. Media de 1235 y 1236: 1,0330 ± 0,0311
  (1,06σ). Falta la semilla 1234 (va con el sin mitigar, 2 elementos).

## LISTO PARA SINCRONIZAR · 28/11/2026 ~14:55 · resultados del espejo completo (semillas 1235 y 1236)

- Instrucción del vigilante: «súbelos y luego subes el resto» → push ahora y otro push con cada
  resultado que falte (`circuit` s1234 y espejo s1234).
- `resultados/slc/15q_espejo_s1235_8192x1.json` y `15q_espejo_s1236_8192x1.json`: espejo completo,
  15 qubits, SLC, 8192 × 1, solo mitigado: 1,0229 ± 0,0440 y 1,0430 ± 0,0440; media 1,0330 ± 0,0311.
  A4 sigue sin cerrar.

## 28/11/2026 ~15:50 · simulaciones perdidas, `circuit` relanzado en bloques y A5 reducido hecho

- Instrucción del vigilante: subir los resultados **sin** entradas `LISTO PARA SINCRONIZAR`.
- ~15:27 · La sesión anterior de Claude Code se cerró y **murieron sus tareas en segundo plano**:
  `circuit` s1234 y espejo s1234 (≈ 2 h de cálculo perdidas; Aer no guarda resultados parciales) y el
  primer barrido de A5. No las paré yo.
- Decisión del vigilante: relanzar solo `circuit`, repartido en bloques que se guardan por separado.
  `prueba_15q.py` admite ahora modo 2 (solo sin mitigar; archivo `_sin.json`). Prueba de tiempo
  (`circuit`, 64 × 1, 1 proceso): **0,23 s/disparo** (`resultados/slc/15q_circuit_s1_64x1.json`).
- **Corriendo en segundo plano:** `circuit` mitigado 4 × 2048 × 1 (semillas 2001–2004) y sin mitigar
  2048 × 1 (semilla 2005), 5 procesos.
- **A5 reducido** (decisión del vigilante; ver `REVISAR.md` ~15:05), `src/slc/barrido_bias.py`:
  - `circuit`: γ² 3,202 / 3,135 / 2,812 / 2,447 / 1,806 para tolerancia 0 / 0,001 / 0,01 / 0,03 /
    0,1 (sesgo acotado 0 / 9,8e-4 / 9,99e-3 / 0,0299 / 0,100). Cotas en 26 + 19 s.
  - espejo corto: γ² 2,416 / 2,398 / 2,229 / 1,977 / 1,524 (sesgo 0 / 8,1e-4 / 9,9e-3 / 0,030 /
    0,0997). Cotas en 13 + 12 s.
  - **Con `timeout=300`, resultados idénticos** (las cotas terminan en < 30 s: el timeout no se
    agota en estos dos circuitos). Cotas que quedan en 2: 174 (`circuit`) y 82 (espejo corto) de 2544.
  - `src/slc/figuras_a5.py` → `resultados/slc/figuras/a5_gamma2_frente_sesgo.png` y
    `resultados/slc/a5_resumen.json` (tabla CALCULADA de aleatorizaciones: espejo corto k(0,02) ≈ 3 500,
    k(0,01) ≈ 14 000; espejo completo ≈ 40 000 y ≈ 159 000).
  - Recomendación en `INFORME.md`: `bias_tolerance = 0,001`, `timeout = 60`.
- `INFORME.md`: tabla con sin mitigar (A3), SLC espejo corto, SLC espejo completo (2 semillas);
  fila de `circuit` pendiente de los bloques.

## 28/11/2026 15:50 · A4 y A5 (reducido) hechas

- ~15:45 · Terminaron los 5 bloques de `circuit` (706 s de Executor cada uno; ~0,34 s/disparo con 5
  procesos a la vez). `src/slc/juntar_circuit.py` → `resultados/slc/15q_circuit_combinado.json`:
  - **SLC `circuit`: 0,6933 ± 0,0182** (8192 aleatorizaciones; bloques 0,7321 / 0,6430 / 0,6832 /
    0,7147, desv. 0,039); |error| de calibración **0,0020 (0,11σ)**.
  - Sin mitigar: 0,6318 ± 0,0171 (|error| 0,064).
  - **Revisión:** sin mitigar con el Executor (ruido tras cada CZ) frente a A3 (circuito compacto,
    ruido tras cada capa, 0,6162 ± 0,0021): **0,91σ**. Las dos inyecciones son equivalentes.
- **A4 hecha** con el criterio del vigilante: espejo mitigado compatible con 1 a 2σ (completo
  1,0330 ± 0,0311, 1,06σ, 2 semillas; corto 1,0145 ± 0,0130, 1,1σ) y fila de SLC para `circuit`.
  Sin entrada `LISTO PARA SINCRONIZAR` por instrucción del vigilante (solo subir resultados).
- **A5 hecha en versión reducida** (decidida por el vigilante): configuración recomendada en
  `INFORME.md` (`bias_tolerance = 0,001`, `timeout = 60`), justificada con γ²; tabla calculada de
  aleatorizaciones, ahora con `circuit`: σ = 1,65, k(0,02) ≈ 6 800, k(0,01) ≈ 27 200.
- Siguiente: terminar el bucle de revisión y apuntar sus preguntas; A6 desde las 16:30.

## 28/11/2026 ~15:55 · bucle de revisión terminado

Comprobado (ejecutándolo):
1. `elegir_layout` determinista en FakeTorino (5 semillas, `VF2Layout` `SOLUTION_FOUND`). En la QPU:
   llamarlo una sola vez.
2. MPS sin truncamiento = statevector bit a bit (`resultados/slc/comprobar_mps.json`).
3. Ruido del Executor (por CZ) = ruido de A3 (por capa): `circuit` sin mitigar 0,6318 ± 0,0171 frente a
   0,6162 ± 0,0021 (0,91σ).
4. `agregar_item`: ahora da error si el observable necesita más de una base.
5. Contrato del integrador (`layout`/`observable` obligatorios, espejos opcionales → None, layout
   comprobado en los tres circuitos).
6. **TREX en `posprocesar`** (mapa de medida sintético, `circuit` 16 × 1): con tasas nulas el valor
   coincide exactamente con el sin TREX (0,894651); con tasa X 0,01 por qubit sale 0,931163 =
   0,894651 × e^(4·0,01), el factor teórico de Z6Z7.
7. Barra de error por aleatorización coherente con la dispersión entre semillas y entre bloques.
No comprobado (sin QPU): que `NoiseLearnerV3Results` del hardware dé mapas con la convención local
ordenada y que `resultado[-1]` sea la caja de medidas.
Preguntas de la revisión en `REVISAR.md`.

## LISTO PARA SINCRONIZAR · 28/11/2026 ~16:00 · commit `37ee94a` (A4 y A5 completas + revisión)

- Respuestas del vigilante a la revisión (RESPONDIDA en `REVISAR.md`), aplicadas:
  1. Tiempo de QPU: «no estimado; lo calcula C con el backend real» en `INFORME.md`.
  2. `referencia_local.json` se queda; `INFORME.md` explica que el exacto solo calibra el simulador y
     que el valor enviado sale de los job IDs de la QPU.
  3. `posprocesar`: principal «node» + TREX + γ; también «edge» y sin post-selección, con y sin TREX;
     ahora cada variante trae `fraccion_disparos_aceptados` (comprobado: 7 variantes; 1,000 en
     simulación porque no hay rechazos).
  4. Espejo completo con `timeout=300`: no se lanza.
  5. `INFORME.md`: fórmula **N ≈ γ²·s²/ε²** con s medido (`circuit` 0,922; espejo corto 0,757;
     espejo completo 0,968) y tabla de ejemplo con el γ de FakeTorino.
- Todo en `origin/agente-a-slc` para que el integrador lo fusione en `main`: código de `src/comun/` y
  `src/slc/` (pipeline con el contrato del integrador), resultados de `resultados/comun/` y
  `resultados/slc/`, e `INFORME.md` con la configuración recomendada.
- Siguiente: A6 a las 16:30.

## 28/11/2026 16:09 · decisión del integrador: 2 semillas más del espejo corto

- Opción 1 elegida: espejo corto, semillas 1235 y 1236, solo mitigado, 8192 × 1, en paralelo.
  **Corriendo en segundo plano desde las 16:09.** Límite duro 16:30: lo que no termine se para y se
  apunta como no disponible.
- La 3.ª semilla del espejo completo (s1234) **se paró por decisión del integrador** (así consta en
  `INFORME.md`).
- Después, A6: informe final con las 3 semillas del espejo corto (media, barra combinada y dispersión
  entre semillas), último commit, `LISTO PARA SINCRONIZAR` y push antes de las 17:00.

## 28/11/2026 16:13 · espejo corto con 3 semillas y A6 hecha

- Terminaron las 2 semillas a las ~16:11 (118 s y 133 s de Executor, sin otros procesos):
  s1235 1,0160 ± 0,0130 (1,23σ); s1236 1,0062 ± 0,0131 (0,47σ).
- `src/slc/juntar_espejo_corto.py` → `resultados/slc/15q_espejo_corto_combinado.json`: **espejo corto
  1,0122 ± 0,0075** (barra combinada √(Σσ²)/3), dispersión entre semillas 0,0053, a 1,63σ de 1
  (compatible a 2σ). Las 3 semillas quedan por encima de 1: no significativo, anotado como riesgo.
- **A6:** `INFORME.md` completo: resumen, configuración recomendada, tabla final (con el |error| de
  la fila sin mitigar de A3, calculado: espejo 0,281, `circuit` 0,079), riesgos al pasar a la QPU (8
  puntos) y lista de archivos.

## LISTO PARA SINCRONIZAR · 28/11/2026 16:14 · commit `78494f0` (cierre del agente A)

- A1–A6 marcadas en `AGENTE.md` (A5 en versión reducida, decidida por el vigilante).
- Para fusionar en `main`: `src/comun/`, `src/slc/` (pipeline SLC con el contrato del integrador),
  `resultados/comun/`, `resultados/slc/` y `agentes/A/` (informe final, progreso y decisiones).
- Resultados clave (simulación, FakeTorino + modelo conocido): SLC `circuit` 0,6933 ± 0,0182
  (|error| 0,0020); espejo corto 1,0122 ± 0,0075 (3 semillas); espejo completo 1,033 ± 0,031
  (2 semillas). Recomendación para la QPU y riesgos en `agentes/A/INFORME.md`.
- Último push de la sesión. Bucle detenido.
- (Revisión pendiente, referencia de A3 para comparar: circuito compacto con ruido inyectado,
  espejo 0,7190 ± 0,0039; `circuit` 0,6162 ± 0,0021.)

## 28/11/2026 18:28 · A7 · comprobación 3 (normalización por espejo), en curso

- Encargo del integrador: ruido verdadero = modelo de ibm_kingston; mitigación con el mismo modelo ×s
  (s = 0,8; 0,9; 1,0; 1,2), SLC sin post-selección ni TREX, 4096 × 1, `circuit` y espejo corto.
- `simulador_con_modelo` no sirve con el modelo de Kingston (diafonía en aristas sin CZ: 12–15 % de la
  tasa). Decisión del vigilante: opción b) → `src/slc/ruido_capa.py` (ruido de capa completa, 16
  `quantum_channel` de 14 qubits por circuito), validado (−0,21σ frente al método por CZ con el modelo
  recortado; `resultados/slc/comprobacion3/validacion_ruido_capa.json`, la 1.ª versión cuenta mal los
  errores insertados: pone 0; la buena es la `_v2`).
- Escalado del modelo: `PauliLindbladMap.scale_rates(s)` (API oficial).
- **Corriendo en segundo plano desde las 18:27:** las 8 ejecuciones (`src/slc/comprobacion3.py`,
  semillas 301–308) y la validación v2.
- Sin commits: falta la identidad de git (PENDIENTE en `REVISAR.md`).

## 28/11/2026 18:33 · A7 · la sesión se cerró a las ~18:31 (probablemente por memoria)

- Las 8 ejecuciones en paralelo murieron con la sesión. Solo terminó el espejo corto con s = 0,8
  (`c3_espejo_corto_s0.8_4096x1_semilla304.json`); la validación v2 no llegó a guardarse.
- Instrucciones del integrador: commit de lo hecho (identidad Rafx2223, RESPONDIDA en `REVISAR.md`),
  relanzar solo lo que falta, **como mucho 3 procesos a la vez**, desligados de la sesión y con log,
  mirando la memoria libre antes de cada tanda. Prioridad: s = 1,0, 0,8 y 1,2; s = 0,9 solo si sobra.

## 28/11/2026 18:57 · A7 · tanda 1 terminada (3 procesos a la vez, decisión a del vigilante)

- Memoria libre mínima durante la tanda: 12 MB. `circuit` tardó 1258 s de Executor (se cree que por
  el intercambio a disco); espejo corto, 86 s.
- s = 1,0: C 0,7026 ± 0,0205 (0,35σ del exacto); M 1,0099 ± 0,0143; C/M 0,6957 ± 0,0226 (0,02σ). Control OK.
- s = 0,8: C 0,6415 ± 0,0190 (2,83σ); M 0,9761 ± 0,0130; C/M 0,6572 ± 0,0213 (1,78σ). «No empeora»: sí.
- Resumen parcial: `resultados/slc/comprobacion3/resumen.json` (solo s = 1,0 y 0,8).
- **Corriendo desde las 18:55, solo:** s = 1,2 `circuit` (semilla 305). Después, s = 1,2 espejo corto (306).

## LISTO PARA SINCRONIZAR · 28/11/2026 19:17 · commit `c66bc66` (A7, comprobación 3 completa)

- s = 1,2 terminó de 1 en 1: `circuit` 0,7174 ± 0,0225 (1064 s); espejo corto 1,0291 ± 0,0160 (51 s).
- Resumen final: `resultados/slc/comprobacion3/resumen_v2.json`. Criterio «no empeora» cumplido con
  s = 0,8 y 1,2; control s = 1 compatible. |error| de C → C/M: s = 0,8, 0,054 → 0,038; s = 1,2,
  0,022 → 0,002. Conclusión: **la normalización ayuda (o al menos no empeora)**. Cuando se corrige de
  menos (s = 0,8), el espejo solo recoge alrededor del 30 % del defecto.
- s = 0,9 **no se ejecutó** (no cabía antes de las 19:30). Sección «Comprobación 3 · normalización por
  espejo» en `INFORME.md`; A7 marcada en `AGENTE.md`.

## 28/11/2026 19:40 · A8 · calibrar la escala del modelo con el espejo (encargo del integrador)

- Entorno: el `.venv` dentro del repo no sirve en esta carpeta (ruta de 182 caracteres: la DLL de
  `sspilib` queda en 272 > 260 y Windows no la carga). Entorno nuevo con Python 3.12.10 y
  `requirements.txt` en una ruta corta; `comprobar_entorno.py`: **ENTORNO OK** (espejo ruidoso
  FakeTorino 0,6569, 40 s). Versiones fijadas comprobadas con `pip freeze`.
- Código: `src/slc/comprobacion_a8.py` (`ejecutar <t> <s> <elemento> [aleat] [semilla]` y
  `analizar`) sobre el montaje de A7 (`slc.ruido_capa`, FakeKingston, `sin_ps_sin_trex`, 4096 × 1);
  ruido verdadero = L × t, mitigación = L × s (`scale_rates`). `ejecutar` no usa el exacto; solo
  `analizar` lo usa al final. Cola de 1 en 1 con log y memoria libre: `src/slc/a8_cola.sh`
  (`PY=<python>` para usar el entorno de ruta corta).
- Análisis probado con datos sintéticos: recupera s* = 1,150; σ(s*) propagada ≈ Monte Carlo (68 %).
- **Corriendo desde las 19:39 (de 1 en 1):** los 8 espejos cortos, semillas 401–408
  (t = 1,15: s = 1,0/1,1/1,2/1,3; t = 1,0: s = 1,0/1,1/1,2/1,3). Logs en `resultados/slc/a8/logs/`.
- PREGUNTA en `REVISAR.md` (19:40): caso 2, s* en el borde de la rejilla.
- Siguiente: con los espejos, s* de los dos casos aquí y después los `circuit` (caso 1: s = 1,0, 1,2,
  1,1, 1,3; caso 2: s = 1,0 y 1,1).

## 28/11/2026 19:42 · A8 · decisión del caso 2

- Vigilante: opción a) (`REVISAR.md`). Espejo corto t = 1,0, s = 0,9 (semilla 409) en cola detrás de
  los 8; `circuit` t = 1,0, s = 0,9 solo si s* del caso 2 < 1,0.
- Memoria: el primer espejo corto llega a ~4,8 GB de conjunto de trabajo (6,5 GB de memoria privada)
  en la parte clásica de SLC; quedan < 1 GB disponibles. Vigilado en `resultados/slc/a8/logs/memoria.log`.

## 28/11/2026 19:56 · A8 · INSTRUCCIÓN DEL INTEGRADOR: recorte del caso 2

- Caso 2 (control, t = 1,0): de `circuit` SOLO s = 1,0 y s = 1,1; **no** s = 1,2 ni 1,3. Los 4 espejos
  cortos del caso 2 se mantienen. Caso 1 (t = 1,15): sin cambios, `circuit` con s = 1,0/1,1/1,2/1,3.
- Análisis del caso 2: s* con el ajuste de los 4 espejos; C(s*) interpolando entre s = 1,0 y 1,1, con
  **extrapolación lineal si s* < 1,0, indicándolo**. La linealidad de C(s) se comprueba solo en el
  caso 1 (limitación para `INFORME.md`). Avance parcial de las 21:30: se mantiene.
- Esta instrucción sustituye a la opción a) de las 19:42 (espejo y `circuit` con s = 0,9): el espejo
  t = 1,0, s = 0,9 **no se ha lanzado** (se canceló su lanzamiento automático antes de empezar) y
  ningún `circuit` del caso 2 estaba corriendo.
- `comprobacion_a8.py analizar`: el ajuste de M(s) usa solo s = 1,0–1,3; en el caso 2 extrapola por
  debajo de 1,0 y lo marca (`"extrapolado": true`); en el caso 1 añade el ajuste lineal de C(s)
  (residuos, χ²/gl, p). Probado de punta a punta con archivos sintéticos.

## 28/11/2026 20:01 · A8 · espejos cortos hechos: s* de los dos casos (antes de los `circuit`)

- 8 espejos cortos (19:39–20:00, de 1 en 1, todos código 0; ~2,5 min cada uno). Pico de memoria de un
  proceso 4,9 GB (6,5 GB privada; mínimo disponible 0,4 GB, en el primero). `resultados/slc/a8/`,
  análisis en `resultados/slc/a8/resumen.json`.

| t | s = 1,0 | s = 1,1 | s = 1,2 | s = 1,3 |
|---|---|---|---|---|
| 1,15 (caso 1) | 0,9899 ± 0,0146 | 1,0053 ± 0,0154 | 1,0008 ± 0,0164 | 1,0221 ± 0,0171 |
| 1,0 (caso 2) | 1,0152 ± 0,0142 | 1,0011 ± 0,0154 | 1,0114 ± 0,0162 | 1,0162 ± 0,0172 |
| γ_M (γ²) | 1,363 (1,859) | 1,406 (1,978) | 1,451 (2,104) | 1,496 (2,239) |

- **Caso 1:** M = 0,900 + 0,091·s (pendiente ± 0,071); residuos (σ) −0,07 / 0,34 / −0,51 / 0,22;
  χ²/gl 0,43/2 (p 0,81): lineal. **s* = 1,100 ± 0,091.**
- **Caso 2:** M = 1,002 + 0,008·s (pendiente ± 0,070); residuos (σ) 0,38 / −0,61 / 0,00 / 0,23;
  χ²/gl 0,57/2 (p 0,75). **s* = −0,19 ± 11,4: no determinado** (pendiente compatible con 0).
- Lectura: las dos pendientes son compatibles entre sí (0,9σ) y con A7 (~0,13 entre s = 0,8 y 1,2),
  pero con 4096 × 1 y la rejilla 1,0–1,3 la pendiente de M(s) solo se mide a ~1,3σ en el mejor caso.
  PREGUNTA en `REVISAR.md` (20:01) sobre el caso 2.
- **Lanzados (20:01, de 1 en 1):** `circuit` caso 1, s = 1,0 / 1,2 / 1,1 / 1,3 (semillas 411–414), y
  después caso 2, s = 1,0 / 1,1 (415–416). Los del caso 2 se pueden quitar antes de que empiecen.

## 28/11/2026 20:15 · INSTRUCCIÓN DEL INTEGRADOR: cierre de A8 y nueva tarea A9 (circuitos hermanos)

- A8: dejar terminar el `circuit` en marcha (caso 1, s = 1,0) y no lanzar ningún otro (ni espejos de la
  opción c ni más `circuit`). Resumen en `INFORME.md`, commit y push. Hecho: cola parada a las 20:15
  (el proceso del `circuit` siguió solo); la PREGUNTA del caso 2 (`REVISAR.md`, 20:01) queda resuelta
  por esta instrucción.
- A9: circuitos hermanos (mismo circuito, otro ángulo de rx; exacto conocido). Pasos 1–4 de código y
  LISTO PARA SINCRONIZAR; después, paso 5 (simulación de cada hermano, de 1 en 1).

## 28/11/2026 20:38 · A8 cerrada

- `circuit` caso 1, s = 1,0 (semilla 411): C = 0,7062 ± 0,0205, γ 1,488, Executor 2109 s (memoria
  disponible < 0,6 GB durante buena parte). |C − ex| = 0,0109 (0,53σ); C/M en s = 1 = 0,7134 ± 0,0232.
- Resumen final en `INFORME.md` (sección A8): caso 1 s* = 1,100 ± 0,091; caso 2 no concluyente; C(s*) no
  calculado (falta el resto de `circuit`); método ni aprobado ni rechazado; limitación de estadística.
  `resultados/slc/a8/resumen_v2.json`.

## LISTO PARA SINCRONIZAR · 28/11/2026 20:40 · A9 pasos 1–4 (circuitos hermanos)

- `src/slc/hermanos.py`: `circuito_hermano(θ)` usa **el mismo constructor** que el objetivo
  (`problema.construct_ising_circuit`, que ya acepta el ángulo; no se ha reescrito nada).
- Exactos (Statevector): θ = π/4 → **0,6953125000** (coincide con el valor dado, 1e-9); θ = π/8 →
  **0,918714**; θ = 3π/8 → **0,323474**. Ninguno trivial con |valor| < 0,2 o > 0,95 (π/8 queda cerca del
  límite superior).
- Capas con el layout de Kingston (FakeKingston, `transpilar` + `encajonar` de `comun.preparacion`):
  los dos hermanos tienen las mismas **17 cajas** que el objetivo (16 de CZ y la de medidas), **idénticas
  caja a caja** en refs de InjectNoise, anotaciones, qubits, CZ y medidas; refs = las del modelo de
  Kingston; nada fuera de las cajas. Solo cambian las puertas de 1 qubit dentro de las 16 cajas de CZ
  (el ángulo de rx). **El modelo aprendido vale tal cual.** `resultados/slc/a9/comprobacion_hermanos.json`.
- Para el integrador: `preparar_hermanos(backend, layout)` → `{nombre: {theta, boxed, observable,
  observable_isa, exacto, layout}}`; por cada hermano, `preparar_items(program, h["boxed"],
  h["observable_isa"], modelo, backend, layout=h["layout"], observable=h["observable"], ...)`. Da
  ValueError si las capas no coinciden con las del objetivo. No se ha tocado `qpu/` ni `src/comun/`.
- Siguiente: paso 5 (simulación de cada hermano, 4096 × 1, t = 1,0, de 1 en 1).

## 28/11/2026 20:41 · A9 · paso 5 en marcha

- `src/slc/simular_hermanos.py` (montaje de A7/A8 con t = s = 1,0; variantes sin post-selección, node y
  edge; **sin TREX**: el modelo de Kingston guardado no tiene mapa de medida y el simulador no tiene ruido
  de lectura). Prueba rápida con 8 aleatorizaciones: funciona (parte clásica 70 s; γ π/8 = 1,491).
- **Corriendo desde las 20:41 (de 1 en 1, `src/slc/a9_cola.sh`):** π/8 (semilla 501) y después 3π/8 (502),
  4096 × 1. Logs en `resultados/slc/a9/logs/`. Previsión: 20–35 min cada uno.

## 28/11/2026 20:44 · CAMBIO DEL INTEGRADOR · A9

- Los pasos 1–4 los ha hecho el integrador (`qpu/ejecutar_qpu.py` con `QPU_HERMANOS=si`): parar lo de 1–4
  y no hacer commit de ello. **Ya estaba commiteado y subido** (commit `7c0a52e`, 20:39:
  `src/slc/hermanos.py`, `resultados/slc/a9/comprobacion_hermanos.json` y la entrada «LISTO PARA
  SINCRONIZAR · A9 pasos 1–4» de arriba). **Queda sustituido por lo del integrador: no usarlo.** No se ha
  vuelto a tocar ni a commitear. PREGUNTA en `REVISAR.md` (20:48) sobre si revertirlo.
- Hermanos nuevos: **rx = 3π/16 (exacto 0,837844) y 5π/16 (exacto 0,541565)**, no π/8 y 3π/8. Solo el
  paso 5. La simulación de π/8 (semilla 501, en marcha desde las 20:41) se paró a las 20:45 sin resultado;
  3π/8 no llegó a empezar. Log: `resultados/slc/a9/logs/cola_pi8_cancelada.log`.
- `src/slc/simular_hermanos.py` reescrito: construye cada hermano con `construct_ising_circuit(15, 8, θ)`
  de `src/problema.py` (sin depender de `slc/hermanos.py`), comprueba los exactos dados con Statevector
  (coinciden: 0,837844 y 0,541565) e informa por variante valor ± σ y **sesgo = valor − exacto**.
  Variantes: sin post-selección, node y edge, **sin TREX** (sin mapa de medida en el modelo y sin ruido de
  lectura en el simulador). Prueba rápida con 8 aleatorizaciones: funciona (γ 1,491, parte clásica 61 s).
- **Corriendo desde las 20:47 (de 1 en 1):** 3π/16 (semilla 511) y después 5π/16 (512), 4096 × 1, modelo
  de Kingston con t = 1,0. Previsión: 20–35 min cada uno.

## 28/11/2026 21:16 · A9 · paso 5: 3π/16 hecho, 5π/16 en marcha

- **3π/16** (semilla 511, 4096 × 1, t = s = 1,0): γ 1,491 (γ² 2,222), sesgo acotado 0; Executor 966 s.
  Las tres variantes (sin post-selección, node, edge; sin TREX) dan lo mismo, porque en simulación se
  aceptan todos los disparos: **0,7971 ± 0,0197; sesgo −0,0408 (−2,07σ)** frente a 0,837844. Una sola
  semilla: no comprobado si es fluctuación o sesgo real.
- **5π/16** (semilla 512): en marcha desde las 21:05 (parte clásica 52 s, γ 1,491).

## LISTO PARA SINCRONIZAR · 28/11/2026 21:50 · A9 paso 5 terminado

- **5π/16** (semilla 512): γ 1,491; Executor 2519 s (MPS más lento por el mayor entrelazamiento).
  Tres variantes iguales (100 % aceptado, sin TREX): **0,5277 ± 0,0218; sesgo −0,0138 (−0,63σ)** frente
  a 0,541565.
- **3π/16** (semilla 511): **0,7971 ± 0,0197; sesgo −0,0408 (−2,07σ)** frente a 0,837844.
- En conjunto, sin sesgo significativo: χ² = 4,68 con 2 g.l. (p = 0,10); con el objetivo de A7
  (+0,35σ), p = 0,19. El pipeline funciona con los hermanos (mismo γ que el objetivo). En simulación las
  variantes no se distinguen (sin ruido de lectura ni fugas): eso solo se puede ver en hardware.
- Sección «A9 · paso 5» en `INFORME.md`. No queda nada corriendo.
