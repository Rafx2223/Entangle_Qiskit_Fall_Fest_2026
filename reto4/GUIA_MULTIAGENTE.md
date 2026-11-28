# GUÍA MULTIAGENTE: varios portátiles con un agente cada uno

Esta guía es para las **personas**. Los agentes leen `CLAUDE.md`, `INTERFAZ.md` y su
`agentes/<X>/AGENTE.md`.

## 1. Quién hace qué

| Portátil | Agente | Rama | Qué produce |
|---|---|---|---|
| 1 | A · ruido + SLC | `agente-a-slc` | Código común, modelo de ruido, pipeline SLC |
| 2 | B · PNA | `agente-b-pna` | Pipeline PNA |
| 3 | C · QPU | `agente-c-qpu` | `qpu/ejecutar_qpu.py`, `qpu/posprocesar.py`, `INSTRUCCIONES_QPU.md` |
| 4 (opcional) | D · líneas base | `agente-d-base` | Línea base, TREX, ZNE: el plan B |

Tres agentes (A, B, C) es lo recomendable: más añade coordinación sin mucha ganancia. Además hace
falta:

- **Un vigilante por portátil**: lanza el agente, contesta los permisos, **contesta sus preguntas**
  y hace los `push` y `merge` de su portátil. Los agentes tienen prohibido adivinar: ante cualquier
  duda escriben `PREGUNTA:` en el chat y **se paran hasta que el vigilante responde**
  (`CLAUDE.md`, sección 8). Por eso el vigilante tiene que estar junto a su portátil toda la
  sesión y mirar el chat al menos cada 10–15 minutos: cada pregunta sin contestar es tiempo de
  agente perdido. Las dudas de estrategia (qué método, qué parámetros, cambios en
  `INTERFAZ.md`) se consultan con el coordinador antes de contestar.
- **Un integrador** (puede ser uno de los vigilantes): junta las ramas en `main`.
- **Un único responsable de la QPU**: solo él envía trabajos reales, con los scripts de C.

Cada agente gasta el uso de la cuenta de Claude de su portátil, y una sesión larga de Opus en
esfuerzo alto lo gasta rápido.

## 2. Preparación (una vez)

**Nuestro repositorio:** el fork del equipo,
[`Rafx2223/Entangle_Qiskit_Fall_Fest_2026`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026).
El kit está en la carpeta **`reto4/`** y la rama de integración es **`main`**.

- El fork es **público** (GitHub no deja hacer privado un fork de un repositorio público). Nunca
  subáis tokens, `.env` ni `qiskit-ibm.json`, y tened en cuenta que otros equipos pueden verlo.
- Nunca hagáis push a `upstream` (el repositorio oficial): la entrega final es un Pull Request
  desde `submissions/<equipo>/`, como dice el `CLAUDE.md` de la raíz.

1. En cada portátil: clonar el repositorio fuera de OneDrive, o actualizarlo si ya lo tenéis:
   ```powershell
   git clone https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026.git
   cd Entangle_Qiskit_Fall_Fest_2026
   git switch main
   git pull
   ```
2. Crear la rama del agente **desde `main`**:
   ```powershell
   git switch -c agente-a-slc
   ```
   (`agente-b-pna`, `agente-c-qpu` o `agente-d-base` según el portátil.)
