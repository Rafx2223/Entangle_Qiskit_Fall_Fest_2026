# AGENTE D · líneas base y ZNE (opcional)

Lanza este agente solo si tenéis un cuarto portátil y uso de Claude de sobra: sus resultados sirven
de referencia y de plan B, pero no son el núcleo.

- **Rama:** `agente-d-base`
- **Escribes solo en:** `src/base/`, `resultados/base/`, `agentes/D/`
- **Tus registros:** `agentes/D/PROGRESO.md`, `agentes/D/REVISAR.md`, `agentes/D/INFORME.md`

## Tareas (en orden; marca `[x]` solo cuando se cumpla el «hecho cuando»)

- [ ] **D1 · Arranque.** Comprobar que estás en la rama `agente-d-base` (si no existe:
      `git switch -c agente-d-base`). Ejecutar `src\comprobar_entorno.py`. Primer commit.
      *Hecho cuando*: `ENTORNO OK` y hay commit.
- [ ] **D2 · Línea base (T2 de `TAREAS.md`).** Sin mitigar y con TREX, `FakeTorino` y `FakeFez`,
      5 semillas, los dos circuitos. **Comprobar que TREX se aplica de verdad** en modo local; si no,
      **para y pregunta** (una opción a proponer: el TREX del posprocesado de `qiskit-addon-utils`).
      *Hecho cuando*: las filas están en `agentes/D/INFORME.md`.
- [ ] **D3 · ZNE (T3 de `TAREAS.md`).** Factores pequeños: (1; 1,5; 2; 3) si la herramienta admite
      factores no enteros (Mitiq sí); si no, (1, 3). **No usar 5.** Extrapolación lineal y
      exponencial, con y sin twirling.
      *Hecho cuando*: las filas de ZNE están en `agentes/D/INFORME.md`.
- [ ] **D4 · DD y coste.** Efecto de DD sobre la línea base y estimación del tiempo de QPU de cada
      estrategia de D. Gráficas en `resultados/base/figuras/`.
      *Hecho cuando*: hay una recomendación de plan B (la mejor estrategia barata) con números.
- [ ] **D5 · Cierre (desde la hora de cierre).** `agentes/D/INFORME.md` completo. Último commit.
