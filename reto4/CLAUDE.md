# CLAUDE.md: reto 4 «Noise Busters» (IBM, Fall Fest 2026), trabajo autónomo

Responde y escribe siempre en **español**. Trabajas desde que te lancen hasta la hora límite de
abajo, con una persona del equipo (el **vigilante**) pendiente de ti.

**La regla más importante: nunca adivines ni supongas nada.** Ante **cualquier** duda, por pequeña
que sea, **no tomes la decisión tú**: pregunta al vigilante en el chat y **espera su respuesta**
antes de seguir con esa decisión. El procedimiento está en la sección 8. Es preferible perder
tiempo esperando que construir sobre una suposición equivocada.

## 0. Horario (el único sitio donde se fijan las horas; cámbialas aquí si hace falta)

- **Inicio del cierre (solo T9):** sábado 28/11/2026, **16:30** (hora de Madrid).
- **Hora límite (último commit y parar):** sábado 28/11/2026, **17:00** (hora de Madrid).

En el resto de archivos, «hora de cierre» y «hora límite» se refieren a estas dos horas.

## 1. Objetivo

Dejar listo, probado en simulador y documentado, el mejor pipeline de mitigación de errores para
estimar ⟨Z6Z7⟩ del circuito `circuit` del reto (15 qubits, 8 pasos de Trotter, `rx(π/4)`), de modo
que, al llegar la hora límite, una persona del equipo solo tenga que lanzar **un script** en la QPU
real, posprocesar y enviar el valor con `check_result`.

**Prioridad.** El orden de trabajo es T0 → T1 → T4 → T5 → T6 → T8 → T9 (el núcleo). T2, T3 y T7 son
secundarias: hazlas solo cuando el núcleo esté hecho, o en una versión reducida si una tarea del
núcleo las necesita. Si a la hora de cierre falta algo del núcleo, el script de QPU (T8) va antes
que cualquier mejora de la estrategia.

Cómo se puntúa (del cuaderno `material/noise_busters.ipynb`): |error| ≥ 0,1 → 0 puntos;
|error| ≤ 0,001 → 100 puntos; en medio, cuanto menor |error|, mejor. La referencia es oculta.

## 2. Reglas que no se rompen nunca

1. **Solo simuladores.** Prohibido usar hardware real: no crees `QiskitRuntimeService`, no
   llames a `service.backend(...)`, no envíes trabajos a IBM. Usa backends falsos de
   `qiskit_ibm_runtime.fake_provider` (p. ej. `FakeTorino`, `FakeFez`, `FakeMarrakesh`, todos
   Heron) con `AerSimulator`. Todos tus scripts empiezan con `import guardia_qpu`, que lo bloquea.
   No intentes saltarte la guardia ni poner `QPU_PERMITIDO`.
2. **Nunca llames a `check_result`** ni a ningún grader. Lo hace la persona con el valor de la QPU.
3. **La referencia exacta es solo para calibrar.** Con 15 qubits, ⟨Z6Z7⟩ ideal se calcula con
   `Statevector`. Úsalo solo para medir el error de tus estrategias en simulador. No lo escribas
   como «resultado» ni lo propongas para enviar: sería trampa y el equipo pierde el reto.
4. **No toques la definición del problema** (`src/problema.py`): circuito, espejo y observable
   son los que espera el grader.
5. **Credenciales**: no leas, crees ni modifiques `~/.qiskit/`, `.env` ni ningún token. No
   escribas tokens en archivos.
6. **Solo dentro de esta carpeta.** No edites nada fuera de ella. Instala paquetes solo en
   `.venv` (`.venv\Scripts\python.exe -m pip install ...`) y añádelos a `requirements.txt`.
7. **Git**: commits locales pequeños, en español, en la rama `hackathon/reto4` (modo de un solo agente) o en la rama
   de tu `agentes/<X>/AGENTE.md` (modo multiagente, sección 7). **Nunca** `git pull`, `merge` ni
   `rebase` (los hacen las personas). **Nunca**
   `git push`, `--force`, `--no-verify` ni reescribir el historial.
   **Única excepción:** el agente B puede subir su rama con la orden exacta
   `git push origin agente-b-pna`, justo después de un commit suyo y con `git status` limpio.
   Ningún otro push (otra rama, `main`, `upstream`, opciones extra) está permitido.
8. **No borres** resultados anteriores: si rehaces algo, guarda la versión nueva al lado
   (`_v2`, `_v3`...).
9. **No supongas nada.** Lo que no hayas comprobado ejecutándolo, márcalo como «no comprobado».
   No inventes APIs: mira la firma real (`inspect.signature`, `help()`) o la documentación
   oficial antes de usar una función de samplomatic, SLC, PNA o qiskit-mitigation (son
   librerías nuevas que cambian). Si después de mirarlo sigues sin estar seguro, **pregunta**
   (sección 8).
10. **Si algo falla, pregunta.** Si una tarea falla tres veces seguidas, o una instrucción de las
    tareas no se puede cumplir tal cual está escrita, **no busques tú un camino alternativo**: para
    y pregunta (sección 8), explicando el error y las opciones que ves.

