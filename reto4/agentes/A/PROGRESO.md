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
