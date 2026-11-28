# INSTRUCCIONES_QPU · lanzar el reto 4 en la QPU real (macOS)

Agente C, tarea C6 (versión final, 28/11/2026). Lo ejecuta **una persona**; el agente no envía nada a
IBM. Probado en Windows con backends falsos y dobles locales del servicio; la rama real no se puede
probar sin hardware (ver «Qué no está comprobado», al final).

Resumen: (1) preparar el entorno, (2) guardar la cuenta, (3) prueba en seco y elegir parámetros,
(4) lanzar los dos trabajos (aprendizaje de ruido y Executor), (5) posprocesar, (6) elegir SLC o PNA
con el **espejo corto** y enviar el valor de `circuit` con `check_result`.

Todas las órdenes se lanzan desde la carpeta `reto4/` del repositorio, en la Terminal de macOS.

---

## 0. Antes de empezar

- Rama con todo integrado: el código común y el SLC de A, el PNA de B y los scripts de C. Al lanzar la
  prueba en seco (paso 3), la línea `Módulos:` **no debe decir `SUSTITUTO`** para `comun`, `SLC` ni
  `PNA`. Si lo dice, falta código: no sigas.
- Presupuesto: plan Open, unos 10 min de QPU cada 28 días por cuenta. El uso se mide ahora en RU
  (1 RU = 1 min de QPU). Mira lo que te queda en la web de IBM Quantum antes de lanzar.

## 1. Entorno (solo la primera vez)

Hace falta Python 3.12 (`python3.12 --version`; si no lo tienes, instálalo, por ejemplo con Homebrew o
desde python.org).

```bash
cd reto4
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/comprobar_entorno.py      # debe terminar con «ENTORNO OK»
```

(`preparar_entorno.ps1` es para Windows; en macOS se usan las órdenes de arriba.)

## 2. Guardar la cuenta de IBM Quantum (solo la primera vez; lo haces tú)

Abre `.venv/bin/python` y escribe, con **tus** datos (no los pegues en ningún archivo del repositorio
ni en el chat):

```python
from qiskit_ibm_runtime import QiskitRuntimeService
QiskitRuntimeService.save_account(token="<TU_API_KEY>", instance="<TU_INSTANCIA>", set_as_default=True)
```

La clave queda en `~/.qiskit/`, fuera del repositorio. Nunca hagas commit de ella.

## 3. Prueba en seco (no envía nada) y elección de parámetros

```bash
.venv/bin/python qpu/ejecutar_qpu.py
```

Con `DRY_RUN = True` (valor por defecto) usa FakeTorino, imprime el plan y la **tabla de tiempo de
QPU**, y la guarda en `resultados/qpu/plan_<fecha>.json`. Comprueba:

1. `Módulos:` sin `SUSTITUTO` (paso 0).
2. La tabla «disparos × aleatorizaciones». Las filas que caben en **450 s en total** (aprendizaje de
   ruido incluido, con la columna mayor) llevan «✓ cabe», y una lleva «← RECOMENDADA». Con FakeTorino
   es **16 disparos × 4096 aleatorizaciones** (292 s con el atajo de IBM, 158 s de margen): la que más
   ejecuciones da dentro del presupuesto y, a igualdad, la de más aleatorizaciones. **El integrador la
   confirmó (16:12) y ya está puesta por defecto** en `qpu/ejecutar_qpu.py`:
   - `SHOTS_POR_ALEATORIZACION`: disparos por aleatorización, compartidos por SLC y PNA.
   - `NUM_RANDOMIZATIONS_SLC` y `NUM_RANDOMIZATIONS_PNA`.
   - `INCLUIR_ESPEJO_COMPLETO`: `False` por defecto. Ponlo a `True` solo si sobra presupuesto; añade 4
     elementos.
   - Mira las dos columnas: «total» (sin tiempos fijos) y «atajo IBM» (fórmula oficial, con 2 s por
     trabajo). Planifica con la mayor.
3. Vuelve a ejecutar la prueba en seco tras cambiar los parámetros y comprueba el total.

**Presupuesto con la configuración por defecto** (prueba en seco del 28/11 con SLC y PNA reales):
aprendizaje ≈ 107 s + Executor ≈ 145 s = **≈ 252 s (≈ 4,2 min ≈ 4,2 RU)** con el atajo de IBM, sobre
un tope de 450 s. La fórmula propia da 181 s, sin tiempos fijos. En la QPU el script vuelve a
calcularlo con las duraciones del backend real.

## 4. Lanzar en la QPU real

1. En `qpu/ejecutar_qpu.py`, cambia `DRY_RUN = True` por `DRY_RUN = False`.
2. En la Terminal:

```bash
export QPU_PERMITIDO="si"            # desactiva la guardia (solo tú)
export IBM_INSTANCE="<TU_INSTANCIA>"
.venv/bin/python qpu/ejecutar_qpu.py
```

