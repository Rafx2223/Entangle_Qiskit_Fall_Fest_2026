# PROGRESO · agente C

Una entrada por vuelta del bucle, la más reciente abajo: hora, tarea, qué se hizo, cifras,
archivos y siguiente paso. Cuando un commit deba llegar a los demás agentes, la entrada empieza por
`LISTO PARA SINCRONIZAR` e incluye el hash del commit.

## 2026-11-28 12:01 · C1 · Arranque
- Rama comprobada: `agente-c-qpu` (al día con `origin/agente-c-qpu`).
- `src/comprobar_entorno.py`: `Imports OK`, circuit profundidad 40 y 112 CZ, espejo ideal 1,000000,
  espejo ruidoso sin mitigar (FakeTorino, precisión 0,01) 0,6918 en 55 s → `ENTORNO OK`.
- Aún no existen `src/comun/`, `src/slc/pipeline.py` ni `src/pna/pipeline.py`: usaré sustitutos en
  `qpu/_sustitutos.py` cuando una tarea los necesite (C3).
- El directorio `.claude/` (permisos del kit, puesto por la persona) está sin seguir en git; no es
  carpeta mía, así que hago `git add` solo de mis carpetas para no incluirlo.
- Siguiente: C2 (`qpu/elegir_qubits.py`).

## 2026-11-28 12:05–12:12 · C2 · Elección de la cadena de 15 qubits
- 12:05 pregunté por la función de coste (REVISAR.md). 12:08 el vigilante decidió la opción 1:
  `8·Σ −ln(1−e_CZ) + Σ −ln(1−e_lect)`, descartando error ≥ 0,5 o sin dato.
- `qpu/elegir_qubits.py`: búsqueda exhaustiva de caminos simples con poda (ramificación y poda) y
  validación (15 qubits distintos, cada par consecutivo con CZ en el `target`). Guarda JSON en
  `resultados/qpu/cadenas_20261128_120901.json`.
- Resultados (todas VÁLIDAS, < 1 s cada una):
  - FakeTorino: [60, 61, 62, 63, 73, 82, 81, 80, 92, 99, 100, 101, 102, 103, 93], coste 0,7274
    (fidelidad estimada 0,483), e_CZ máx 0,0048, e_lect máx 0,054.
  - FakeFez: [140, 141, 142, 143, 136, 123, 124, 125, 126, 127, 137, 147, 146, 145, 144], coste 0,4583
    (0,632), e_CZ máx 0,0040, e_lect máx 0,0166.
  - FakeMarrakesh: [5, 6, …, 15, 19, 35, 34, 33], coste 0,3021 (0,739), e_CZ máx 0,0036, e_lect máx 0,0098.
- Comprobación de la poda: con n = 4 y n = 7 en FakeTorino y FakeFez coincide exactamente con una
  búsqueda sin poda.
- Push: `AGENTE.md` permite ahora `git push origin agente-c-qpu` con `git status` limpio, pero el
  `.claude/` sin seguir (no es mío) hace que no esté limpio, así que **no subo** la rama.
- Siguiente: C3 (`qpu/ejecutar_qpu.py`, con sustitutos).

## 2026-11-28 12:15–12:25 · C3 · Revisión de la API (parado por una pregunta)
- Leídos `material/SLC_magnetization_partner_lab.ipynb` y `material/noise_busters.ipynb`, que muestran
  el flujo encajonado → `NoiseLearnerV3` → `samplomatic.build` → `QuantumProgram` → `Executor`.
- Firmas comprobadas (runtime 0.52.1): `NoiseLearnerV3(mode, options)`, `.run(instructions, dry_run=False)`;
  `Executor(mode, options)`, `.run(program, dry_run=False)`. El `dry_run` de runtime es del servidor:
  no lo usamos, nuestro `DRY_RUN` será local. `QuantumProgram(shots, items, noise_maps, ...)`,
  `append_samplex_item(circuit, samplex, samplex_arguments, *, shape, chunk_size)`.
  `FakeTorino()` no recibe argumentos (no admite `use_fractional_gates`).
