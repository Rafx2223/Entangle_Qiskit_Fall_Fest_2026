# REVISAR · agente C

Registro de preguntas al vigilante (`CLAUDE.md`, sección 8). Cada entrada: hora · tarea ·
**PENDIENTE** o **RESPONDIDA** · la pregunta · las opciones · (cuando llegue) la respuesta y quién decidió.

## 2026-11-28 12:05 · C2 · **RESPONDIDA**
**Respuesta (vigilante, en el chat):** «Opción 1 (ponderada ×8)». Se usa
`8·Σ −ln(1−e_CZ) + Σ −ln(1−e_lect)`, búsqueda exhaustiva, descartando error ≥ 0,5 o sin dato.

**Pregunta:** ¿con qué función de coste se elige «la mejor cadena lineal de 15 qubits según el error
de CZ y de lectura»? `AGENTE.md` no dice cómo combinar los dos errores.

**Datos (Target de los backends falsos, comprobado):** FakeTorino 300 aristas CZ (mediana 0,0042,
22 con error ≥ 0,5, máx. 1,0), lectura mediana 0,023 (máx. 0,57). FakeFez: CZ mediana 0,0039 (14 ≥ 0,5),
lectura mediana 0,0076. FakeMarrakesh: CZ mediana 0,0033 (26 ≥ 0,5), lectura mediana 0,0095.
En `circuit` cada una de las 14 aristas lleva 8 CZ (112/14); en el espejo, 16; cada qubit se mide una vez.

**Opciones** (en todas: búsqueda exhaustiva de caminos simples de 15 qubits y descartar aristas o
qubits con error ≥ 0,5 o sin dato):
1. *Fidelidad ponderada por uso (recomendada):* minimizar `8·Σ −ln(1−e_CZ) + Σ −ln(1−e_lect)`
   (8 = CZ por arista en `circuit`). Refleja el circuito real; pesa poco la lectura, que TREX mitiga.
2. *Fidelidad sin ponderar:* minimizar `Σ −ln(1−e_CZ) + Σ −ln(1−e_lect)` (una CZ por arista, una
   lectura por qubit). Más simple, da más peso relativo a la lectura.
3. *Otra* (p. ej. ponderar con 16, el espejo, o minimizar el peor enlace).

## 2026-11-28 12:25 · C3 · **RESPONDIDA**
**Respuesta (vigilante, en el chat, ~12:40):** «Opción 1 (post_circuit)». Se usa
`bit_flip_checks={"post_circuit": {"enable": True, "strategy": "edge", "x_pulse_type": "rx"}}`,
sin `pre_circuit`.

**Pregunta:** la versión instalada de `qiskit-ibm-runtime` (0.52.1, la de `requirements.txt`)
**no acepta** la opción `post_selection` de `NoiseLearnerV3` que pide C3.1. ¿Qué uso en su lugar?

**Comprobado:** `NoiseLearnerV3Options(post_selection={"enable": True, "strategy": "edge",
"x_pulse_type": "rx"})` → `ValidationError: post_selection — Extra inputs are not permitted`. La
opción nueva es `bit_flip_checks`, con dos partes, `pre_circuit` y `post_circuit`, cada una con
`enable` (por defecto False), `x_pulse_type` ("xslow" | "rx") y `strategy` ("node" | "edge"). En el
esquema del servidor (`ibm_quantum_schemas`, v0.3) conviven `bit_flip_checks` y el antiguo
`post_selection` («X-pulse used for the post selection measurements»), pero el cliente 0.52.1 ya
no deja enviar `post_selection`. No he encontrado ningún texto que diga explícitamente a cuál de las
dos partes equivale el antiguo `post_selection`.

**Opciones:**
1. *(la que veo más cercana)* `bit_flip_checks={"post_circuit": {"enable": True, "strategy": "edge",
   "x_pulse_type": "rx"}}`, sin `pre_circuit`. Pro: equivale a las medidas de post-selección que se
   añaden **después** del circuito (como `AddPostSelectionMeasures` en el Executor). Contra: que sea
   la equivalencia exacta no está comprobado en la documentación.
