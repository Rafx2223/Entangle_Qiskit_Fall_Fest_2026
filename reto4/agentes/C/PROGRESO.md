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
- **Pasada 2 (13:29–13:31), comprobaciones numéricas del posprocesado:**
  - Cadena de índices de Z6Z7: virtual (6, 7) → físico (81, 80) → canónico (6, 5). TREX con un error de
    lectura X (λ = 0,05) en un solo qubit canónico: el factor solo cambia para los canónicos 5 y 6
    (1,1052 = e^(2λ), el esperado) y vale 1 en los otros 13. ✓
  - γ del sustituto SLC: `gamma_from_noisy_boxes` = exp(2Σλ) calculado a mano sobre las cajas:
    espejo, 32 cajas, 5,1651; circuit, 16 cajas, 2,2727. ✓
- **Contrato ampliado del integrador (vía el vigilante, ~13:40):** `posprocesar` devuelve también
  `"espejo_corto"` (o None si no se lanzó); `boxed_espejo=` y `boxed_espejo_corto=` son opcionales en
  `preparar_items` (por `**opciones`), y `layout=` y `observable=` (virtual) son obligatorios. Sustituye
  al dict de P1 a. `INTERFAZ.md` aún no lo recoge (lo apunta también B en su REVISAR, 13:32).
  - Hecho: sustitutos adaptados (boxed_circuit = solo `circuit`, espejos opcionales, layout y observable
    obligatorios y comprobados contra las medidas y contra observable_isa; posprocesar devuelve None
    para los espejos no lanzados). En `ejecutar_qpu.py`, `INCLUIR_ESPEJO` e `INCLUIR_ESPEJO_CORTO`
    (por defecto True; está en las preguntas) y `PASOS_ESPEJO_CORTO = 4`. El espejo corto se construye
    como el espejo de `problema.py` (sin tocarlo): 112 CZ, exacto 1,0. Comparte las capas únicas: el
    mismo aprendizaje sirve. `posprocesar.py` muestra los dos espejos.
  - `DRY_RUN`: 9 elementos (SLC circuit/espejo/espejo_corto × mitigado/sin mitigar, más PNA × 3), 1152
    circuitos, 73 728 disparos, ≥ 19 s; total ≥ 95 s (`plan_20261128_134625.json`). γ espejo_corto =
    γ circuit = 2,273 (16 capas cada uno) ✓.
- **Revisor independiente (terminó ~13:43):** no encontró nada que dé un valor numérico erróneo en la
  QPU (comprobó codificadores v0.3/v2.0, orden de qubits, refs deterministas y decodificadores al
  reutilizar trabajos). Hallazgos corregidos:
  1. `cargar_modulos` caía en silencio al sustituto si un pipeline real fallaba al importarse →
     ahora usa el sustituto solo si **no existe** el archivo; si existe y falla, el error se ve.
  2. Al reutilizar job IDs no se miraba si el trabajo había fallado → `comprobar_estado` para con
     instrucciones si el estado es ERROR o CANCELLED. Se muestra la fecha del aprendizaje reutilizado.
  3. Los AVISOS de la estimación y los módulos usados no salían en la confirmación del Trabajo 1 → ahora sí.
  4. `least_busy` sin `use_fractional_gates=True` podía elegir un backend sin rx → ahora filtra por
     fraccionarias (firma comprobada en runtime 0.52.1).
  5. El plan del Executor podía fallar con metadatos de los pipelines reales (forma no fijada en
     INTERFAZ) → ahora nunca falla: si no puede, da un resumen con aviso.
  6. TREX supone que `resultado_aprendizaje[-1]` es la caja de medida → `preparar_problema` comprueba
     que la última instrucción única es la caja de medida, y `_posprocesar` que el mapa tiene 15 qubits.
  7. `confirmar` acepta «si» y «sí».
- Pruebas tras los cambios: `prueba_flujo_qpu.py` **pasa 5 casos** (el nuevo, el 5: aprendizaje
  reutilizado en ERROR → se para sin enviar) (`prueba_flujo_20261128_134647`); depuración sin ruido con
  el contrato nuevo (`depuracion_20261128_134701`, posprocesado `posprocesado_20261128_134840.json`):
  espejo y espejo corto sin mitigar = 1,0000, `circuit` sin mitigar 0,56 ± 0,10 (exacto a 1,3σ).
- La prueba C5 con el contrato viejo (bb3crcgs6) quedó obsoleta: parada y marcada
  (`prueba_local_20261128_131930/ABORTADA.txt`). **Relanzada con el contrato nuevo:** tarea brnzza5ia,
  desde 13:48 (9 elementos × 4 × 64 = 2304 disparos; previsiblemente hasta ~15:30).