- **Bloqueo:** `NoiseLearnerV3Options` rechaza `post_selection` (`Extra inputs are not permitted`).
  Su sustituto es `bit_flip_checks.{pre_circuit, post_circuit}`. Lo he preguntado (REVISAR.md,
  12:25, PENDIENTE). No avanzo con C3 hasta que llegue la respuesta.

## 2026-11-28 12:35–12:49 · C3 · `qpu/ejecutar_qpu.py` y `qpu/_sustitutos.py` (hecho)
- Decisiones del vigilante (REVISAR.md): `bit_flip_checks.post_circuit` (edge, rx) en lugar de
  `post_selection`; contrato con `boxed_circuit = {"espejo", "circuit"}`; cadena de `elegir_cadena`
  (C2); sustitutos con 128 aleatorizaciones × 64 disparos (provisional).
- `AGENTE.md` cambió (decisión del vigilante, commit 7e42734): ahora subo la rama con
  `git push origin agente-c-qpu` después de cada commit (nunca otra rama, upstream ni --force; pull,
  merge y rebase siguen prohibidos; nunca fusionar ni cerrar el PR) y hay un PR abierto,
  https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/pull/1. `gh` no está en el PATH de
  Git Bash; lo uso con su ruta completa (`C:\Program Files\GitHub CLI\gh.exe`), con la sesión ya iniciada.
- Comprobado en local: el espejo y `circuit` comparten las mismas capas únicas (refs `rcbaA` y `r1eaA`,
  más la caja de medida para TREX) y la misma caja de medida, así que **un solo** aprendizaje
  sirve para los dos. El encajonado no conserva `layout`; lo recupero de la caja de medida.
- Comprobado: los índices locales de los generadores (`generate_noise_model_paulis`) siguen el
  orden canónico (qubits físicos de la caja ordenados), no el de `ins.qubits`. Un primer intento lo
  suponía y la validación lo detectó.
- `qpu/_sustitutos.py`: sustituto de `comun` (transpilar, encajonar, observable_isa), modelo de ruido
  sustituto (tasa e_CZ/15 en los 15 Paulis de cada CZ, lectura con λ = −½ln(1−2p)), y pipelines sustitutos:
  SLC = PEC completo (noise_scales −1, más un elemento sin mitigar), PNA = noise_scales 0 (sin PNA real).
- `qpu/ejecutar_qpu.py`: `import guardia_qpu` primero, `DRY_RUN = True`, `IBM_INSTANCE`, `input()`
  antes de cada trabajo, `qpu/jobs.json` con reutilización (también reutiliza el backend y la cadena del
  aprendizaje), `least_busy` (Heron) y después `service.backend(nombre, use_fractional_gates=True)`,
  NoiseLearnerV3 y luego un solo Executor con SLC y PNA. Guarda los metadatos del Executor en
  `resultados/qpu/metadatos_executor_*.json` (para C4).
- `OPCIONES_APRENDIZAJE` pasa la validación de `NoiseLearnerV3Options` en local. `NoiseLearnerV3` **no
  admite modo local** (`ValueError: NoiseLearnerV3 is currently not supported in local mode`).
- **DRY_RUN con FakeTorino** (`resultados/qpu/plan_20261128_124911.json`): aprendizaje con 2 capas
  Lindblad y 1 caja TREX, 2336 circuitos, 299 008 disparos, ≥ 76 s; Executor con 6 elementos
  (SLC espejo/circuit mitigado y sin mitigar; PNA espejo/circuit), 768 circuitos, 49 152 disparos, ≥ 13 s.
  γ del sustituto SLC (PEC completo): espejo 5,165 (γ² 26,7), circuit 2,273 (γ² 5,17); coherente,
  porque γ_espejo = γ_circuit². Total ≥ 89 s (cota inferior).
