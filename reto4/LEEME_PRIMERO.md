# LÉEME PRIMERO: cómo poner a Claude a trabajar en el reto 4

Esta carpeta hace que un agente de Claude Code trabaje, con una persona vigilando y contestando sus
preguntas, hasta la **hora límite** fijada en
`CLAUDE.md`, sección 0 (ahora: **sábado 28/11/2026, 17:00**; cierre desde las 16:30). Cambia esas
dos horas allí si lo lanzas en otro momento: es el único sitio donde están.
Monta y prueba en **simulador** el mejor pipeline de mitigación para «Noise Busters» y deja listo un
script para que tú lo lances en la QPU al terminar. El agente **no usa hardware real ni el grader**.

Tiempo de preparación: unos 20 minutos, más 10 minutos de prueba vigilada.

**Dos modos:**

- **Un solo agente** (un portátil): sigue esta guía tal cual.
- **Multiagente** (3–4 portátiles, un agente cada uno, con un repositorio de GitHub compartido):
  sigue los pasos 1–3 de esta guía en cada portátil y luego `GUIA_MULTIAGENTE.md`, que explica los
  papeles (A ruido + SLC, B PNA, C scripts de QPU, D líneas base opcional), las ramas y cómo
  sincronizar. Los prompts de los dos modos están en `PROMPT_BUCLE.md`.

## 1. Requisitos de tu PC (Windows)

1. **Python 3.12** desde python.org, marcando «Add python.exe to PATH». Comprobar en PowerShell:
   ```powershell
   py -3.12 --version
   ```
2. **Git para Windows** (trae Git Bash, que usa el agente). Comprobar:
   ```powershell
   git --version
   ```
   Si nunca has configurado git, pon tu nombre y tu correo (si no, los commits fallan):
   ```powershell
   git config --global user.name "Tu Nombre"
   ```
   ```powershell
   git config --global user.email "tu@correo"
   ```
3. **App de escritorio de Claude** con tu cuenta y la pestaña **Code**.

## 2. Preparar la carpeta

1. El kit está en la carpeta `reto4\` del repositorio del equipo
   ([`Rafx2223/Entangle_Qiskit_Fall_Fest_2026`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026)).
   Clona el repositorio (o haz `git pull`) **fuera de OneDrive**, porque la sincronización choca con
   el entorno virtual, y trabaja dentro de `reto4\`. Abre ahí la sesión de Claude Code, no en la raíz.
2. Abre PowerShell en esa carpeta e instala las dependencias (5–10 min; al final debe salir
   `ENTORNO OK`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\preparar_entorno.ps1
   ```
3. **Permisos sin preguntas.** Revisa `configuracion_claude\settings.json`. Permite, sin pedir
   confirmación, el Python del `.venv`, git local (sin push), editar solo esta carpeta y leer la
   documentación de Qiskit/IBM. Prohíbe `git push`, `rm -rf`, `cat`, `curl`/`wget` y leer
   `~\.qiskit` y `~\.ssh`. Si te parece bien, actívalo:
   ```powershell
   New-Item -ItemType Directory -Force .claude; Copy-Item configuracion_claude\settings.json .claude\settings.json
   ```
   **Importante:** estos permisos no son un sandbox. Permitir el Python del `.venv` permite ejecutar
   cualquier código Python, que podría leer o borrar archivos fuera de la carpeta. Por eso la
   protección de verdad es el punto 4.
4. **Cuenta de IBM**: mientras trabaja el agente no hace falta. Si no la tienes guardada en este
   PC, **no la guardes hasta que el agente haya terminado**: así es imposible gastar QPU por error.
   Si ya está guardada, usa para el agente otro PC o otro usuario de Windows sin ella.

## 3. Que el PC no se duerma

- Portátil enchufado. Configuración de Windows → Sistema → Energía → «Suspender cuando esté
  enchufado»: **Nunca**. Si vas a cerrar la tapa, pon «Al cerrar la tapa: no hacer nada».
