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

## 2026-11-28 12:25 · C3 · **PENDIENTE**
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