- Fin del bucle de revisión (13:50): dudas en REVISAR.md (PENDIENTE, 13:50).

## 2026-11-28 13:50–14:18 · Seguir el bucle (decisión del vigilante) y aplicar INTERFAZ v2
- ~13:50 el vigilante: «continue what you were doing». Sigo; Q1, Q3 y Q4 abiertas con valores
  provisionales (REVISAR.md).
- 14:10 `git fetch` (solo lectura): `origin/main` trae `INTERFAZ.md` v2 (f5273c9), que responde a Q2.
  Aplicado:
  - PNA sustituto con **dos elementos** por circuito (mitigado y sin mitigar).
  - `"error"` = desv. típica entre aleatorizaciones / √(usadas), con `"error_executor"` aparte.
    Comprobado a mano: con 2 aleatorizaciones reales, _valor da 0,6562 ± 0,0937, igual que el cálculo
    directo.
  - `posprocesar.py` muestra primero el **espejo corto**, marcado como «elección de estrategia».
  - Nueva duda Q5: INTERFAZ v2 dice que `layout=` sale «de `elegir_layout`», y P2 a dice
    `elegir_cadena`. Mantengo P2 a.
- `DRY_RUN` (`plan_20261128_141258.json`): 12 elementos, 1536 circuitos, 98 304 disparos, ≥ 25 s; total
  ≥ 101 s.
- Depuración sin ruido con v2 (`depuracion_20261128_141319`, `posprocesado_20261128_141716.json`):
  funciona de principio a fin; espejos sin mitigar = 1,0000. La barra entre aleatorizaciones sale `nan`
  con 1 aleatorización (esperado).
- La prueba C5 en curso (brnzza5ia, desde 13:48) es anterior a v2: tiene el PNA de un solo
  elemento. El nuevo posprocesado la lee igual (recorre los elementos de los metadatos). Cuando
  termine la posproceso y lo dejo dicho.

## 2026-11-28 14:20–14:45 · Respuestas Q1–Q5 aplicadas
- Respuesta del vigilante (copiada en REVISAR.md, RESPONDIDA).
- Q4: rama subida a las 14:22 (`9193194`), con la carpeta de C5 en curso fuera.
- Q1: `INCLUIR_ESPEJO_CORTO = True` (decide entre SLC y PNA) e `INCLUIR_ESPEJO_COMPLETO = False` (opción).
- Q3: `SHOTS_POR_ALEATORIZACION` (global del QuantumProgram), `NUM_RANDOMIZATIONS_SLC` y
  `NUM_RANDOMIZATIONS_PNA` son parámetros; los valores (64, 128, 128) son provisionales. Se pasan a
  `preparar_items` con la opción `num_randomizations=` (`OPCION_ALEATORIZACIONES`). **Ojo, integrador:**
  INTERFAZ v2 no fija ese nombre; los pipelines reales de A y B tienen que aceptarlo (o cambiar
  `OPCION_ALEATORIZACIONES`). El sustituto ya no exige 64 disparos.
- El `DRY_RUN` imprime la tabla pedida (disparos 4/16/64 × aleatorizaciones 256/1024/4096): tiempo por
  estrategia y total con aprendizaje, de 78 s a 611 s (en INFORME.md). Lleva la advertencia del tiempo
  fijo por circuito, que no está incluido.
- Q5: P2 a se mantiene (layout de `qpu/elegir_qubits.py`); el integrador corrige INTERFAZ.md.
- Pruebas: `DRY_RUN` correcto (`plan_20261128_144320.json`: 8 elementos, ≥ 93 s con 64 × 128);
  `prueba_flujo_qpu.py` pasa los 5 casos (`prueba_flujo_20261128_144347`).
- C5 (brnzza5ia) sigue en marcha desde las 13:48, con la configuración de entonces (los dos espejos y
  el PNA de un elemento).

## 2026-11-28 15:20–15:50 · Opción (b) del integrador: prueba con el SLC real
- 15:2x, pregunta del integrador (cancelar C5 o no): respondida con datos. Sin resultados parciales;
  progreso no medible; 4 núcleos físicos / 8 lógicos; ralentización medida en paralelo ≈ 1,8×.
  Recomendé (b) y **el integrador la aprobó** (REVISAR.md, RESPONDIDA).
- El `git pull` me lo denegaron los permisos; lo hizo el vigilante. Ojo: el merge de `main` quedó a
  medias y lo cerró mi `git commit` de las 15:25, así que **`cdceac1` es el commit de merge** aunque su
  mensaje hable de la pregunta. El contenido es correcto.
