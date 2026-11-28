# PROGRESO

Una entrada por vuelta del bucle, la más reciente abajo: hora, tarea, qué se hizo, cifras, archivos
y siguiente paso.

## 27/11/2026: preparación (hecha antes de lanzar el agente)

- Entorno probado en Windows 11 con Python 3.12.10 y las versiones de `requirements.txt`.
- `src/comprobar_entorno.py`: espejo ideal ⟨Z6Z7⟩ = 1,000000; espejo ruidoso sin mitigar en
  `FakeTorino` = 0,6554 (≈ 10 s); circuito de profundidad 40 con 112 CZ.
- `src/guardia_qpu.py` comprobada: bloquea `QiskitRuntimeService`.
- Siguiente: T0.

## 28/11/2026: revisión del kit antes de lanzarlo (sin ejecutar el bucle)

- Horario movido a `CLAUDE.md`, sección 0: cierre 16:30, hora límite 17:00 del 28/11/2026.
- Plan reducido: núcleo T0 → T1 → T4 → T5 → T6 → T8 → T9; T2, T3 y T7 pasan a secundarias.
- `src/guardia_qpu.py`: ahora bloquea la clase del servicio en su origen, y con ella el alias
  `IBMQuantumComputeService` y los imports directos del submódulo. Comprobado con
  qiskit-ibm-runtime 0.52.1: bloquea los cuatro nombres y deja pasar con `QPU_PERMITIDO=si`.
- `configuracion_claude/settings.json`: quitados `cat`, `head`, `tail` y `grep` de los permitidos
  (podían leer fuera de la carpeta); prohibidos `cat`, `curl`, `wget` y leer `~/.ssh`.
- Tareas: T4 va directa al modelo inyectado; T5 empieza con una versión pequeña y el espejo debe
  dar 1 ± 0,05; T6 con parámetros reales de PNA; T8 incluye el aprendizaje de ruido con
  `layer_pair_depths=[1, 2, 4, 8]` y ejecuta SLC y PNA; T2 comprueba que TREX se aplica; T3 sin
  factor 5.
- Siguiente: T0.
- Añadido el modo multiagente: `GUIA_MULTIAGENTE.md` (para las personas), `INTERFAZ.md` (carpetas,
  formato del modelo de ruido y contrato de los pipelines), `agentes/A…D/` (tareas y registros de
  cada agente), sección 7 de `CLAUDE.md` y el prompt multiagente en `PROMPT_BUCLE.md`. Prohibidos
  también `git pull`, `merge` y `rebase` para los agentes.

## 28/11/2026: regla de no suponer nada

- Decisión del equipo: los agentes **nunca adivinan ni suponen**. Ante cualquier duda paran,
  preguntan en el chat (`PREGUNTA:`), la apuntan como `PENDIENTE` en su `REVISAR.md` y esperan la
  respuesta del vigilante. Nueva sección 8 de `CLAUDE.md`, paso 0 del protocolo y prompts actualizados.
- Quitadas de las tareas las decisiones que antes tomaba el agente solo (PEC a mano, TREX
  alternativo, cerrar tareas sin cumplir el «hecho cuando», adaptarse a la interfaz, elegir mejoras).
- Las guías piden que cada vigilante se quede con su portátil y mire el chat cada 10–15 minutos.
- 12:05 · Cambiado `git add -A` por `git add` solo de las rutas propias: `reto4/` está dentro del
  repositorio del equipo y `-A` incluía cambios de fuera (lo detectó el agente A).