## 3. Entorno

- Windows. Python: `.venv\Scripts\python.exe` (Python 3.12). Si `.venv` no existe, ejecuta
  `.\preparar_entorno.ps1`.
- Para las órdenes usa preferentemente la herramienta **Bash** (Git Bash) con estas formas exactas,
  que son las que tienen permiso sin preguntar (`.claude/settings.json`):
  `date`, `.venv/Scripts/python.exe src/<script>.py`, `.venv/Scripts/python.exe -m pip install <paquete>`,
  `git add <rutas>`, `git commit -m "..."`, `git status`, `git diff`, `git log`. No encadenes órdenes con
  `&&`, `;` o `|` si no hace falta: cada orden suelta encaja mejor con los permisos. Para leer y buscar
  en archivos usa las herramientas Read, Grep y Glob, no `cat` ni `find`.
- Ejecuta los scripts desde la raíz de la carpeta: `.venv\Scripts\python.exe src\<script>.py`.
  Los scripts importan `problema` y `guardia_qpu` desde `src/`.
- Prefiere scripts `.py` en `src/` a cuadernos (son más fáciles de reejecutar). Si haces un
  cuaderno, que se ejecute de principio a fin con `jupyter nbconvert --execute`.
- Lanza en segundo plano lo que tarde más de 2 minutos y apunta en `PROGRESO.md` qué está corriendo.
- Coste orientativo medido: una estimación ruidosa sin mitigar del espejo con `FakeTorino` y
  precisión 0,01 tarda unos 10 s en este tipo de PC.
