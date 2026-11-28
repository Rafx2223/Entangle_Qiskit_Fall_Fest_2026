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