2. Activar `pre_circuit` **y** `post_circuit` (ambas edge, rx). Pro: más filtrado. Contra: descarta
   más disparos y no es lo que pedía la tarea.
3. Instalar una versión anterior de runtime que acepte `post_selection`. Contra: cambia el entorno
   probado de todo el equipo y la API de los demás agentes; no lo recomiendo.
4. Sin comprobaciones de inversión de bits en el aprendizaje.

## 2026-11-28 12:45 · C3 · **RESPONDIDA**
**Respuesta (vigilante, en el chat, ~12:46):** «Sí, 1a 2a 3a». P1 a): `boxed_circuit` es un dict
`{"espejo": …, "circuit": …}`, una llamada por estrategia (falta que una persona lo escriba en
INTERFAZ.md para A y B). P2 a): cadena de `qpu/elegir_qubits.elegir_cadena`. P3 a): sustitutos con
`num_randomizations=128`, `shots=64`, provisionales.

Tres decisiones que necesito para escribir `qpu/_sustitutos.py` y `qpu/ejecutar_qpu.py`.

**P1 · El contrato no cuadra (INTERFAZ.md §4).** `preparar_items(program, boxed_circuit, observable_isa,
modelo, backend, **opciones)` recibe **un** circuito encajonado, pero debe añadir «espejo y circuit,
mitigado y sin mitigar», y `posprocesar` devuelve `{"espejo": …, "circuit": …}`. El espejo y `circuit`
son circuitos encajonados distintos (cada uno con su template y su samplex). Según A2, comparten las
mismas 2 capas únicas, así que un solo aprendizaje sirve para los dos. Opciones (como INTERFAZ.md
solo lo editan personas, la elegida tendría que quedar escrita allí para que A y B la cumplan):
- a) *(recomendada)* `boxed_circuit` es un diccionario `{"espejo": boxed_espejo, "circuit": boxed_circuit}`:
  una llamada por estrategia, y `posprocesar` queda tal cual.
- b) Llamar a `preparar_items` y a `posprocesar` dos veces por estrategia (una por circuito), y que
  `posprocesar` devuelva solo `{"valor", "error", "variantes"}` de ese circuito.
- c) Cambiar la firma: `preparar_items(program, boxed_espejo, boxed_circuit, observable_isa, …)`.

**P2 · ¿Qué cadena de qubits usa `ejecutar_qpu.py` en la QPU?**
- a) *(recomendada)* `qpu/elegir_qubits.elegir_cadena(backend)` (C2, con el coste que decidiste),
  calculada con las calibraciones del día.
- b) `src/comun/preparacion.elegir_layout` (transpilador con `optimization_level=3`), la misma que usan A y B en simulador.

**P3 · Aleatorizaciones y disparos de los sustitutos.** El `QuantumProgram` tiene un único `shots`
(disparos por aleatorización) para todos los elementos, así que SLC y PNA tienen que compartirlo.
Los valores reales los fijarán A y B en sus pipelines, pero los sustitutos y el plan del `DRY_RUN`
necesitan unos provisionales.
- a) *(recomendada)* Los del laboratorio SLC de `material/`: `num_randomizations=128`, `shots=64`,
  marcados como provisionales.
- b) Otros que indiques.

## 2026-11-28 13:05 · C5 (y prueba de C4) · **RESPONDIDA**
**Respuesta (vigilante, en el chat):** «Opción 1, 4 aleat.»: `AerSimulator` con
`NoiseModel.from_backend(FakeTorino)` y `rx` ideal añadida a las puertas base; 4 aleatorizaciones
por elemento (64 disparos por aleatorización).

