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
