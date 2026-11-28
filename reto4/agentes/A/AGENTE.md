# AGENTE A · modelo de ruido, código común y SLC

- **Rama:** `agente-a-slc`
- **Escribes solo en:** `src/comun/`, `src/slc/`, `resultados/comun/`, `resultados/slc/`, `agentes/A/`
- **Tus registros:** `agentes/A/PROGRESO.md`, `agentes/A/REVISAR.md`, `agentes/A/INFORME.md`
- **Contrato que debes cumplir:** `INTERFAZ.md`, secciones 2, 3 y 4.

B y C dependen de tu código común. **Tu primera prioridad es que `src/comun/` exista y funcione.**

## Tareas (en orden; marca `[x]` solo cuando se cumpla el «hecho cuando»)

- [x] **A1 · Arranque.** Comprobar que estás en la rama `agente-a-slc` (si no existe:
      `git switch -c agente-a-slc`). Ejecutar `src\comprobar_entorno.py`. Primer commit.
      *Hecho cuando*: `ENTORNO OK` y hay commit.
- [x] **A2 · Código común.** `src/comun/referencia.py` (valores exactos de `circuit` y
      `circuit_mirror` → `resultados/comun/referencia_local.json`), `src/comun/preparacion.py` y
      `src/comun/modelo_ruido_io.py`, con las firmas de `INTERFAZ.md`. Probar con `FakeTorino`:
      2 capas únicas de 2 qubits, y el espejo con las mismas 2 capas.
      *Hecho cuando*: se ejecutan, el espejo exacto da 1,000000, y en `agentes/A/PROGRESO.md` hay
      una entrada que empieza por **`LISTO PARA SINCRONIZAR`** con el hash del commit.
- [x] **A3 · Modelo de ruido (T4 de `TAREAS.md`, vía c).** Construir el modelo de Pauli-Lindblad
      por capa única a partir de las tasas del backend falso, inyectarlo de forma controlada y
      guardarlo con `guardar_modelo` en `resultados/comun/modelo_ruido_FakeTorino.json`.
      Opcional, máximo 30 min: probar `NoiseLearnerV3` o `qiskit-noise-learning` en local. Si no
      funcionan, sigue con la vía (c), que es la decidida; si funcionan, **pregunta** antes de
      usarlos en su lugar. *(Parte opcional no realizada por decisión del equipo.)*
      *Hecho cuando*: el JSON existe, se carga con `cargar_modelo`, y hay otra entrada
      `LISTO PARA SINCRONIZAR`.
- [x] **A4 · SLC (T5 de `TAREAS.md`).** Versión pequeña primero (6 qubits, 2 pasos), luego 15 qubits
      con el modelo de A3. Escribir `src/slc/pipeline.py` con `preparar_items` y `posprocesar`
      según `INTERFAZ.md`, sección 4.
      *Hecho cuando*: con el modelo inyectado, el espejo mitigado da 1 ± 0,05, hay fila de
      SLC para `circuit` y otra entrada `LISTO PARA SINCRONIZAR`. Si no llega a 1 ± 0,05, o el
      `Executor` local no acepta programas con samplex, **para y pregunta**.
- [x] **A5 · Barridos de SLC.** `bias_tolerance` en 0; 0,001; 0,01; 0,03; 0,1, con γ² y sesgo
      acotado; número de aleatorizaciones; más tiempo de CPU para los límites (`evolution_max_terms`,
      `timeout`). Si sobra tiempo: SLC + DD. Gráficas en `resultados/slc/figuras/`.
      *Hecho cuando*: hay una configuración de SLC recomendada, justificada con números.
- [x] **A6 · Cierre (desde la hora de cierre).** `agentes/A/INFORME.md` completo: tabla,
      configuración recomendada, riesgos al pasar a la QPU. Último commit.
- [x] **A7 · Comprobación 3 de la normalización por espejo** (encargo del integrador, 28/11 ~18:15;
      sustituye a las anteriores). *Hecho cuando*: datos en `resultados/slc/comprobacion3/` y sección
      en `INFORME.md` con tabla y conclusión. Hecho con s = 0,8, 1,0 y 1,2; s = 0,9 no se ejecutó por tiempo.