- **No comprobado:** `modo_qpu()` (la rama real) no se puede ejecutar sin hardware; solo se ha
  revisado leyendo el código.
- Siguiente: C4 (`qpu/posprocesar.py`) y C5 (prueba local de punta a punta).

## 2026-11-28 12:52–13:05 · C4/C5 · posprocesado escrito; prueba local parada por una pregunta
- `qpu/posprocesar.py` (C4): lee `qpu/jobs.json` o el archivo de jobs que se le pase; con la QPU
  descarga los resultados (pide `QPU_PERMITIDO` e `IBM_INSTANCE`) y en local los carga de disco. Usa el
  mismo pipeline que construyó los elementos (sustituto o real, según los metadatos), muestra primero
  el espejo de SLC y de PNA (variantes node/edge, con y sin TREX) y luego `circuit` con 1 σ. Guarda
  `resultados/qpu/posprocesado_*.json`. No llama a `check_result`. **No comprobado todavía**: su
  «hecho cuando» depende de los resultados de C5.
- `qpu/resultados_locales.py`: guardar y cargar el resultado del programa (npz por elemento) y el del
  aprendizaje (JSON → `NoiseLearnerV3Results` con `from_generators`).
- C5: el Executor local falla con `unknown instruction: rx` (las medidas de post-selección usan `rx`,
  que FakeTorino no tiene). La alternativa más cercana (Aer con ruido de FakeTorino y `rx` ideal) es
  muy lenta: 24 qubits activos, más de 10 min con 2 × 4 × 64 disparos y sigue en marcha (proceso en segundo
  plano bf2jeok99). Pregunta en REVISAR.md (13:05, PENDIENTE). Parado hasta la respuesta.

## 2026-11-28 13:10 · C5 · prueba local (opción 1, 4 aleatorizaciones)
- 13:08 el vigilante respondió «Opción 1, 4 aleat.» (REVISAR.md).
- Paré la medición bf2jeok99: llevaba unos 20 min y unos 6800 s de CPU sin acabar 2 elementos × 4 × 64 =
  512 disparos (> 2,3 s por disparo). La prueba de C5 completa tiene 6 elementos × 4 × 64 = 1536 disparos,
  la mitad de ellos con el espejo (el doble de profundo): previsiblemente más de 1 h.
- `qpu/prueba_local.py`: misma preparación y mismo programa que `ejecutar_qpu.py`, aprendizaje sustituto
  guardado como `NoiseLearnerV3Results`, Executor local con `AerSimulator(NoiseModel.from_backend
  (FakeTorino), rx ideal, MPS)`, todo en `resultados/qpu/prueba_local_<fecha>/` con su propio `jobs.json`.
  La opción `--depuracion` (sin ruido, 1 aleatorización, carpeta `depuracion_*`) solo sirve para cazar
  errores de cableado y no cuenta como C5.
- Depuración (`--depuracion`, 13:11): 6 elementos, 384 disparos, Executor local en 80 s;
  `posprocesar.py resultados/qpu/depuracion_20261128_131141/jobs.json` funciona de principio a fin
  (`resultados/qpu/posprocesado_20261128_131320.json`). Comprobaciones sin ruido: espejo sin mitigar
  = +1,0000 exacto; post-selección node = edge (no descarta nada); TREX da 1,0595 porque corrige una
  lectura ruidosa del modelo sustituto que el simulador sin ruido no tiene (esperado). La barra de
  error es la desviación de la media: con PEC, γ/√64 = 5,165/8 = 0,646 ✓.