- Adaptado a los metadatos de A (`meta["circuitos"][c]["indice_mitigado" | "indice_sin_mitigar" |
  "gamma"]`), sin tocar su código: `items_y_gamma` en `ejecutar_qpu.py` (plan y tabla) y
  `variantes_de` en `posprocesar.py` (variantes anidadas). A acepta `num_randomizations=` ✓.
- El modelo de A (`resultados/comun/modelo_ruido_FakeTorino.json`) es para **la misma cadena** que
  la de C2 ([60, 61, 62, 63, 73, 82, 81, 80, 92, 99, 100, 101, 102, 103, 93]) y tiene las mismas refs.
- `qpu/prueba_slc_real.py` (nuevo): SLC real más PNA sustituto, `simulador_con_modelo` de A (MPS, solo el
  modelo de A), 4 × 1, `circuit` + espejo corto, **elemento a elemento** (guarda cada uno al acabar).
  **Resultado (`prueba_slc_real_20261128_153350`): de principio a fin sin errores**; preparación con
  cotas de SLC 216 s + simulación 27 s (8 elementos: unos 6 s los de `circuit` y unos 0,5 s los del
  espejo corto). Posprocesado (`posprocesado_20261128_154229.json`): espejo corto sin mitigar = 1,0000;
  los mitigados no significan nada con 4 disparos (el espejo corto de SLC da 1,5534 = γ·1). C4 queda
  hecho (funciona con los resultados de la prueba de C5).
- `DRY_RUN` con `src/comun` y `src/slc` reales (`plan_20261128_154158.json`): plan y tabla correctos con
  los metadatos de A.
- **Índices de NoiseLearnerV3:** samplomatic inyecta el mapa de cada ref en el orden de los qubits del
  circuito exterior (`samplomatic/builders/get_builder.py:149-151`), lo mismo que documenta
  `NoiseLearnerV3Result.to_pauli_lindblad_map` («physical qubit order») y que usan
  `generate_noise_model_paulis` y el modelo de A (14 qubits ordenados). Como no se puede comprobar sin
  hardware, la rama real comprueba el modelo aprendido antes de enviar el Executor
  (`comprobar_modelo_aprendido`: refs, número de qubits y que los generadores de peso 2 caigan en pares
  acoplados). Pasa con el modelo de A y detecta un modelo con índices en el orden de la caja (99
  generadores en pares no acoplados) y una ref que falta.
- **Tiempo fijo por circuito** (guía oficial de IBM «Workload usage», changelog y «Dry-run jobs»,
  leídos): la fórmula de IBM es 2 s por sub-trabajo + (rep_delay + duración) × ejecuciones; el atajo es
  `2 + 0,00035·ejecuciones`. **No documenta tiempo fijo por circuito ni por aleatorización.** El
  rep_delay por defecto sigue en 250 µs en Heron (el de 1 µs es solo de ibm_phoenix). El uso se cobra en
  RU (1 RU = 1 min). El `dry_run` del servidor no gasta QPU, pero **no está disponible en el plan
  Open**. La tabla del `DRY_RUN` lleva ahora también la columna «atajo IBM» (de 112 s a 843 s).
- `INSTRUCCIONES_QPU.md`: **borrador para macOS** (pasos 0–7). Lo completo en C6.
- En marcha: la simulación con sustitutos (brnzza5ia, desde 13:48). A las 16:30 la paro si sigue.

## 2026-11-28 15:52–16:12 · Criterio SLC/PNA, presupuesto de 450 s y PNA de B
- Instrucciones del integrador (REVISAR.md, RESPONDIDA).
- **Criterio en `posprocesar.py`** (`elegir_estrategia` + `imprimir_eleccion`): con el espejo corto,
  para SLC/PNA × node/edge: válido si |M−1| ≤ 2σ, puntuación √((M−1)² + σ²), se elige el válido de
  menor puntuación y se envía su circuit; si ninguno es válido, AVISO grande («decide el integrador»).
  Tabla completa con M, σ, z, puntuación, válido, fracción aceptada y circuit ± error, guardada en el
  JSON (`eleccion`). Regla aplicada literalmente: σ = 0 con M = 1 cuenta como válido; solo un σ no
  finito queda inválido. Corregido al probar: mis metadatos sustitutos también tienen la clave
  "circuitos" (como lista), así que la fracción aceptada mira primero "items". Probado con
  `prueba_slc_real_20261128_153350` (`posprocesado_20261128_160411.json`): funciona; los valores no
  significan nada con 4 × 1.