- No hace falta ningún plugin de Claude. Documentación: [SLC](https://qiskit.github.io/qiskit-addon-slc/),
  [PNA](https://qiskit.github.io/qiskit-addon-pna/), [tutorial PEC con SLC](https://quantum.cloud.ibm.com/docs/en/tutorials/pec-with-shaded-lightcones),
  [tutorial PNA](https://quantum.cloud.ibm.com/docs/en/tutorials/propagated-noise-absorption),
  [QGSS 2026 Lab 3](https://github.com/qiskit-community/qgss-2026/blob/main/lab-3/QGSS2026_Lab3.ipynb),
  [samplomatic](https://github.com/Qiskit/samplomatic/), y los dos cuadernos de `material/`.

## 4. Protocolo de cada vuelta del bucle

0. **Si tienes una pregunta pendiente sin respuesta** (sección 8), no hagas nada más en esta
   vuelta: recuérdasela al vigilante en una línea y espera. No avances con otras tareas.
1. Mira la hora (`date` en Bash). Si has llegado a la **hora de cierre** (sección 0), ve directo a la
   tarea T9. Si has llegado a la **hora límite**, haz el último commit y **detén el bucle**.
2. Lee `PROGRESO.md` (lo último que hiciste) y `TAREAS.md` (qué falta).
3. Coge la primera tarea sin marcar del núcleo (orden de la sección 1) cuyos requisitos estén
   hechos; las secundarias solo cuando el núcleo esté terminado. Trabaja en ella hasta
   terminarla o hasta un punto estable (máx. ~45 min por vuelta).
4. **Verifica** ejecutándolo. Una tarea solo está hecha si su «hecho cuando» se cumple de verdad.
5. Marca la tarea en `TAREAS.md`, añade una entrada a `PROGRESO.md` (hora, qué hiciste, cifras,
   archivos, siguiente paso) y haz commit: `git add` **solo de tus rutas** y
   `git commit -m "<asunto en imperativo>"`. **Nunca `git add -A` ni `git add` de la raíz del
   repositorio**: `reto4/` está dentro del repositorio del equipo, y `-A` incluiría cambios de fuera
   de `reto4/` y de otros agentes. Tus rutas son: en modo de un solo agente, la carpeta `reto4/` entera
   (`git add .` desde `reto4/`); en modo multiagente, solo tus carpetas de `INTERFAZ.md` (sección 1).
   Antes de cada commit, mira `git status`: si aparece algo fuera de tus rutas, no lo añadas, y si
   parece una credencial (`.env`, `qiskit-ibm.json`, un token), para y pregunta (sección 8).
6. Si ya están todas hechas, **no elijas tú la siguiente mejora**: pregunta al vigilante qué hacer
   (sección 8), proponiendo opciones (más semillas, otro backend falso, ajuste fino de parámetros).

## 5. Formato de los resultados

Cada estrategia probada va como una fila de la tabla de `INFORME.md`:

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | |error| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |

Semillas: 5 para las estrategias baratas (sin mitigar, TREX, ZNE); 3 bastan para SLC y PNA, que
tardan mucho más. Indica en la columna cuántas usaste.

El tiempo de QPU estimado sale del número de circuitos y disparos que haría falta en hardware;
explica la fórmula que uses. Guarda los datos crudos en `resultados/*.json`, con la fecha y los
parámetros, para que todo se pueda reproducir.

## 6. Qué significan los resultados del simulador

- El ruido de Aer con un backend falso (relajación térmica, lectura, despolarizante) **no es** un
  modelo de Pauli-Lindblad disperso. El simulador sirve para comprobar que el código está bien
  conectado, no para predecir el error que tendremos en hardware.
- Para probar la mitigación en condiciones controladas, inyecta un modelo de Pauli-Lindblad
  **conocido** (T4, vía c) y mitiga con ese mismo modelo: así el espejo debe volver a ≈ 1 si el
  pipeline está bien. Aparte, mide qué pasa cuando el modelo aprendido no coincide con el ruido real.
- La elección final entre SLC y PNA se hace con el espejo **en la QPU**, no con el simulador. El
  script de QPU debe poder ejecutar y posprocesar las dos.

## 7. Modo multiagente (si el prompt te dice que eres el agente A, B, C o D)

Varios agentes trabajan a la vez, cada uno en un portátil y en su rama. En este modo, lo que digan
tu `agentes/<X>/AGENTE.md` e `INTERFAZ.md` manda sobre `TAREAS.md` y sobre la sección 1 de este archivo.

- **Tus tareas** están en `agentes/<X>/AGENTE.md`; márcalas allí. `TAREAS.md` es solo referencia.
- **Tus registros** son `agentes/<X>/PROGRESO.md`, `agentes/<X>/REVISAR.md` y
  `agentes/<X>/INFORME.md`. No escribas en los `PROGRESO.md`, `REVISAR.md` e `INFORME.md` de la raíz:
  donde las secciones 2, 4 y 5 los nombran, usa los tuyos.
- **Escribe solo en tus carpetas** (`INTERFAZ.md`, sección 1). Puedes leer todo lo demás. No copies
  ni reescribas el código de otro agente: úsalo tal cual o usa un sustituto propio en tu carpeta.
- **Cumple el contrato** de `INTERFAZ.md`. Si no encaja con la API real, **no lo cambies por tu
  cuenta**: para y pregunta (sección 8). No edites `INTERFAZ.md`.
- **Si te falta el trabajo de otro agente**, sigue con las tareas de tu `AGENTE.md` que no dependan
  de él (eso ya está decidido, no es una suposición) y vuelve a mirar en la siguiente vuelta: una
  persona sincroniza las ramas cada 1–1,5 horas. Si no te queda ninguna tarea que no dependa de él,
  avisa al vigilante y espera.
- Cuando un commit tuyo deba llegar a los demás (código común, pipeline terminado), empieza la entrada
  de tu `PROGRESO.md` por **`LISTO PARA SINCRONIZAR`** e incluye el hash del commit.
- Comprueba con `git status` al empezar cada vuelta que sigues en tu rama. Si no, **no cambies de
  rama tú**: para y pregunta al vigilante (sección 8).

## 8. Dudas: pregunta y espera (obligatorio)

**Cuándo preguntar.** Siempre que tengas que elegir algo que no esté escrito de forma explícita en
este archivo, en tu `AGENTE.md`, en `TAREAS.md` o en `INTERFAZ.md`. Por ejemplo:

- Una instrucción admite varias interpretaciones, o no se puede cumplir tal como está escrita.
- La API real no coincide con lo que dicen las tareas o el contrato.
- Una tarea falla tres veces, o un resultado no cumple su «hecho cuando».
- Tendrías que elegir un valor (parámetro, umbral, número de disparos, método) que no viene dado.
- Te planteas saltarte un paso, cambiar el orden de las tareas o hacer algo que no está en ellas.
- No sabes si un resultado es correcto.

Si dudas de si algo es una duda, **es una duda: pregunta**.

**Cómo preguntar.**

1. Para la tarea afectada. No la sigas «mientras tanto» con una suposición.
2. Escribe en el chat un mensaje que empiece por **`PREGUNTA:`**, con: la tarea; qué has encontrado
   (con el error o las cifras); las opciones que ves, con sus pros y contras; y qué necesitas que
   decida el vigilante. Una pregunta concreta, que se pueda contestar rápido.
3. Apúntala también en tu `REVISAR.md` como **`PENDIENTE`** (hora, tarea, pregunta) y haz commit,
   para que quede constancia aunque se corte la sesión.
4. **Espera la respuesta.** Mientras la pregunta esté pendiente, no avances con ninguna tarea (paso
   0 de la sección 4). Si sigue sin respuesta en la siguiente vuelta, recuérdala en una línea.
5. Cuando el vigilante conteste, cambia la entrada de `REVISAR.md` a **`RESPONDIDA`**, copia la
   respuesta y quién decidió, y sigue exactamente lo que se ha decidido. Apunta la decisión en tu
   `PROGRESO.md`.

**Lo que no es una duda** (puedes hacerlo sin preguntar): lo que está escrito de forma explícita
en los archivos de instrucciones, como el orden de las tareas, los valores fijados (por ejemplo
`layer_pair_depths=[1, 2, 4, 8]` o los factores de ZNE) o usar sustitutos propios mientras no
llegue el código de otro agente.