Qué hace, en orden:

- Elige el Heron menos ocupado **con puertas fraccionarias** (hacen falta para `rx`) y la mejor cadena
  de 15 qubits con las calibraciones del día (`qpu/elegir_qubits.py`).
- **Trabajo 1, aprendizaje de ruido (NoiseLearnerV3):** muestra circuitos, disparos, tiempo estimado,
  opciones, circuitos del Executor y módulos, y pide confirmación. Escribe `si` para enviarlo. El job ID
  se guarda en `qpu/jobs.json`. Espera a que termine (el aprendizaje cuesta ≈ 1,3 min de QPU con las
  opciones actuales).
- Comprueba el modelo aprendido (refs, número de qubits y orden de los índices). Si algo no cuadra,
  **para sin enviar el Executor**.
- **Comprueba el presupuesto con el uso real** (decisión del integrador): lee `job.usage()` del
  aprendizaje. Si costó más de lo estimado, recalcula si el Executor cabe en lo que queda de los
  **450 s**. Si no cabe, **para y te propone menos aleatorizaciones** (2048, 1024, 512…, la mayor que
  quepa): escribe `si` para aceptarla, otro número para usar ese, o `no` para parar sin enviar el
  Executor (el aprendizaje queda guardado y se reutiliza). Si el uso aún no está disponible, avisa y
  usa la estimación.
- **Trabajo 2, Executor (SLC + PNA, `circuit` + espejo corto):** imprime el plan y pide confirmación. Al
  escribir `si`, se envía y se guarda en `qpu/jobs.json`.

Si se corta o cierras la Terminal, **vuelve a lanzar la misma orden**: reutiliza los trabajos de
`qpu/jobs.json` (no los reenvía). Si un trabajo terminó en `ERROR` o `CANCELLED`, el script lo dice y
explica qué entrada borrar de `qpu/jobs.json` para reenviarlo.

## 5. Posprocesar (no envía nada)

Con las mismas variables de entorno del paso 4:

```bash
.venv/bin/python qpu/posprocesar.py
```

Muestra, por este orden, (1) el **espejo corto** de SLC y de PNA (ideal = 1), luego el espejo completo
si se lanzó, y (2) ⟨Z6Z7⟩ de `circuit` de cada estrategia, con su barra de error (desviación típica
entre aleatorizaciones / √n; entre paréntesis, la del Executor). Lo guarda en
`resultados/qpu/posprocesado_<fecha>.json`.

## 6. Elegir la estrategia y enviar

`posprocesar.py` aplica el **criterio del integrador** y lo imprime en el bloque «3) ELECCIÓN DE
ESTRATEGIA». Para cada método (SLC, PNA) y variante de post-selección (node, edge), con el **espejo
corto** M ± σ (σ: desviación típica entre aleatorizaciones / √n):

- **válido** si |M − 1| ≤ 2σ;
- **puntuación** = √((M − 1)² + σ²);
- se elige el **válido con menor puntuación**, y **su valor de `circuit`** (mismo método, misma
  variante, con TREX) es el que se envía. El script lo imprime en la línea «ELEGIDO: …».
- Si **ninguno es válido**, imprime el de menor puntuación con un **AVISO** bien visible: entonces
  **decide el integrador** (por ejemplo, plan B con la línea base del Estimator). No envíes nada sin su
  decisión.

La tabla completa (método, variante, M, σ, z = |M−1|/σ, puntuación, si es válido, fracción de disparos
aceptados por la post-selección y circuit ± error) se imprime siempre y se guarda en el JSON del
posprocesado (clave `eleccion`).

Para enviar el valor elegido, en `.venv/bin/python` (en la misma Terminal del paso 4):

```python
from qc_grader.challenges.fallfest_2026.noise_buster import check_result
check_result(<valor de circuit>)
```

## 7. Después

- `unset QPU_PERMITIDO`.
- Haz commit de `qpu/jobs.json` y de `resultados/qpu/` (job IDs y resultados, para reproducir).
- Apunta el uso real de cada trabajo (`job.usage()` en la web o en Python) en el informe.

---

## Qué no está comprobado

- La ejecución contra IBM (no se puede sin hardware). La lógica de envío y reutilización está probada
  con dobles locales (`qpu/prueba_flujo_qpu.py`, 7 casos) y el cableado de punta a punta con
  simuladores (`qpu/prueba_slc_real.py`, SLC y PNA reales).
- Las órdenes de macOS no se han ejecutado en un Mac (el agente trabaja en Windows); son las
  equivalentes estándar (`.venv/bin/python`, `export`).
- Riesgos y detalles: `agentes/C/INFORME.md`, sección «Riesgos al pasar a la QPU real».