## 2026-11-28 ~16:12 · Respuesta del integrador a mis 3 preguntas · **RESPONDIDA**
Copiada: (1) 16 × 4096 confirmado. Añadir en ejecutar_qpu.py: al terminar el aprendizaje, leer su
`job.usage()` real; si costó más de lo que estimaba la tabla, recalcular el tiempo del Executor con lo
que queda de los 450 s y, si ya no cabe, parar y pedir confirmación (input()) proponiendo menos
aleatorizaciones. Ponerlo también en INSTRUCCIONES_QPU.md. (2) `num_randomizations_sin_mitigar`:
valor por defecto (512). (3) INTERFAZ.md ya corregido en main (ca05978, 14:40). (4) El PR 1 no se
fusiona hasta el cierre: lo hará el integrador. Lo demás: a las 16:30 parar la simulación con
sustitutos si no ha terminado y hacer C6. «Apunta esto como RESPONDIDA y sigue.»

## 2026-11-28 ~15:52 · Instrucciones del integrador (vía el vigilante) · **RESPONDIDA**
Copiadas: (1) **Criterio SLC/PNA** (en posprocesar.py e INSTRUCCIONES_QPU.md): para cada método
(SLC, PNA) y variante de post-selección (node, edge), con el espejo corto M ± σ: válido si
|M − 1| ≤ 2σ; puntuación = sqrt((M − 1)² + σ²); se elige el válido con menor puntuación y su valor de
circuit es el que se envía; si ninguno es válido, el de menor puntuación con un AVISO bien visible de
que decide el integrador (plan B: línea base del Estimator). Imprimir siempre la tabla completa:
método, variante, M, σ, z = |M−1|/σ, puntuación, fracción de disparos aceptados y circuit ± error.
(2) **Tiempo de QPU:** presupuesto ~10 min por cuenta; marcar en la tabla del DRY_RUN las filas que
caben en 450 s en total (con el aprendizaje) y recomendar una, explicando por qué. (3) **PNA:** B lo
subirá (B3 y B4 hechas); cuando esté en main el vigilante hará pull y lo conecto (mismo contrato,
num_randomizations=); preparar para que sea un cambio mínimo. (4) Si la simulación con sustitutos
no ha terminado a las 16:30, pararla y apuntarlo. «Apunta esto como RESPONDIDA y sigue.»

## 2026-11-28 15:20 · C5 · pregunta del integrador (vía el vigilante) · **RESPONDIDA**
**Respuesta del integrador (vía el vigilante, ~15:30), copiada:** Opción (b), aprobada.
1) No pares la simulación con sustitutos: que siga en segundo plano. Si a las 16:30 no ha terminado,
   párala como propones y apúntalo.
2) Tu vigilante ya ha traído main: tienes src/slc/pipeline.py y src/slc/nucleo.py de A.
3) Confirmado: adapta TUS scripts (ejecutar_qpu.py y posprocesar.py) a los metadatos de A
   (meta["circuitos"]). No edites el código de A. Si algo de sus metadatos no encaja con lo que
   necesitas, pregunta.
4) Confirmado: para la prueba con el SLC real usa simulador_con_modelo de A (MPS, modelo de
   resultados/comun/), con 4 × 1 aleatorizaciones y solo espejo corto + circuit. Esto NO cambia la
   decisión de las 13:05 para la simulación con sustitutos, que sigue con el ruido de FakeTorino; son
   dos pruebas distintas.
5) Lanza la prueba con el SLC real elemento a elemento si es fácil, para tener progreso; si no, de una
   vez. Si tarda más de 20 min, pregunta.
6) Mientras corren, sigue con el borrador de INSTRUCCIONES_QPU.md (para macOS) y con las
   comprobaciones de NoiseLearnerV3 (índices) y del tiempo fijo por circuito.
«Apunta esto como RESPONDIDA y sigue.»

