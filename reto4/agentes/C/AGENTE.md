# AGENTE C · scripts de QPU

- **Rama:** `agente-c-qpu`
- **Escribes solo en:** `qpu/`, `resultados/qpu/`, `agentes/C/`, `INSTRUCCIONES_QPU.md`
- **Tus registros:** `agentes/C/PROGRESO.md`, `agentes/C/REVISAR.md`, `agentes/C/INFORME.md`
- **Contrato que usas:** `INTERFAZ.md`, secciones 2 y 4.
- **Excepción a la regla 7 de `CLAUDE.md` y al prompt del bucle (solo agente C; la decidió el
  vigilante el 28/11/2026):** esta excepción manda sobre el «nunca hagas git push» del prompt.
  - **Push:** sube tu rama con `git push origin agente-c-qpu` justo después de cada commit, con
    `git status` limpio en tus carpetas. Solo esa orden exacta: nunca otra rama, nunca `upstream`,
    nunca `--force`/`-f`.
  - **Pull request:** si todavía no hay un PR abierto de `agente-c-qpu` hacia `main` en
    `origin` (`Rafx2223/Entangle_Qiskit_Fall_Fest_2026`), ábrelo una sola vez con
    `gh pr create --repo Rafx2223/Entangle_Qiskit_Fall_Fest_2026 --base main --head agente-c-qpu`
    y un título y una descripción en español que resuman tus tareas hechas. Después, cada push
    actualiza ese mismo PR: no abras otro. **Nunca** lo fusiones (`gh pr merge`), ni lo cierres, ni
    abras PR hacia `upstream` (el repositorio oficial). Si `gh` no está instalado o no tiene sesión
    iniciada, no intentes arreglarlo: avisa al vigilante (sección 8 de `CLAUDE.md`) y sigue con tus tareas.
  - `pull`, `merge` y `rebase` siguen prohibidos.

Tú **no** ejecutas nada en la QPU: escribes y pruebas con backends falsos los scripts que lanzará
una persona. Hasta que lleguen `src/comun/`, `src/slc/pipeline.py` y `src/pna/pipeline.py` (los
sincroniza una persona), usa sustitutos propios en `qpu/_sustitutos.py` que cumplan el contrato.
En cada vuelta, mira si ya existen los de verdad y cámbiate a ellos. **No los copies ni los edites.**
Si no te queda ninguna tarea que no dependa de ellos, avisa al vigilante y espera.

## Tareas (en orden; marca `[x]` solo cuando se cumpla el «hecho cuando»)

- [x] **C1 · Arranque.** Comprobar que estás en la rama `agente-c-qpu` (si no existe:
      `git switch -c agente-c-qpu`). Ejecutar `src\comprobar_entorno.py`. Primer commit.
      *Hecho cuando*: `ENTORNO OK` y hay commit.
- [x] **C2 · `qpu/elegir_qubits.py`.** Con un `backend` como argumento, elige la mejor cadena lineal
      de 15 qubits según el error de CZ y de lectura. Probar con `FakeTorino`, `FakeFez` y
      `FakeMarrakesh`.
      *Hecho cuando*: devuelve una cadena válida (conectada, 15 qubits) en los tres.
- [x] **C3 · `qpu/ejecutar_qpu.py`.** Empieza con `import guardia_qpu`. `DRY_RUN = True` por
      defecto (solo imprime el plan: circuitos, disparos y tiempo estimado). Lee la instancia de
      `IBM_INSTANCE`. Pide confirmación con `input()` antes de cada trabajo. Guarda los job IDs en
      `qpu/jobs.json` y reutiliza los que ya existan. Backend con `use_fractional_gates=True`
      (volver a pedirlo después de `least_busy`). Orden:
      1. Aprendizaje de ruido con `NoiseLearnerV3`: `num_randomizations=32`,
         `shots_per_randomization=128`, `layer_pair_depths=[1, 2, 4, 8]` (opción `[1, 2, 4, 8, 16]`),
         post-selección `"edge"` con `x_pulse_type="rx"`. La opción `post_selection` está obsoleta
         desde runtime 0.49: comprobar en local que la versión instalada la acepta y apuntar el aviso.
         Si no la acepta, **para y pregunta**.
      2. Justo después y en el mismo backend: **un solo** trabajo del `Executor` con los elementos de
         SLC y de PNA (espejo y `circuit`), vía `preparar_items` de cada pipeline.
      *Hecho cuando*: `DRY_RUN` imprime un plan coherente con `FakeTorino`.
- [x] **C4 · `qpu/posprocesar.py`.** A partir de `qpu/jobs.json`, llama a `posprocesar` de SLC y de
      PNA y muestra primero el espejo de cada estrategia (con post-selección `"node"` y `"edge"`),
      luego el valor de `circuit` con su barra de error. No llama a `check_result`.
      *Hecho cuando*: funciona con los resultados de la prueba de C5.
- [ ] **C5 · Prueba de punta a punta con `FakeTorino`.** Ejecutar el Executor en local sobre el
      backend falso. El aprendizaje de ruido no tiene versión local documentada: en la prueba,
      sustituirlo por el modelo de `resultados/comun/` (o un sustituto) y dejarlo dicho en
      `REVISAR.md`. Repetir la prueba en cuanto lleguen los pipelines de verdad de A y B.
      *Hecho cuando*: los tres scripts funcionan de principio a fin con los pipelines de verdad
      (o, si no han llegado antes de la hora de cierre, con los sustitutos, y queda dicho).
- [ ] **C6 · Cierre (desde la hora de cierre).** `INSTRUCCIONES_QPU.md` paso a paso para la
      persona: guardar su cuenta, `$env:QPU_PERMITIDO="si"`, `$env:IBM_INSTANCE="..."`, ejecutar,
      revisar el espejo de SLC y de PNA, **elegir la estrategia con el espejo de la QPU**,
      posprocesar y `check_result(valor)`. `agentes/C/INFORME.md` con el presupuesto de QPU.
      Último commit.
