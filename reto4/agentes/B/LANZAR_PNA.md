# Lanzar la ejecución única de PNA en ibm_kingston (la lanza una PERSONA)

Script: `src/pna/qpu_pna.py` (agente B). Coste estimado: ≈ 170 s de QPU (aprendizaje ≥ 76 s +
Executor ≈ 94 s; cota inferior, sin compilación ni tiempo fijo por trabajo). Todo desde la carpeta
`reto4/` en PowerShell. El agente no ve ni guarda la API key.

## 0. Cuenta de IBM Quantum (solo si no está guardada ya en este PC)

Comprobar si ya hay una cuenta guardada (no imprime el token):

```powershell
.venv\Scripts\python.exe -c "from qiskit_ibm_runtime import QiskitRuntimeService as S; print(list(S.saved_accounts()))"
```

Si sale `[]`, guardarla. La API key se teclea oculta (no queda en el historial ni en ningún archivo
del repositorio; se guarda en `~\.qiskit\qiskit-ibm.json`):

```powershell
.venv\Scripts\python.exe -c "from getpass import getpass; from qiskit_ibm_runtime import QiskitRuntimeService as S; S.save_account(channel='ibm_quantum_platform', token=getpass('API key: '), instance=input('Instancia (CRN o nombre): '), set_as_default=True, overwrite=True); print('Cuenta guardada')"
```

## 1. Plan (sin QPU)

```powershell
.venv\Scripts\python.exe src\pna\qpu_pna.py plan
```

Comprobar: 212 elementos, ~262 000 disparos, ≈ 94 s del Executor y ≥ 76 s del aprendizaje.

## 2. Enviar (QPU: pide «si» antes de CADA trabajo)

```powershell
$env:QPU_PERMITIDO="si"; $env:IBM_INSTANCE="<instancia>"; .venv\Scripts\python.exe src\pna\qpu_pna.py enviar
```

- Trabajo 1 (NoiseLearnerV3) → escribir `si`. El script espera su resultado (unos minutos en cola).
- Comprueba el modelo aprendido, calcula Õ (≈ 2 min de CPU) e imprime el plan del Trabajo 2.
- Trabajo 2 (Executor) → escribir `si`.
- Los IDs quedan en `resultados/pna/qpu/jobs_pna.json`. Si se corta, volver a lanzar la misma orden:
  reutiliza lo ya enviado.

## 3. Posprocesar (cuando el Executor esté DONE; no gasta QPU)

```powershell
$env:QPU_PERMITIDO="si"; $env:IBM_INSTANCE="<instancia>"; .venv\Scripts\python.exe src\pna\qpu_pna.py posprocesar
```

Guarda los datos en bruto y la curva sesgo–varianza (K' = 1, 10, 30, 100, 300; node/edge; con y sin
TREX) en `resultados/pna/qpu/`.

## 4. Al terminar

- Quitar el permiso en esa terminal: `Remove-Item Env:QPU_PERMITIDO`.
- Apuntar los IDs también en `results/jobs.json` de la raíz (regla del equipo; está fuera de las
  carpetas de B).
- Avisar a B para el análisis y la figura.

## Lo que NO está probado

Los modos `enviar` y `posprocesar` solo se han probado hasta donde se puede sin QPU (imports, guardia,
plan con FakeKingston, posprocesado de la curva en simulación). La lectura real de los resultados del
Executor y del aprendizaje sigue el mismo código que `qpu/ejecutar_qpu.py` de C, que ya funcionó en
hardware, pero aquí no está comprobada.