Pregunta original:
¿Cancelar la simulación de C5 con sustitutos (desde las 13:48) y empezar la prueba con el SLC real?
Pide: (1) si hay resultados parciales y qué se perdería; (2) cuánto le queda, con progreso real;
(3) núcleos de CPU y si se pueden lanzar las dos a la vez; (4) cuánto tardaría la prueba con el SLC
real (4 × 1 aleatorizaciones, espejo corto + circuit), con datos medidos; (5) qué comprueba cada
prueba que no compruebe la otra. Después, recomendar (a) cancelar y lanzar la del SLC real, (b) dejarla
terminar y lanzar la otra en paralelo o (c) dejarla terminar y lanzar la otra después. **No ejecutar
ninguna hasta su respuesta.** Mi respuesta está en el chat (15:2x).

## 2026-11-28 13:50 · Fin del bucle de revisión y contrato ampliado · **RESPONDIDA**
**Respuesta (vigilante, en el chat, ~14:20), copiada:**
- Q1) Espejo corto: incluido por defecto (es el que decide entre SLC y PNA). Espejo completo: NO
  incluido por defecto; déjalo como opción (por ejemplo `INCLUIR_ESPEJO_COMPLETO = False`) que se pueda
  activar si sobra presupuesto en la prueba en seco.
- Q3) No lo fijes. Deja como parámetros del script los disparos por aleatorización (globales del
  QuantumProgram, compartidos por SLC y PNA) y el número de aleatorizaciones de cada estrategia por
  separado. La prueba en seco tiene que imprimir una tabla con el tiempo de QPU estimado, incluido el
  aprendizaje de ruido, para al menos estas combinaciones: disparos 4, 16 y 64 × aleatorizaciones
  256, 1024 y 4096. El integrador elegirá con esa tabla.
- Q4) Sube ya lo terminado y commiteado, dejando fuera la carpeta de la prueba en curso. Súbela cuando
  termine.
- Q5) Mantén P2 a: en la QPU, layout sale de `qpu/elegir_qubits.py`. El integrador corrige INTERFAZ.md.
- «Apunta esto como RESPONDIDA y sigue.»

Detalle de la pregunta original:
(El vigilante pidió agrupar las dudas al final del bucle.) Mientras tanto he seguido con lo ya
decidido y he dejado provisional lo que preguntan Q1 y Q2.
- **Q1 · Valores por defecto de los espejos.** `INCLUIR_ESPEJO = True` e `INCLUIR_ESPEJO_CORTO = True`
  (los dos van en el Executor). Coste estimado: espejo completo +6,3 s de QPU (3 elementos), espejo
  corto +6,3 s; total del plan ≥ 95 s con los dos y ≥ 83 s sin ninguno. ¿Los dejo así?
- **Q2 · Detalles del contrato** (los mismos que pregunta B en su REVISAR, 13:32). He supuesto, de
  forma provisional: (a) cada espejo va como `circuit` (SLC con mitigado y sin mitigar; PNA con
  mitigado); (b) los tres circuitos se miden con el mismo `observable_isa` y `layout`; (c)
  `boxed_espejo=None` o `boxed_espejo_corto=None` → no se añaden y `posprocesar` devuelve None para esa
  clave. ¿Es así? Y ¿alguien lo escribirá en `INTERFAZ.md`?
- **Q3 · Disparos compartidos.** Un `QuantumProgram` tiene un solo `shots` (disparos por aleatorización)
  para todos los elementos, de SLC y de PNA. Ahora lo tomo de `slc.pipeline.SHOTS_POR_ALEATORIZACION` (si
  existe) o 64 (sustituto). ¿Cómo lo fija el integrador: una constante en INTERFAZ, la decide C…?
- **Q4 · Push con una prueba en curso.** `AGENTE.md` pide `git status` limpio en mis carpetas para subir.
  La carpeta de C5 en curso (`resultados/qpu/prueba_local_20261128_134840/`, hasta ~15:30) lo impide, así
  que el contrato adaptado y las correcciones de la revisión no llegarán al PR hasta entonces.
  Opciones: (a) esperar; (b) permitirme subir con esa única carpeta en curso sin seguir (sin añadirla).