3. Entrar en `reto4\` y seguir los pasos 1–3 de `LEEME_PRIMERO.md` (Python, Git,
   `preparar_entorno.ps1`, permisos). El `.venv` y `.claude\settings.json` del kit se crean
   **dentro de `reto4\`**.
4. **Abrir la sesión de Claude Code en la carpeta `reto4\`**, no en la raíz del repositorio: las
   rutas y los permisos del kit son relativos a `reto4\`. Claude Code también lee el `CLAUDE.md` de
   la raíz (reglas generales del equipo); es compatible con el del kit. Una excepción: la skill
   `qpu-run` de la raíz pide transpilar con `optimization_level=3`. El kit usa el nivel 3 solo para
   elegir los qubits y luego el nivel 0 sobre esa disposición, para no romper las capas de CZ que
   necesitan el aprendizaje de ruido, SLC y PNA. Es a propósito.

**Sistema operativo:** el kit está hecho para **Windows** (`.venv\Scripts\python.exe`,
PowerShell). Los portátiles con macOS o Linux tienen que usar `.venv/bin/python` y `bash`, y
adaptar `preparar_entorno.ps1`, las órdenes de `CLAUDE.md` (sección 3) y `settings.json`. Si podéis,
usad portátiles con Windows para los agentes.
3. **Ningún portátil con agente puede tener la cuenta de IBM guardada.** Los permisos no son un
   sandbox: es la única protección de verdad.
4. Comprobar que las horas de `CLAUDE.md`, sección 0, valen para todos.

## 3. Lanzamiento

Lanzad los agentes a la vez, cada uno con su prompt de `PROMPT_BUCLE.md` (modo multiagente). B y C
empiezan con trabajo que no depende de A (B2, C2–C3 con sustitutos). Vigilad la primera vuelta de
cada uno como dice `LEEME_PRIMERO.md`, y quedaos con ellos el resto de la sesión para contestar sus
preguntas. Cada respuesta queda registrada en el `REVISAR.md` del agente como `RESPONDIDA`.

## 4. Sincronización

Los agentes **no pueden** hacer `push` ni `pull`: lo hacéis vosotros. Hacedlo siempre **justo después
de un commit del agente**, con `git status` limpio, para no mezclaros con un cambio a medias.
Excepción: el agente B puede subir él mismo su rama (`git push origin agente-b-pna`, regla 7 de
`CLAUDE.md`); el `pull` y los `merge` siguen siendo cosa vuestra.

**La primera sincronización es la importante.** En cuanto el `agentes/A/PROGRESO.md` de A tenga una
entrada `LISTO PARA SINCRONIZAR` (el código común, A2), hay que llevarla a B y C enseguida.

Pasos (cada 1–1,5 h, y siempre que aparezca un `LISTO PARA SINCRONIZAR`):

1. **Cada vigilante** sube su rama:
   ```powershell
   git push origin agente-a-slc
   ```
2. **El integrador** junta las ramas en `main`:
   ```powershell
   git switch main
   git pull
   git merge --no-ff origin/agente-a-slc
   git merge --no-ff origin/agente-b-pna
   git merge --no-ff origin/agente-c-qpu
   git push origin main
   ```
3. **Los vigilantes de B y C** (y D) traen `main` a su rama, con el agente recién commiteado:
   ```powershell
   git fetch origin
   git merge origin/main
   ```

Como cada agente escribe en carpetas distintas (`INTERFAZ.md`, sección 1), no debería haber
conflictos. Si aparece uno en una carpeta que no es del agente de ese portátil, quedaos con la
versión de su dueño. Si un agente ha escrito fuera de sus carpetas, deshaced ese cambio y apuntadlo.

## 5. Cambios en la interfaz

`INTERFAZ.md` solo lo editan personas. Si un agente propone un cambio en su `REVISAR.md` (por
ejemplo, una firma de función que no encaja con la API real), el integrador decide, edita
`INTERFAZ.md` en `main` y lo sincroniza a todos.

## 6. Cierre (desde la hora de cierre de `CLAUDE.md`)

1. Última sincronización de todas las ramas en `main`.
2. Comprobar que `qpu/ejecutar_qpu.py` de C usa los pipelines de verdad de A y B (no los
   sustitutos) y que su prueba con `FakeTorino` pasa en `main`.
3. El integrador escribe el `INFORME.md` de la raíz juntando los `agentes/*/INFORME.md`.
4. El responsable de la QPU sigue `INSTRUCCIONES_QPU.md`: aprendizaje de ruido, justo después el
   trabajo con SLC y PNA, mirar el espejo de cada uno, **elegir la estrategia según el espejo en la
   QPU** y enviar el valor de `circuit` con `check_result`.
5. Guardad en el repositorio `reto4/qpu/jobs.json` y los resultados, y copiad cada trabajo también
   a `results/jobs.json` de la raíz, como piden las reglas del equipo: los jueces pedirán
   reproducirlo.
6. Para la entrega, copiad lo necesario a `submissions/<equipo>/`. Las bases permiten usar
   herramientas de IA siempre que el README lo diga: incluid la sección «AI tools used» explicando
   el uso de los agentes de Claude.
