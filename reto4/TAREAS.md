# TAREAS: reto 4 «Noise Busters»

> **Modo multiagente:** este archivo es solo de referencia. Cada agente tiene sus tareas en
> `agentes/<X>/AGENTE.md` y no marca nada aquí (ver `CLAUDE.md`, sección 7).

**Núcleo** (en este orden): T0 → T1 → T4 → T5 → T6 → T8 → T9.
**Secundarias** (solo con el núcleo hecho): T2, T3, T7.

Marca `[x]` solo cuando se cumpla el «hecho cuando». Las cifras y los detalles van en
`PROGRESO.md`. Ante cualquier duda, **pregunta y espera** (`CLAUDE.md`, sección 8). Las horas de cierre y límite están en `CLAUDE.md`,
sección 0.

## Núcleo

- [ ] **T0 · Arranque.** `git init` si no hay repo, rama `hackathon/reto4`, primer commit.
      Ejecutar `src\comprobar_entorno.py`.
      *Hecho cuando*: imprime `ENTORNO OK` y hay un commit.
- [ ] **T1 · Referencias locales.** `src/referencia.py`: ⟨Z6Z7⟩ ideal de `circuit` y de
      `circuit_mirror` con `Statevector`, guardado en `resultados/referencia_local.json`
      (solo para calibrar, regla 3). Incluye además el valor sin mitigar de los dos circuitos
      en `FakeTorino` (1 semilla basta aquí; la línea base completa es T2).
      *Hecho cuando*: el espejo da 1,000000 y el JSON existe.
- [ ] **T4 · Modelo de ruido en local.** Ir **directamente** a la vía (c): construir un modelo
      de Pauli-Lindblad disperso por capa única (pesos 1 y 2 sobre las aristas de la cadena) a
      partir de las tasas de error de CZ y de un qubit del backend falso, e **inyectarlo de forma
      controlada** (p. ej. `PauliLindbladError` de Aer justo después de cada capa de CZ) en una
      simulación sin el resto del ruido. Así el modelo es conocido y la mitigación se puede
      comprobar contra él.
      - Encajonar con `generate_boxing_pass_manager(twirling_strategy="active",
        inject_noise_site="after", ...)` y `find_unique_box_instructions` (deben salir 2 capas
        únicas de 2 qubits). Comprobar que el espejo tiene las mismas 2 capas únicas.
      - Opcional, máximo 30 min: probar si `NoiseLearnerV3(mode=<AerSimulator>)` o
        `qiskit-noise-learning` funcionan en local. Si no funcionan, sigue con la vía (c), que ya
        es el camino decidido (los tutoriales de IBM no tienen versión en simulador de este paso).
        Si funcionan, **pregunta** antes de usarlos en lugar de la vía (c).
      *Hecho cuando*: hay un modelo por capa única guardado en `resultados/` y está documentado
      cómo se construyó.
- [ ] **T5 · Laboratorio SLC portado.** Rehacer el flujo de `material/SLC_magnetization_partner_lab.ipynb`
      (cajas → límites backward/forward → `merge_bounds` → `samplomatic.build` → `Executor`
      local → TREX + post-selección + reescalado por γ) para 15 qubits, 8 pasos y el observable
      Z6Z7, con el modelo de T4.
      - **Primero, una versión pequeña** (6 qubits, 2 pasos) para comprobar que el `Executor`
        local acepta programas con samplex y cuánto tarda. Si no los acepta, **para y
        pregunta** (una opción a proponer: aplicar el muestreo de PEC a mano, con circuitos
        twirleados, signos y γ).
      - Ojo con los dos inversores (canónico para `trex_factors`, virtual para
        `executor_expectation_values`) y con ligar **todas** las refs de `noise_scales`.
      - Barrer `bias_tolerance` en 0; 0,001; 0,01; 0,03; 0,1 y apuntar γ² y el sesgo acotado.
      *Hecho cuando*: con el modelo inyectado de T4, el espejo mitigado da 1 ± 0,05 y hay fila
      de SLC para `circuit`. Si no llega a 1 ± 0,05, **para y pregunta** antes de dar la tarea por
      cerrada o de cambiar nada.
- [ ] **T6 · PNA.** Mismo modelo de ruido con `qiskit_addon_pna.generate_noise_mitigating_observable`
      (mirar la firma real). Barrer `max_err_terms` y `max_obs_terms` (p. ej. 1 000; 10 000;
      50 000) y el número de términos que se miden. Al ejecutar, **todas** las `noise_scales` a 0
      (el ruido solo se usa en la propagación clásica). Comprobar cuántas bases de medida hacen
      falta con `get_measurement_bases`. Usar `if __name__ == "__main__":` (multiproceso).
      *Hecho cuando*: espejo ≈ 1 y fila de PNA en `INFORME.md`.