- ~13:50 el vigilante respondió: «okey so continue what you were doing before i sent you this once you
  finish». Decisión: seguir con el bucle (C5 en curso → C4/C5). **Q1–Q4 siguen abiertas**, con los
  valores provisionales del código. Para Q4 sigo la regla literal (a): no subo hasta que mis carpetas
  estén limpias.
- 14:12 **Q2 respondida por `INTERFAZ.md` v2** (en `origin/main`, commit f5273c9, «aprobada por el
  integrador el 28/11 a las 13:40»): dos elementos (mitigado y sin mitigar) por circuito incluido;
  mismo `layout` y mismo `observable_isa`; `None` → no se añade y la clave vale `None`; el espejo corto
  lo construye el agente; **la elección SLC/PNA se hace con el espejo corto**; `"error"` = desv. típica
  entre aleatorizaciones / √(usadas) (la del Executor aparte, `"error_executor"`). Lo aplico. Q1, Q3 y
  Q4 siguen abiertas.
- **Q5 (nueva, 14:12) · ¿De dónde sale `layout=` en la QPU?** La tabla de INTERFAZ v2 dice «Lista de
  qubits físicos de la cadena (de `elegir_layout`)», pero tu decisión P2 a (12:46) fue usar
  `qpu/elegir_qubits.elegir_cadena` (coste 8·Σ−ln(1−e_CZ)+Σ−ln(1−e_lect)). Mantengo P2 a mientras no
  digas otra cosa. ¿Sigue valiendo P2 a, o paso a `comun.elegir_layout` (transpilador, nivel 3)?

**Pregunta:** C5 dice «ejecutar el Executor en local sobre el backend falso», pero así **no se puede**:
- `Executor(mode=FakeTorino())` y `Executor(mode=AerSimulator.from_backend(FakeTorino()))` fallan con
  `AerError: unknown instruction: rx`. Las medidas de post-selección (`AddPostSelectionMeasures(
  x_pulse_type="rx")`) meten 20 × `rx(π/20)` por qubit, y FakeTorino no tiene `rx` (en la QPU se
  consigue con `use_fractional_gates=True`). El único backend falso con `rx`, `FakeFractionalBackend`,
  tiene 5 qubits y no tiene CZ.
- Coste: la plantilla final tiene 24 qubits activos (15 más 9 espectadores) y 48 medidas. Una prueba con
  2 elementos × 4 aleatorizaciones × 64 disparos en `AerSimulator(noise_model=NoiseModel.from_backend
  (FakeTorino), basis_gates=…+rx, método MPS)` lleva más de 10 min y sigue en marcha. El tamaño
  completo (6 elementos × 128 × 64 = 49 152 disparos) no es viable en este PC.
- Además, `NoiseLearnerV3` no admite modo local (comprobado), así que el aprendizaje se sustituye por el
  modelo sustituto, como ya prevé C5.

**Opciones para la prueba local** (el script de QPU no cambia en ninguna):
1. *Ruido de FakeTorino más `rx` ideal* (`AerSimulator` con `NoiseModel.from_backend(FakeTorino)` y
   `rx` añadida a las puertas base), con tamaño reducido (p. ej. 4 aleatorizaciones). Lo más fiel, pero
   puede tardar mucho (estoy midiendo cuánto).
2. *Simulador ideal (sin ruido) más `rx`*, con tamaño reducido. Rápido; solo comprueba el cableado (el
   espejo sin mitigar da 1 trivialmente).
3. *Quitar las medidas de post-selección solo en la prueba local* (con el ruido de FakeTorino). Contra:
   la prueba ya no usa la misma plantilla que la QPU.
Y además: **¿qué tamaño reducido uso?** (propuesta: 4 aleatorizaciones por elemento; los disparos por
aleatorización, 64, son los del sustituto).