- **Error encontrado y corregido (13:15–13:18):** al calibrar la depuración con el exacto (regla 3,
  solo para medir el error), `circuit` sin mitigar se desviaba ≈ 3σ en un simulador **sin ruido**. Los
  bits crudos estaban bien (Z6Z7 = 0,75 por clbits), pero `layout_desde_medidas` reconstruía mal el
  layout ([60, 61, 92, 102, …] en vez de [60, 61, 62, 63, 73, …]): tomaba el índice de clbit del cuerpo
  de la caja como clbit exterior (los clbits del cuerpo van por posición con `caja.clbits`). El espejo
  no lo detecta, porque ahí cualquier ZZ da 1. Corregido, y `preparar_problema` comprueba ahora que el
  layout leído de las medidas es la cadena pedida (pasa con FakeTorino y FakeFez). Afectaba a: la
  base de medida (sin efecto, porque ZZ es todo Z), el observable virtual y TREX en el posprocesado.
- Resultados afectados, no borrados y marcados: `resultados/qpu/depuracion_20261128_131141/ERRONEA.txt`
  y la prueba abortada `resultados/qpu/prueba_local_20261128_131340/ABORTADA.txt` (paré bpm0t9mmq).
- Depuración repetida (`depuracion_20261128_131748`, posprocesado `posprocesado_20261128_131930.json`):
  sin ruido, `circuit` sin mitigar da 0,844 ± 0,067 (SLC) y 0,656 ± 0,094 (PNA), coherentes con el
  exacto dentro de unos 2σ; espejo sin mitigar = 1 exacto. El cableado queda comprobado.
- **En marcha (segundo plano):** `prueba_local.py` de verdad (opción 1: ruido FakeTorino, rx ideal,
  4 aleatorizaciones, 1536 disparos), tarea bb3crcgs6, desde 13:19, carpeta
  `resultados/qpu/prueba_local_20261128_131930/`.

## 2026-11-28 13:25 · Bucle de revisión (decisión del vigilante)
- El vigilante pidió en el chat: «haz un bucle de revisión durante los próximos 30 mins para
  confirmar que no haya errores». Hasta ≈ 13:55, mientras corre C5, reviso mis scripts en varias
  pasadas, con prioridad en la rama de QPU real (`modo_qpu`), que no se puede ejecutar.
- El vigilante añadió: «caso tengas dudas o cosas que preguntarme, pregunta al final del bucle». Las
  dudas que salgan se agrupan para el final de la revisión.
- También lanzado: un revisor independiente (subagente que solo lee, sin conocer mis conclusiones)
  sobre los seis scripts de `qpu/`.
- **Pasada 1 (13:25–13:28), rama real:**
  - Riesgo corregido: si el backend real no diera `default_rep_delay` (o faltaran duraciones), la
    estimación del plan fallaba con `None + float` **antes** de enviar el aprendizaje. Ahora
    `tiempos_backend` nunca falla: ese término vale 0 y el plan imprime un AVISO. Probado con un backend
    sin `configuration()`.
  - `modo_qpu()` separado en comprobaciones de entorno más servicio y `flujo_qpu(service, instancia,
    NoiseLearnerV3, Executor)`, para poder probar la lógica real con dobles locales sin tocar la guardia
    ni `QPU_PERMITIDO`.
  - `qpu/prueba_flujo_qpu.py` (nuevo): servicio doble con FakeTorino, NoiseLearner doble (valida las
    opciones con `NoiseLearnerV3Options` y devuelve el aprendizaje sustituto) y Executor doble (no simula).
    **Los 4 casos pasan:** (4) «no» → nada enviado ni `jobs.json`; (1) nuevo → aprendizaje y Executor;
    (2) repetir → reutiliza los dos sin reenviar; (3) solo aprendizaje → lo reutiliza con su backend y su
    cadena, y envía el Executor. Las 4 llamadas a `service.backend` llevan `use_fractional_gates=True`.
    Archivos en `resultados/qpu/prueba_flujo_20261128_132716/`.
  - Cosmético: los mensajes «guardado en qpu/jobs.json» muestran ahora la ruta real.
  - `DRY_RUN` repetido tras los cambios: mismo plan (`plan_20261128_132800.json`).
