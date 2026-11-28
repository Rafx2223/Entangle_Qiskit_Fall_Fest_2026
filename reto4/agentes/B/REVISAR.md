# REVISAR · agente B

Registro de preguntas al vigilante (`CLAUDE.md`, sección 8). Cada entrada: hora · tarea ·
**PENDIENTE** o **RESPONDIDA** · la pregunta · las opciones · (cuando llegue) la respuesta y quién decidió.

## 12:46 · B3 (bloqueada) · RESPONDIDA (12:48, el vigilante)
- El vigilante pide en el chat: «Vuelve a hacer pull, lee AGENTE.md de nuevo y commit».
- Conflicto: CLAUDE.md regla 7 y el prompt del bucle dicen «nunca `git pull`, `merge` ni `rebase`
  (los hacen las personas)».
- Situación vista con `git log --all` y `git branch -a -vv`: `origin/main` tiene un commit nuevo
  (`e006fc7`, solo cambia `CLAUDE.md` —`git add` de rutas propias— y `PROGRESO.md` de la raíz). No hay
  ninguna rama de A en `origin` ni `src/comun/` en ningún commit, así que un pull **no** traería el
  código de A. No existe `origin/agente-b-pna` (nunca se ha subido la rama).
- Releído `agentes/B/AGENTE.md`: sin cambios (B1, B2 hechas; B3 espera a `src/comun/`).
- Opciones: (a) lo hace una persona (`git merge origin/main` en `agente-b-pna`) y yo sigo;
  (b) autorizas expresamente que lo haga yo, diciendo la orden exacta (p. ej.
  `git pull origin main`); (c) no hace falta ahora, porque no trae `src/comun/`.
- Segunda duda: `git status` nunca está limpio del todo porque `.claude/` (fuera de mis rutas) está
  sin seguimiento. ¿Cuento como «limpio» que solo quede `.claude/` sin seguimiento, para poder hacer
  `git push origin agente-b-pna`?
- **Respuesta del vigilante (12:48):** «sube la rama de b, donde podrás seguir trabajando con
  libertad de push». Decisión: subir `agente-b-pna` con `git push origin agente-b-pna` (con solo
  `.claude/` sin seguimiento) y seguir subiéndola tras cada commit mío. Sobre el pull no hay
  autorización expresa: no hago pull (regla 7).

## 13:18 · B3/B4 (bloqueadas) · RESPONDIDA (13:41, el vigilante)
- Desde las 11:03 (más de 2 h) no llega `src/comun/` de A a ninguna rama, local ni `origin`. Quedan
  unas 3 h 10 min hasta la hora de cierre (16:30).
- B4 va después de B3 y AGENTE.md dice «avisa y espera»; adelantar trabajo cambiaría el orden, así
  que pregunto.
- Opciones:
  (a) seguir esperando a A sin hacer nada;
  (b) adelantar B4 sin A: barridos de `max_err_terms`/`max_obs_terms` (1 000; 10 000; 50 000) y
      `search_step`, con tiempos de CPU, sobre el circuito no encajonado de B2 escalado a los
      15 qubits y 8 pasos reales con el modelo sintético de B2 (ruta del quickstart, sin `encajonar`);
      luego se repetiría lo esencial con el modelo de A;
  (c) adelantar la parte de B3 que no depende de A: leer la API real de `QuantumProgram`/
      samplomatic y dejar escrito `src/pna/pipeline.py` (`preparar_items`, `posprocesar`), sin poder
      probarlo hasta que llegue `encajonar`.
- **Respuesta (13:41, el vigilante):** «a) esperar». No adelanto B4 ni B3; espero a `src/comun/`.

