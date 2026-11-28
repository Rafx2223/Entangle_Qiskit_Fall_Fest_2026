# Lanzar PNA en ibm_kingston (la lanza una PERSONA)

## NUEVO (28/11 ~20:50) · TREX corregido y versión v2

**A. Recuperar TREX de la ejecución v1 (sin gastar QPU).** Había un fallo: los factores de TREX se
aplicaban a términos equivocados de Õ (ver `agentes/B/INFORME.md`). Ya está corregido en el pipeline.
Para recalcular con los datos ya medidos hace falta el mapa de medida del aprendizaje v1:

```powershell
$env:QPU_PERMITIDO="si"; $env:IBM_INSTANCE="<nombre real de la instancia>"; .venv\Scripts\python.exe src\pna\qpu_pna.py exportar_medida
```

(Solo lee el resultado del trabajo `dc5i605hdvas73br6vv0`; crea `resultados/pna/qpu/medida_dc5i605hdvas73br6vv0.json`.)
Después avisar a B, que ejecuta sin conexión `qpu_pna.py reposprocesar`.

**B. Segunda ejecución (v2), decidida por el vigilante (20:50): como el tutorial de IBM, adaptada.**
Aprendizaje 64 × 128 (tutorial); cadena nueva de menor error con la calibración del momento
(`qpu/elegir_qubits.py` de C); Õ con `max_err_terms` 10 000 y `max_obs_terms` 50 000 (más que el
tutorial porque nuestro ángulo π/4 > π/8 hace Õ más ancho), `search_step` 8 y 8 procesos (tutorial);
K = 30; 64 disparos por aleatorización (tutorial): base principal 2048, extras 32, sin mitigar 64; TREX ya
corregido. Plan: aprendizaje ≥ 153 s + Executor ≈ 119 s (≈ 272 s, cota inferior), 35 elementos,
333 824 disparos. La parte clásica tarda unos minutos (50 000 términos). IDs en
`resultados/pna/qpu/jobs_pna_v2.json` (no reutiliza los de v1).

```powershell
$env:PNA_VERSION="v2"; .venv\Scripts\python.exe src\pna\qpu_pna.py plan
```

```powershell
$env:PNA_VERSION="v2"; $env:QPU_PERMITIDO="si"; $env:IBM_INSTANCE="<nombre real de la instancia>"; .venv\Scripts\python.exe src\pna\qpu_pna.py enviar
```

```powershell
$env:PNA_VERSION="v2"; $env:QPU_PERMITIDO="si"; $env:IBM_INSTANCE="<nombre real de la instancia>"; .venv\Scripts\python.exe src\pna\qpu_pna.py posprocesar
```

(El modo `posprocesar` ya guarda también el mapa de medida.) Al terminar: `Remove-Item Env:QPU_PERMITIDO`
y `Remove-Item Env:PNA_VERSION`.

---

# Ejecución v1 (ya lanzada)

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
