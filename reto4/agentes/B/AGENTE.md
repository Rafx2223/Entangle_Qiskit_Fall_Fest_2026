# AGENTE B · PNA

- **Rama:** `agente-b-pna`
- **Escribes solo en:** `src/pna/`, `resultados/pna/`, `agentes/B/`
- **Tus registros:** `agentes/B/PROGRESO.md`, `agentes/B/REVISAR.md`, `agentes/B/INFORME.md`
- **Contrato que debes cumplir:** `INTERFAZ.md`, sección 4. Usas el código común de A (sección 2)
  y su modelo de ruido (sección 3).

El código común de A llega a tu rama cuando una persona lo sincroniza. **No lo esperes parado**: en
cada vuelta, mira si existen `src/comun/preparacion.py` y `resultados/comun/modelo_ruido_FakeTorino.json`.
Si no, sigue con B2. Si ya has terminado B2 y sigue sin llegar, avisa al vigilante y espera.
**No copies ni reescribas `src/comun/`**: es de A.

## Tareas (en orden; marca `[x]` solo cuando se cumpla el «hecho cuando»)

- [x] **B1 · Arranque.** Comprobar que estás en la rama `agente-b-pna` (si no existe:
      `git switch -c agente-b-pna`). Ejecutar `src\comprobar_entorno.py`. Primer commit.
      *Hecho cuando*: `ENTORNO OK` y hay commit.
- [x] **B2 · PNA en pequeño, sin depender de A.** Mirar la firma real de
      `qiskit_addon_pna.generate_noise_mitigating_observable` (`inspect.signature`). Reproducir el
      quickstart de PNA (circuito no encajonado con `PauliLindbladError` de Aer) con 6 qubits y
      2 pasos de nuestro circuito, y un modelo sintético propio guardado en `resultados/pna/`.
      Comprobar contra `Statevector` y medir tiempos. Usar `if __name__ == "__main__":` (multiproceso).
      *Hecho cuando*: el valor mitigado se acerca al exacto y está apuntado cuánto tarda.
- [x] **B3 · PNA en el problema real (cuando exista `src/comun/`).** Con `encajonar` y el modelo de
      A, ruta encajonada con `refs_to_noise_model_map`. Escribir `src/pna/pipeline.py` con
      `preparar_items` y `posprocesar` según `INTERFAZ.md`. Al ejecutar, **todas** las
      `noise_scales` a 0. Comprobar cuántas bases de medida hacen falta (`get_measurement_bases`).
      *Hecho cuando*: espejo ≈ 1 con el modelo inyectado, fila de PNA para `circuit` y una entrada
      **`LISTO PARA SINCRONIZAR`** en tu `PROGRESO.md` con el hash del commit.
- [x] **B4 · Barridos de PNA.** `max_err_terms` y `max_obs_terms` (1 000; 10 000; 50 000),
      `search_step`, y cuántos términos se miden (10, 30, 100). Ojo: la precisión no siempre mejora
      al subirlos. Tiempo de CPU de cada configuración. Gráficas en `resultados/pna/figuras/`.
      *Hecho cuando*: hay una configuración de PNA recomendada, justificada con números.
- [ ] **B6 · PNA con bases extra (integrador, 28/11 ~17:15; sustituye a las anteriores, hechas).**
      Con el modelo real `resultados/comun/modelo_ruido_ibm_fez_20261128.json` (su layout), FakeFez y
      `simulador_con_modelo` (MPS sin truncamiento): opción K en `src/pna/pipeline.py` (mide todos los
      términos del top K de Õ, agrupados con `get_measurement_bases`, un elemento por base; contrato
      v2; `posprocesar` combina las bases); error si la fracción de ‖Õ‖₁ NO medida supera el 5 %.
      Validar el espejo corto (1–2 σ) con K = 10 y K = 30 y apuntar las bases. Comparar con SLC a igual
      coste (~262 000 disparos, γ² SLC = 7,5): σ de PNA en `circuit`, K y reparto de disparos.
      *Hecho cuando*: pipeline probado, tabla en INFORME, recomendación (lanzar PNA o no) y
      **LISTO PARA SINCRONIZAR** con push.
      *Actualización (17:35):* modelo PRINCIPAL `modelo_ruido_ibm_kingston_20261128.json` con
      FakeKingston; comprobación con el de Fez (FakeFez). Referencia SLC en Kingston: Executor
      `dc5funthdvas73br3q30`, edge+TREX ± 0,0107 en `circuit` con 262 144 disparos (4 × 4096 × 16),
      γ² = 2,2. `posprocesar` debe seguir dando node/edge y con/sin TREX.
- [x] **B5 · Cierre (desde la hora de cierre).** `agentes/B/INFORME.md` completo: tabla,
      configuración recomendada, riesgos al pasar a la QPU. Último commit.