## 13:27 · Documento LaTeX de B2 · RESPONDIDA a medias (13:41, el vigilante)
- El vigilante pide guardar su LaTeX en `agentes/B/pna_tex` con su versión compilada, pasarla por el
  chat y subirla. Guardado en `agentes/B/pna_tex/pna_b2.tex` (cifras comprobadas contra
  `resultados/pna/b2_pna_pequeno.json`: ‖O'‖₁² = 1,114² ≈ 1,24 y 1,298² ≈ 1,69).
- No se puede compilar: en este PC no hay ningún LaTeX (`pdflatex`, `lualatex`, `xelatex`,
  `latexmk`, `tectonic` ni `kpsewhich` en el PATH, ni MiKTeX/TeX Live en las rutas habituales).
  Instalarlo queda fuera de lo permitido (regla 6: solo paquetes de pip en `.venv`; descargar
  ejecutables requiere permiso).
- Opciones: (a) lo compila una persona (Overleaf o su PC; necesita `quantikz` reciente para
  `quantikz2`) y deja el PDF en `agentes/B/pna_tex/`; (b) autorizas instalar un compilador, diciendo
  cuál y dónde (p. ej. MiKTeX o `tectonic`); (c) se queda solo el `.tex`.
- **Respuesta (13:41, el vigilante):** «b, aunque de momento priorizamos el reto sobre el resto de
  cosas; lo harás solo cuando estés en espera». Falta decir qué compilador, dónde y autorizar la
  descarga concreta: nueva pregunta abajo.

## 13:32 · B3 · ampliación del contrato · RESPONDIDA (13:41, integrador vía el vigilante)
- Recibido del integrador: `preparar_items` recibe en `**opciones` `boxed_espejo=`,
  `boxed_espejo_corto=` (4+4 pasos, ideal 1), `layout=` y `observable=` (virtual); añadir el espejo
  corto como elemento.
- Dudas: (1) ¿el espejo corto va, como espejo y `circuit`, en versión mitigada y sin mitigar, y
  `posprocesar` devuelve una clave más `"espejo_corto": {"valor", "error"}`? (2) ¿Los tres circuitos
  (`boxed_circuit`, `boxed_espejo`, `boxed_espejo_corto`) se miden con el mismo `observable_isa`
  (Z6Z7 en el mismo layout)? (3) ¿Las cuatro opciones son obligatorias o pueden faltar (p. ej.
  `boxed_espejo_corto=None` → no se añade)?
- **Respuesta (13:41, integrador vía el vigilante):**
  1. Sí: el espejo corto va igual que espejo y `circuit`, mitigado y sin mitigar. `posprocesar`
     devuelve una clave más, `"espejo_corto": {"valor", "error"}`, con las mismas variantes.
  2. Sí: los tres se miden con Z6Z7 en el mismo `observable_isa` (mismo layout de `src/comun`).
     Comprobarlo: si la disposición final de algún circuito no coincide con `layout`, lanzar un
     error claro (no corregirlo) y preguntar.
  3. `layout=` y `observable=` obligatorios (si faltan, error claro). `boxed_espejo=` y
     `boxed_espejo_corto=` opcionales: si son `None`, no se añade el elemento, los metadatos lo
     indican y `posprocesar` devuelve esa clave con valor `None`.

## 13:43 · Compilar el LaTeX de B2 (solo en espera) · RESPONDIDA (13:44, el vigilante: «Sí, descárgalo»), bloqueada por permisos
- Falta elegir compilador, dónde instalarlo y autorizar la descarga concreta.
- Propuesta: `tectonic` 0.17.0 (publicado el 27/07/2026), un solo ejecutable, sin instalador ni
  cambios en el sistema. Archivo `tectonic-0.17.0-x86_64-pc-windows-msvc.zip`, 21 060 223 bytes
  (≈ 21 MB), de las releases oficiales de GitHub (`tectonic-typesetting/tectonic`). Se descomprime en
  la carpeta temporal de esta sesión (fuera del repositorio, nada que commitear). Al compilar la
  primera vez, tectonic descarga de su servidor los paquetes de TeX que use el documento (tamaño no
  comprobado, decenas de MB). No comprobado que su colección traiga `quantikz` con la biblioteca
  `quantikz2`; si no la trae, lo diré y no la parchearé.
- Alternativa: MiKTeX (instalador del sistema, fuera de esta carpeta, cientos de MB).
- Necesito: «sí» a descargar ese zip (y los paquetes que pida tectonic), o la alternativa que prefieras.
- **Respuesta (13:44, el vigilante):** «Sí, descárgalo». Pero el sistema de permisos de Claude Code
  denegó las dos órdenes `curl` de descarga (en un solo paso y en una orden suelta). No lo intento por
  otra vía. Para seguir: o la persona descarga y descomprime el zip en
  `C:\Users\danfe\AppData\Local\Temp\claude\54d65dbba2ce5eb2\0c62c3f3-1431-4bff-a214-7388b6b5e4e5\scratchpad\tectonic_dl\`,
  o permite esa orden `curl`, o lo compila en Overleaf.
- 13:46: el vigilante descargó y descomprimió `tectonic.exe` en esa carpeta.

## 13:48 · Compilar el LaTeX de B2 · RESPONDIDA (14:36, el vigilante: «c»), bloqueada por permisos
- `tectonic -X compile` falla en la línea 9: `I did not find the tikz library 'quantikz2'`. La
  colección de tectonic es de TeX Live 2022 (LaTeX2e 2021-11-15) y trae un `quantikz` sin `quantikz2`.
  No queda ningún archivo nuevo en el repositorio.
- Opciones: (a) compilarlo en Overleaf (TeX Live reciente, trae `quantikz2`); (b) autorizar que, en
  una copia `pna_b2_tl2022.tex` (el original no se toca), cambie `\usetikzlibrary{quantikz2}` por
  `\usetikzlibrary{quantikz}` y ajuste lo que haga falta (los comandos usados, `\gate`, `\ctrl`,
  `\control`, `\meter`, `\qw`, `\gategroup`, `\qwbundle`, `\lstick`, existen en la versión antigua;
  el aspecto puede cambiar un poco); (c) autorizar descargar de CTAN los archivos de `quantikz`
  reciente y dejarlos junto al `.tex` en `agentes/B/pna_tex/`.
- **Respuesta (14:36, el vigilante):** «c». El sistema de permisos denegó el `curl` a
  `https://mirrors.ctan.org/graphics/pgf/contrib/quantikz.zip`. Para seguir, la persona descarga y
  descomprime ese zip en
  `C:\Users\danfe\AppData\Local\Temp\claude\54d65dbba2ce5eb2\0c62c3f3-1431-4bff-a214-7388b6b5e4e5\scratchpad\quantikz_dl\`
  y avisa; entonces copio `tikzlibraryquantikz2.code.tex` junto al `.tex` y compilo.
- 14:40: el vigilante lo descomprimió. Copiada `tikzlibraryquantikz2.code.tex` (quantikz 1.0.1,
  CC-BY 4.0, de Alastair Kay) a `agentes/B/pna_tex/`; compilado con tectonic → `pna_b2.pdf`
  (3 páginas, 59 KB). Figuras, tabla y gráfica salen bien.

## 14:42 · PDF de B2: comillas del subtítulo · RESPONDIDA (14:44, el vigilante)
- En el subtítulo, «Noise Busters» · sale como «ńNoise Bustersż ů»: tectonic usa XeTeX y el
  `\usepackage[T1]{fontenc}` del documento hace que «, » y · tomen glifos equivocados (los acentos y
  la ñ salen bien). Con pdflatex (p. ej. Overleaf) no pasaría.
- Opciones: (a) dejarlo así; (b) en una copia `pna_b2_xe.tex` (el original no se toca), quitar
  `inputenc` y `fontenc` (innecesarios en XeTeX) y recompilar; (c) cambiar en el original esas dos
  líneas.
- **Respuesta (14:44, el vigilante):** «déjalo así, pero tenlo en cuenta para el futuro». El PDF se
  queda como está. En próximos documentos que se compilen con tectonic/XeTeX, no usar
  `\usepackage[T1]{fontenc}` ni `inputenc`.

## 14:58 · B3 · traer el código de A a mi rama · RESPONDIDA (15:02, el vigilante hizo merge de main)
- A petición del vigilante («comprueba que el agente A ha subido algunos resultados») hice
  `git fetch origin` (solo actualiza las refs remotas). `origin/agente-a-slc` tiene `src/comun/`
  (`preparacion.py`, `modelo_ruido_io.py`, `modelo_ruido.py`, `referencia.py`) y
  `resultados/comun/modelo_ruido_FakeTorino.json`, marcados `LISTO PARA SINCRONIZAR` (A2 `fb22d4c`,
  A3 `271f71a`; último `99ea1b4`). También `src/slc/pipeline.py` y resultados de SLC.
- Mi rama no los tiene, y la regla 7 me prohíbe `merge`/`pull`.
- Opciones: (a) una persona hace el merge en `agente-b-pna`; (b) autorizas que yo haga
  `git merge --no-edit origin/agente-a-slc` (trae también `src/slc/`, `resultados/slc/` y `agentes/A/`
  de A, que solo leería); (c) autorizas que yo traiga solo las carpetas comunes con
  `git checkout origin/agente-a-slc -- src/comun resultados/comun` (solo lo que necesito para B3; son
  carpetas de A, así que es escribir fuera de las mías).
- **Respuesta (15:00, el vigilante):** «Van a fusionar A en main ya». Sigue abierto quién trae `main`
  a `agente-b-pna`: (a) una persona hace el merge en mi rama; (b) me autorizas
  `git merge --no-edit origin/main` cuando `origin/main` tenga `src/comun/`. Espero.
- 15:02: el vigilante trajo `main` a mi rama (merge `6b6423d`). RESPONDIDA.

## 15:05 · B3 · valores para la prueba del espejo corto · RESPONDIDA (15:18, el vigilante)
- Parte clásica del espejo corto (`src/pna/b3_clasico.py`, max_err = max_obs = 1000,
  `inject_noise_before=False`): 1000 términos, ‖O'‖₁ = 1,442, 18 s. Término mayor Z6Z7 con
  coeficiente 1,1667 (el resto ≤ 0,015). Bases de medida según cuántos términos mayores se miden:
  1 → 1 base (‖·‖₁ 1,167); 10 → 6 bases (1,235); 30 → 16 (1,269); 100 → 35 (1,311).
- Un solo elemento samplex admite todas las bases (eje de bases en `basis_changes`), así que PNA
  sigue siendo 2 elementos por circuito (mitigado con K bases y sin mitigar en Z).
- Hay que fijar: (1) max_err_terms / max_obs_terms; (2) K = nº de términos medidos; (3)
  aleatorizaciones × disparos por base. Coste de simulación MPS ≈ 0,1–0,12 s por disparo (A).
- Propuesta: (1) 1000 / 1000; (2) K = 10 (6 bases); (3) 512 × 1 por base (≈ 3 000 disparos,
  ~6 min) y sin mitigar 512 × 1 en Z. Alternativa más barata: K = 1 (solo reescala Z6Z7).
- **Respuesta (15:18, el vigilante):** (1) max_err = max_obs = 1000; apuntar el tiempo de la
  propagación; si sobra tiempo, B4 compara con 10 000. (2) Medir en la base Z TODOS los términos
  diagonales en Z de Õ. Informar de la fracción de ‖Õ‖₁ diagonal en Z y del peso de los términos con
  X/Y entre los 10 mayores; si estos suman > 5 % de ‖Õ‖₁, añadir K = 10 con sus bases extra; si no,
  solo base Z. (3) Base Z 2048 × 1; cada base extra 512 × 1. (4) Sin mitigar: de los mismos disparos
  de la base Z solo si el contrato y el script de C lo permiten limpiamente; si cambia la forma de
  los elementos del contrato v2, no cambiarlo: elemento sin mitigar de 512 × 1 en Z y apuntarlo.
  (5) Primero el espejo corto y luego `circuit`, Aer MPS sin truncamiento.
- Decisión sobre (4): el contrato v2 dice «cada circuito incluido lleva dos elementos: mitigado y
  sin mitigar», así que uso un elemento sin mitigar aparte de 512 × 1 en Z.

## 15:40 · B3 y B4 hechas, B5 a las 16:30 · RESPONDIDA (15:43, el vigilante)
- No queda tarea hasta la hora de cierre (CLAUDE.md §4.6: no elijo yo la siguiente mejora).
- Opciones (tiempos medidos en B3):
  (a) 2 semillas más de `circuit` (~11 min cada una, en paralelo) para ver si el 2,0 σ es estadístico;
  (b) `circuit` con K = 10 (bases extra 512 × 1) para medir el sesgo de no medir los términos X/Y
      (14 % de ‖Õ‖₁) — cambia el pipeline (más de 2 elementos o bases en el mismo elemento);
  (c) 2 semillas más del espejo corto (~1 min cada una);
  (d) PNA del espejo completo (no lo pide el contrato para decidir; ~20+ min);
  (e) compilar otra cosa de LaTeX / nada y esperar a B5.
- Recomendación: (a) + (c), que no tocan el pipeline.
- **Respuesta (15:43, el vigilante):** (0) LISTO PARA SINCRONIZAR con `pipeline.py` y push, si no
  estaba (ya estaba: entrada de 15:34, commit `a6d92ed`, subido en `0dfa93b`). (1) (c) 2 semillas más
  del espejo corto. (2) (a) 2 semillas más de `circuit` en paralelo. (3) Con 3 semillas: media, barra
  combinada, dispersión entre semillas y σ de `circuit` respecto al exacto; si sigue a ~2 σ, explicar
  como causa probable los términos X/Y no medidos (con su peso) y recomendar la corrección, sin cambiar
  el pipeline. (4) Ni (b) ni (d). (5) Push antes de las 16:30 y a las 16:30, B5.

## 20:43 · ¿Lanzar PNA v2 en QPU o quedarse con v1? · RESPONDIDA (20:50, el vigilante: v2 con todo lo del tutorial, adaptado; tener en cuenta el ángulo)
- Con TREX corregido, la mejor variante de v1 según el espejo corto sigue siendo node sin TREX
  (espejo 1,0045 ± 0,0053; `circuit` 0,7145 ± 0,0074). v2 (≈ 225 s de QPU) daría una segunda medida
  independiente (más aprendizaje, cadena nueva, K = 30), útil para reproducibilidad y promedio, pero no
  espero un salto grande.
- Opciones: (a) quedarse con v1; (b) lanzar v2 (lo lanza la persona; `LANZAR_PNA.md`).

## 20:12 · Tareas B1–B6 hechas: ¿qué hago ahora? · RESPONDIDA (20:14: «a»; jobs.json lo commiteó la persona)
- Todas las tareas de `AGENTE.md` están marcadas. Cierre y hora límite: domingo 29/11, 9:00 y 9:30.
- `results/jobs.json` (raíz, fuera de mis carpetas) está modificado sin commit: supongo que es vuestro
  registro de los IDs de PNA. ¿Lo commiteo yo? Mientras no, no puedo hacer push.
- Opciones (CLAUDE.md §4.6, propongo y no elijo): (a) figura de la curva sesgo–varianza en hardware
  (`resultados/pna/figuras/`) y añadirla al LaTeX; (b) investigar en local por qué TREX sobrecorrige
  (sin QPU, con los datos en bruto ya guardados); (c) nada más hasta el cierre.
- Recomendación: (a) y luego (b).
- **Respuesta (20:14, el vigilante):** «a». Hecho. Sigue sin respuesta lo de `results/jobs.json`.

## 19:26 · B6 · ejecución en hardware: quién la lanza y cómo · RESPONDIDA (19:32, lo lanza la persona)
- La ejecución única está preparada y probada en local (INFORME, «Ejecución única propuesta»).
- `CLAUDE.md` tiene, sin commit y no hecho por mí, la regla 1 («Solo simuladores») borrada. Siguen en pie
  la regla 5 (no leer/crear `.env`, `~/.qiskit` ni tokens) y el `CLAUDE.md` del equipo (preguntar siempre
  antes de enviar a hardware, con `qpu-run`). `guardia_qpu` sigue bloqueando.
- Preguntas: (1) ¿El borrado de la regla 1 es vuestro y debo commitearlo? Mientras esté sin commit no
  puedo hacer push. (2) ¿Quién lanza? (a) C con `qpu/ejecutar_qpu.py` (hay que adaptarlo a
  `indices_mitigado` y a las opciones K/variantes_K), o (b) yo: la cuenta tiene que estar ya guardada por
  vosotros con `QiskitRuntimeService.save_account` (yo no toco credenciales), activar `QPU_PERMITIDO`
  lo decidís vosotros, y antes de enviar os enseño el resumen de `qpu-run` (backend, circuitos,
  disparos, mitigación, segundos de QPU) y espero un «sí» explícito.
- **Respuesta a (1) (19:28, el vigilante):** «Sí, es nuestro» → commiteo el borrado de la regla 1.
  Sigue abierta la (2): quién lanza y cómo.
- **Respuesta a (2) (19:32, el vigilante):** lo lanza él; yo preparo el setup de la cuenta y el script.
  Decisiones tomadas en el script (las recomendadas, que el vigilante no cambió): layout del modelo de
  Kingston, 16 disparos por aleatorización, 4096/39/32 aleatorizaciones. El registro en
  `results/jobs.json` de la raíz lo hace la persona (fuera de mis carpetas).

## 19:10 · B6 · cómo seguir · RESPONDIDA (19:15: preparar la ejecución única en hardware)
- Hecho: pipeline con K, análisis del sesgo y `circuit` con 10 000 términos y K = 10 (0,7274 ± 0,0212).
  Falta la validación del punto 3 con el modelo real (Kingston), que `simulador_con_modelo` no admite;
  sin ella, B6 no lleva LISTO PARA SINCRONIZAR.
- Opciones: (a) simulador propio en `src/pna/` (PauliLindbladError de 14 qubits por capa) y validar
  Kingston con K = 10 y 30, luego Fez; (b) cerrar B6 sin esa validación, con la recomendación de no
  lanzar PNA en hardware; (c) preparar y probar en local la «prueba atrevida» (K = 1000, todo Õ con
  1000 términos, reparto de disparos por peso) para que C la lance.
- Recomendación: (b) (o (a) si se quiere la validación formal).

## 18:11 · B6 · ¿simular `circuit` con max_obs = 10 000 y K = 30? · RESPONDIDA (18:14, el vigilante: K = 10, «venga lánzalo»)
- Tras el análisis en FakeTorino (INFORME, «B6 · ¿De dónde sale el sesgo?»): la causa probable es la
  truncación de Õ (`max_obs_terms`) + X/Y sin medir. Confirmarlo: simular `circuit` (semilla 1234) con
  `max_err_terms` = `max_obs_terms` = 10 000 y K = 30 (~16 bases, ~13 000 disparos, ~1 h de MPS).
- Opciones: (a) sí, lanzarlo; (b) no, basta con el análisis clásico.
- Sigue abierto también quién commitea `CLAUDE.md` (bloquea el push). → RESPONDIDA (18:52, el
  vigilante: «Sí, commitéalo»): commit `7611493`.

## 17:55 · B6 · `simulador_con_modelo` no admite los modelos reales · RESPONDIDA (18:00, el vigilante)
- **Respuesta:** «Vamos a volver de momento al ruido simulado del principio subiendo el número de
  términos a 10000 como habíamos dicho». Lo interpreto como la prueba propuesta a las 16:45:
  `max_err_terms` = 10 000 (`max_obs_terms` sigue en 1000) con el modelo de A3 en FakeTorino.
- `b6_prueba.py kingston 1234 espejo_corto 10/30` falla en `slc/nucleo.py`:
  `RuntimeError: El par (90, 91) tiene modelos distintos en dos capas`.
- Causa (comprobada con los JSON): los modelos reales tienen términos de peso 1 en los 14 qubits y de
  peso 2 en las 13 aristas de la cadena **en las dos capas**, con tasas distintas por capa (crosstalk en
  aristas sin CZ). Kingston: Σ|λ| 0,019 y 0,023 por capa, 12 pares en las dos capas; Fez: 0,058 y 0,062
  (≈ 3× Kingston). El de FakeTorino (A3) solo tenía ruido en los pares de CZ de su capa, por eso
  `simulador_con_modelo` (ruido pegado a cada CZ, igual en las dos capas) funcionaba.
- B6 dice «simula con simulador_con_modelo», que no se puede tal cual, y no puedo tocar `src/slc/`.
- Opciones: (a) simulador propio en `src/pna/`: tras cada capa de CZ de la plantilla, un
  `PauliLindbladError` de 14 qubits con el modelo COMPLETO de esa capa (las capas se identifican por el
  orden de las cajas con InjectNoise); es el modelo real tal cual; (b) que A adapte
  `simulador_con_modelo`; (c) aproximación: quedarse solo con los términos de los pares de CZ de cada capa
  e inyectar y mitigar con ese modelo recortado (prueba el código, no el modelo real).
- Recomendación: (a).

## 17:42 · B6 · la regla del 5 % choca con K = 10 y K = 30 · RESPONDIDA (17:45, el vigilante: «(b)+(d) Umbral como aviso»)
- Parte clásica con el modelo de Kingston (`src/pna/b6_clasico.py`, FakeKingston, layout del archivo,
  max_err = max_obs = 1000; `resultados/pna/b6_clasico_kingston.json`). Fracción de ‖Õ‖₁ SIN medir:

  | K | espejo corto: bases / sin medir (solo top K / + libres) | `circuit`: bases / sin medir |
  |---|---|---|
  | 10 | 7 / 11,5 % / 11,4 % | 8 / 9,3 % / 9,2 % |
  | 30 | 17 / 9,2 % / 8,7 % | 16 / 7,7 % / 7,5 % |
  | 100 | 40 / 6,6 % / 5,8 % | 40 / 5,5 % / 4,9 % |
  | 150 | 48 / 5,5 % / 4,5 % | 56 / 4,7 % / 4,0 % |
  | 200 | 59 / 4,7 % / 3,6 % | 74 / 4,0 % / 3,3 % |

  («+ libres» = además, los términos de Õ diagonales en alguna de esas bases, sin coste extra.)
- Con la regla nueva (error si > 5 % sin medir), K = 10 y K = 30 dan error en los dos circuitos: el
  punto 2 y el punto 3 de B6 no se pueden cumplir a la vez.
- Opciones: (a) mantener el 5 % y validar con el K mínimo que lo cumple (espejo corto ~150 con libres,
  48 bases; `circuit` ~100 con libres, 40 bases); (b) umbral configurable: validar K = 10 y 30 con la
  comprobación desactivada o solo como aviso, apuntando la fracción, y que el espejo corto decida;
  (c) subir el umbral (p. ej. 12 %). Y: (d) ¿aprovecho los términos «libres»? (recomiendo sí).
- Recomendación: (b) + (d). La cota de ‖·‖₁ es el peor caso; en el estado ideal la cola de términos
  pequeños aportaba ~0 (B3, `b6_sesgo.json`).

## 17:20 · B6 · falta el modelo de ibm_fez y el commit de CLAUDE.md · RESPONDIDA a medias
- 17:35: el vigilante hizo merge de `main` (`b7302c8`): ya tengo los modelos de Kingston y Fez.
  Sigue abierto: el commit de `CLAUDE.md` (bloquea el push).
- B6 pide `resultados/comun/modelo_ruido_ibm_fez_20261128.json`. No existe en mi rama (que ya tiene
  `9a6362c` por el merge `366e07c`) ni en `origin/main`; los `resultados/qpu/plan_*.json` no guardan
  las tasas (solo resúmenes del aprendizaje `dc5fdluq4uuc73aa7ae0`). No puedo leerlo de IBM (regla 1).
- `CLAUDE.md` (horas nuevas, 29/11 9:00 y 9:30) está modificado sin commit: fuera de mis rutas, y con
  él `git status` no queda limpio para el push.
- Necesito: (1) que alguien suba ese JSON (con su layout) y me diga cuándo está en `main`/mi rama;
  (2) si commiteo yo `CLAUDE.md` o lo hace una persona.

## 16:11 · Push del pipeline a `main` · RESPONDIDA (16:12, el vigilante: «Lo fusiona el integrador»)
- El vigilante pide: «pushea todo el pipeline a main».
- Conflicto: CLAUDE.md regla 7 y el prompt del bucle prohíben cualquier push que no sea
  `git push origin agente-b-pna` («ningún otro push (otra rama, `main`, …)»), y también `merge`.
- Estado: todo el pipeline ya está en `origin/agente-b-pna` (último `47be46b`; entrada
  LISTO PARA SINCRONIZAR de 15:34). El integrador lo fusiona en `main`.
- Opciones: (a) lo fusiona una persona/el integrador desde `origin/agente-b-pna` (como hizo con A);
  (b) autorizas expresamente una excepción a la regla 7, diciendo la orden exacta (p. ej.
  `git push origin agente-b-pna:main`, que solo funciona si `main` no ha avanzado; si ha avanzado,
  haría falta un merge, también prohibido).