- En la app de Claude, activa la opción de mantener el equipo despierto (*keep awake*) en los
  ajustes de la pestaña Code.
- Desactiva las actualizaciones automáticas con reinicio mientras trabaja (Windows Update → Pausar).

## 4. Lanzar y vigilar 10 minutos

1. En la app de Claude, pestaña Code, abre una sesión en la carpeta `reto4`. Modelo **Opus**,
   esfuerzo **high**. Modo de permisos: el normal; la lista de permitidos hace el resto.
2. Pega el prompt de `PROMPT_BUCLE.md`.
3. **Quédate mirando la primera vuelta** (T0 y T1). Si aparece alguna petición de permiso
   razonable (el Python del `.venv`, un `git commit`, leer un archivo de la carpeta), elige
   «permitir siempre». **No permitas** nada fuera de la carpeta, `git push` ni nada que hable de
   tokens o cuentas. Un permiso sin contestar deja el bucle parado hasta la hora límite: por eso
   hay que vigilar esta primera vuelta.
4. **No te vayas.** El agente tiene prohibido adivinar: ante cualquier duda escribe en el chat un
   mensaje que empieza por **`PREGUNTA:`** y **se para hasta que contestes**. Quédate cerca del
   portátil toda la sesión, mira el chat al menos cada 10–15 minutos y contesta claro y concreto
   (elige una de las opciones que te da o di exactamente qué hacer). Si la duda es de estrategia y
   no lo tienes claro, consúltalo con el coordinador antes de contestar. (El orden de tareas es
   T0 → T1 → T4 → T5 → T6 → T8 → T9; T2, T3 y T7 solo si sobra tiempo.)

Mientras tanto, el resto del equipo puede ir montando el pipeline de hardware en paralelo: el
agente no toca la QPU.

## 5. Al terminar (desde la hora límite)

1. Lee `INFORME.md` (estrategia recomendada y cifras), `REVISAR.md` (dudas) y
   `INSTRUCCIONES_QPU.md` (pasos para la QPU).
2. Guarda tu cuenta de IBM / la instancia del hackathon y sigue `INSTRUCCIONES_QPU.md`. El script
   `qpu/ejecutar_qpu.py` solo envía trabajos con `QPU_PERMITIDO=si` y tras pedirte confirmación.
   Primero lanza el aprendizaje de ruido y, justo después y en el mismo backend, el trabajo con
   el espejo y `circuit` para SLC y PNA.
3. Mira el espejo de SLC y el de PNA (deben salir ≈ 1). **Elige la estrategia según el espejo en
   la QPU**, no según el simulador, y envía su valor de `circuit` con `check_result`.

## Qué hay en la carpeta

| Archivo | Para qué |
|---|---|
| `CLAUDE.md` | Instrucciones y reglas del agente (las lee solo) |
| `TAREAS.md` | Lista de tareas T0–T9 (núcleo y secundarias) con su «hecho cuando» |
| `PROGRESO.md`, `REVISAR.md`, `INFORME.md` | Registro, dudas e informe final (los rellena el agente) |
| `PROMPT_BUCLE.md` | Lo que hay que pegar para lanzar el bucle (un agente o multiagente) |
| `GUIA_MULTIAGENTE.md` | Para las personas: papeles, ramas, sincronización y cierre en modo multiagente |
| `INTERFAZ.md` | Carpetas de cada agente, formato del modelo de ruido y contrato de los pipelines |
| `agentes/A…D/` | Tareas (`AGENTE.md`) y registros propios de cada agente en modo multiagente |
| `src/problema.py` | Circuitos y observable fijos del reto (no se tocan) |
| `src/guardia_qpu.py` | Bloquea el hardware real y el grader en los scripts del agente |
| `src/comprobar_entorno.py` | Prueba rápida del entorno |
| `material/` | Los dos cuadernos originales del reto |
| `configuracion_claude/settings.json` | Permisos propuestos (los activas tú) |
| `requirements.txt`, `preparar_entorno.ps1` | Dependencias e instalación |