- **Tabla del DRY_RUN:** marca «✓ cabe» las filas con total ≤ 450 s (aprendizaje incluido, con la
  columna mayor) y recomienda **16 disparos × 4096 aleatorizaciones** (292 s con el atajo IBM, 158 s de
  margen): la que más ejecuciones da dentro del presupuesto y, a igualdad, la de más aleatorizaciones
  (barra entre aleatorizaciones; A recomienda muchas aleatorizaciones con pocos disparos).
  `plan_20261128_160807.json`.
- **PNA de B** (leído en `origin/agente-b-pna`, solo lectura): mismo formato que A
  (`meta["circuitos"][c]["indice_mitigado" | "indice_sin_mitigar" | "post_selector"]`, variantes
  `node_trex`…), así que plan, posprocesado y criterio lo leen sin cambios; se conectará solo cuando
  exista `src/pna/pipeline.py` en la rama (pull del vigilante). **Para el integrador:** B tiene además
  `num_randomizations_sin_mitigar` (512 por defecto) para su elemento sin mitigar; mi script solo pasa
  `num_randomizations`. Se puede fijar con `OPCIONES_PNA = {"num_randomizations_sin_mitigar": N}`. El
  plan usa las formas reales del programa, pero la tabla escala todos los elementos con las mismas
  aleatorizaciones.
- `INSTRUCCIONES_QPU.md`: criterio de elección y presupuesto (450 s, recomendada) añadidos.

## 2026-11-28 16:12–16:18 · 16 × 4096 confirmado y comprobación del uso real
- Respuesta del integrador (REVISAR.md, RESPONDIDA): 16 × 4096 confirmado y puesto por defecto
  (`SHOTS_POR_ALEATORIZACION = 16`, `NUM_RANDOMIZATIONS_SLC = NUM_RANDOMIZATIONS_PNA = 4096`); el sin
  mitigar de B queda en 512; INTERFAZ ya corregido (ca05978, ya está en mi rama por el merge); el PR 1
  lo fusiona el integrador al final.
- `comprobar_presupuesto` (rama real, tras el aprendizaje): lee `job.usage()` (con reintentos, porque
  vale 0 hasta ser definitivo). Si el aprendizaje costó más de lo estimado (la mayor de las dos
  estimaciones), recalcula el Executor con lo que queda de 450 s. Si no cabe, para y propone la mayor
  de 2048/1024/512/256/128 aleatorizaciones que quepa (`input()`: si / número / no) y reconstruye el
  programa.
- `prueba_flujo_qpu.py` **pasa 7 casos** (nuevos: 6, uso real 400 s → quedan 50 s, el Executor
  necesitaba 186 s → propone 1024 (≈ 46 s) → enviado con 1024; 7, responder «no» → no se envía). La
  prueba usa los sustitutos para no repetir las cotas de SLC (`prueba_flujo_20261128_161502`).
- `INSTRUCCIONES_QPU.md`: paso de la comprobación de presupuesto y 16 × 4096 por defecto.

## LISTO PARA SINCRONIZAR · 2026-11-28 16:23–16:36 · C5 con SLC y PNA reales y C6 (commit 43a58e1)
- La rama trae `main` con el PNA de B y el cierre de A (merge 3e72b0f, del vigilante).
- 16:23 **simulación con sustitutos parada** por orden del integrador (≈ 2 h 35 min, ≈ 55 000 s de CPU,
  sin resultados parciales): `resultados/qpu/prueba_local_20261128_134840/ABORTADA.txt`.
- **C5 hecha con los pipelines de verdad:** `qpu/prueba_slc_real.py` con `comun`, SLC y PNA reales
  (cargados sin cambios), 4 × 1, `circuit` + espejo corto (`prueba_slc_real_20261128_162346`):
  preparación 132 s + simulación 212 s (200 s el `circuit` sin mitigar de PNA, con 512 aleatorizaciones).
  Posprocesado y criterio de elección de principio a fin (`posprocesado_20261128_162946.json`); con
  4 × 1 el criterio da AVISO, lo esperado.
- **C6:** `DRY_RUN` final con SLC y PNA reales (`plan_20261128_163234.json`): aprendizaje 76 s (atajo IBM
  107 s), Executor 105 s (145 s), **total ≈ 252 s con el atajo IBM** (margen ≈ 198 s sobre 450 s).
  `INSTRUCCIONES_QPU.md` en versión final para macOS y `INFORME.md` con la configuración recomendada,
  el presupuesto, los resultados de cableado y los riesgos.
- Todas las tareas C1–C6 están marcadas.
