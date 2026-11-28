# REVISAR · agente A

Registro de preguntas al vigilante (`CLAUDE.md`, sección 8). Cada entrada: hora · tarea ·
**PENDIENTE** o **RESPONDIDA** · la pregunta · las opciones · (cuando llegue) la respuesta y quién decidió.

## 28/11/2026 11:59 · A1 · **RESPONDIDA**

**Qué pasa.** El repositorio está en la rama `main` y la rama `agente-a-slc` no existe (ni local ni
en `origin`). A1 dice crearla con `git switch -c agente-a-slc`, pero el clasificador de permisos de
Claude Code ha **denegado** esa orden, y `CLAUDE.md` §7 dice no cambiar de rama por mi cuenta. Hay
además un cambio sin commitear fuera de `reto4/`: `../.vscode/settings.json`.

**Opciones.**
1. El vigilante crea la rama en una terminal (`git switch -c agente-a-slc`) y me avisa. Recomendada.
2. El vigilante da permiso explícito y lo reintento yo.

**Segunda duda (para los commits).** `git add -A` sin ruta, desde `reto4/`, añadiría también
`../.vscode/settings.json`, que está fuera de mis carpetas. Propongo usar
`git add -A -- agentes/A src/comun src/slc resultados/comun resultados/slc`. ¿De acuerdo?

**Nota.** Esta entrada no está commiteada: no puedo hacer commit en `main`.

**Respuesta (vigilante, 28/11/2026 ~12:05).**
1. «Te doy permiso para crear la rama.» → creada con `git switch -c agente-a-slc`.
2. «Sí, usa únicamente tus carpetas. A partir de ahora haz siempre git add solo de src/comun,
   src/slc, resultados/comun, resultados/slc y agentes/A. Nunca git add -A ni nada de fuera de
   reto4/ o de otros agentes. Antes de cada commit mira git status: si aparece algo fuera de tus
   rutas, no lo añadas; si algo parece una credencial (.env, qiskit-ibm.json, un token), para y
   pregunta. Lo que estaba fuera de reto4/ déjalo sin commitear.»

## 28/11/2026 ~12:10 · A1 · **RESPONDIDA**

**Qué pasa.** No existe `.venv`. Ejecuté `.\preparar_entorno.ps1` (CLAUDE.md §3) y falló en el primer
paso: no hay `py`, y `python` es solo el alias de la Microsoft Store («Python was not found»).
Lo que sí hay: `uv` (winget, `...\astral-sh.uv...\uv.exe`) con un único Python gestionado,
**CPython 3.15.2**. No hay Python 3.12, que es la versión con la que se probó `requirements.txt`.
No existe `..\.venv` en la raíz.

**Opciones.**
1. `uv venv --python 3.12 .venv` (uv **descarga** CPython 3.12) y después
   `uv pip install --python .venv\Scripts\python.exe -r requirements.txt`. Mantiene la versión
   probada. Necesita descargar Python 3.12 (unos 30 MB). Recomendada.
2. El vigilante instala Python 3.12 (python.org o winget) y yo vuelvo a ejecutar `preparar_entorno.ps1`.
3. Usar el 3.15.2 que ya existe: sin descarga, pero no está probado y es probable que algún paquete
   fijado (numpy 2.2.6, qiskit-aer 0.18.4) no tenga ruedas para 3.15.

**Respuesta (vigilante, ~12:15).** «Lo acabo de descargar.» Comprobado: `uv python list` muestra ahora
`cpython-3.12.16` en `%APPDATA%\uv\python`. Se sigue la opción 1 con ese Python (sin más descargas):
`uv venv --python 3.12 --seed .venv` y `pip install -r requirements.txt` dentro de `.venv`.