- [ ] **T8 · Script final para la QPU (lo lanza la persona, tú NO).**
      - `qpu/elegir_qubits.py`: con un `backend` como argumento, elige la mejor cadena lineal de
        15 qubits según error de CZ y de lectura. Pruébalo solo con backends falsos.
      - `qpu/ejecutar_qpu.py`: `DRY_RUN = True` por defecto (solo imprime el plan, el número de
        circuitos y disparos y el tiempo estimado). Lee la instancia de la variable de entorno
        `IBM_INSTANCE`. Antes de enviar cada trabajo pide confirmación con `input()`. Guarda los
        job IDs en `qpu/jobs.json` y reutiliza los que ya existan. Orden:
        1. **Aprendizaje de ruido** con `NoiseLearnerV3`: `num_randomizations=32`,
           `shots_per_randomization=128`, `layer_pair_depths=[1, 2, 4, 8]` (los tutoriales de IBM
           limitan la profundidad a ~la mitad de las 16 capas de 2 qubits; dejar `[1, 2, 4, 8, 16]`
           como opción), post-selección `"edge"` con `x_pulse_type="rx"`. La opción
           `post_selection` está obsoleta desde runtime 0.49: comprobar en local que sigue
           funcionando con la versión instalada y apuntar el aviso.
        2. **Justo después y en el mismo backend**: un único trabajo del `Executor` con el
           espejo y `circuit` para **SLC y PNA**, más un elemento sin mitigar de referencia.
        Backend con `use_fractional_gates=True` (volver a pedirlo después de `least_busy`).
      - `qpu/posprocesar.py`: a partir de `qpu/jobs.json`, calcula el valor mitigado y su barra de
        error para SLC y para PNA, con post-selección `"node"` y `"edge"`, y muestra primero el
        espejo de cada estrategia para que la persona elija.
      - Prueba de punta a punta de los tres con `FakeTorino` en lugar del backend real.
      *Hecho cuando*: `ejecutar_qpu.py` en modo DRY_RUN y la prueba con el backend falso funcionan.
- [ ] **T9 · Cierre (a partir de la hora de cierre).** `INFORME.md` completo (tabla, estrategia
      recomendada, por qué, riesgos) e `INSTRUCCIONES_QPU.md` paso a paso para la persona:
      guardar su cuenta, `$env:QPU_PERMITIDO="si"`, `$env:IBM_INSTANCE="..."`, ejecutar, revisar
      el espejo de SLC y de PNA, **elegir la estrategia con el espejo de la QPU**, posprocesar y
      `check_result(valor)`. Último commit.
      *Hecho cuando*: los dos archivos están y el commit está hecho.

## Secundarias (solo con el núcleo hecho)

- [ ] **T2 · Línea base ruidosa.** `src/base_sin_mitigar.py`: valor sin mitigar (equivalente a
      resilience level 0) de los dos circuitos en `FakeTorino` y `FakeFez`, con 5 semillas.
      Luego TREX solo (`resilience_level=1` del `EstimatorV2` de qiskit-ibm-runtime en modo
      local, o equivalente). **Comprobar que TREX se aplica de verdad**: en modo local las
      opciones de resiliencia pueden ignorarse. Si el valor con TREX sale igual que sin él,
      **para y pregunta** (una opción a proponer: el TREX del posprocesado de `qiskit-addon-utils`).
      *Hecho cuando*: las filas están en `INFORME.md`.
- [ ] **T3 · ZNE de referencia.** ZNE con plegado de puertas (`qiskit_mitigation.GateFolding`;
      ver el bloque de código de `material/noise_busters.ipynb`, incluido el apaño
      `program._semantic_role = None`) o con Mitiq. Factores **pequeños**: (1; 1,5; 2; 3) si la
      herramienta admite factores no enteros (Mitiq sí); si no, (1, 3). **No usar 5**: con 112 CZ
      serían ~560 CZ y la señal queda casi en cero, lo que hace inestable la extrapolación.
      Extrapolación lineal y exponencial, con y sin twirling.
      *Hecho cuando*: las filas de ZNE están en `INFORME.md`.
- [ ] **T7 · Barridos y combinaciones.** SLC: número de aleatorizaciones y disparos.
      Combinaciones: SLC + DD (`apply_dynamical_decoupling` de
      `qiskit_ibm_runtime.executor.dynamical_decoupling`), PNA + SLC, ZNE encima. Gráficas de
      |error| y de tiempo de QPU estimado frente al parámetro, en `resultados/figuras/`.
      *Hecho cuando*: hay una estrategia ganadora justificada con números y un presupuesto de QPU.
