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
(Al final ya existía un `.venv` con 3.12.16 y todo instalado; no se tocó.)

## 28/11/2026 12:20 · A3 · **RESPONDIDA**

**Qué falta decidir.** Las instrucciones dicen «modelo de Pauli-Lindblad por capa única (pesos 1 y
2 sobre las aristas de la cadena) a partir de las tasas de error de CZ y de un qubit», pero no la
fórmula para pasar de errores del backend a tasas λ.

**Datos (FakeTorino, layout de A2).** Error de CZ (`target['cz'].error`) entre 0,0024 y 0,0048; error
de `sx` entre 1,3e-4 y 5,9e-4; lectura entre 0,005 y 0,054. FakeTorino **no tiene `rx` nativa**.
Generadores candidatos de `generate_noise_model_paulis`: 159 por capa (42 de peso 1 en 14 qubits
+ 117 de peso 2 en las 13 aristas entre esos qubits). Cada capa tiene 7 CZ y ningún qubit libre.
Aer: `PauliLindbladError(generators, rates)`, misma convención que `PauliLindbladMap`.

**Propuesta (opción 1).** Generadores = los 159 de `generate_noise_model_paulis`. Cada CZ (a,b) de
la capa con error medio e se trata como despolarizante de 2 qubits: infidelidad de proceso
r = 5e/4, repartida por igual entre los 15 Paulis sobre {a,b} (9 de peso 2 + 6 de peso 1), con
λ = −ln(1 − 16r/15)/16 ≈ r/15 (así la fidelidad de cada Pauli es la del despolarizante). Las aristas
sin CZ en esa capa tienen λ = 0. Sin término propio de `sx` (las cajas solo tienen CZ).
Inyección: `PauliLindbladError` justo después de cada capa de CZ, sin ningún otro ruido, y
compruebo que el espejo ruidoso coincide con la predicción.
**Opción 2.** Igual, pero sumando a los términos de peso 1 de cada qubit el error de `sx` (como
despolarizante de 1 qubit, λ = −ln(1 − 4r₁/3)/4, con r₁ = 3e_sx/2).
**Opción 3.** Otra receta que me digas.

**Otras dos dudas.**
- La caja de medidas (sin ref de InjectNoise) **no** entra en el JSON, porque el formato de INTERFAZ §3
  es por ref; la lectura se trata en A4 (TREX). ¿De acuerdo?
- La prueba opcional de `NoiseLearnerV3` en local (máx. 30 min): ¿la hago o la salto? TAREAS T4 dice
  «ir directamente a la vía (c)».

**Respuesta (vigilante, ~12:30).**
1. Modelo: **opción 1** tal cual. CZ como despolarizante de 2 qubits, r = 5e/4, repartido
   uniformemente en los 15 Paulis del par, λ = −ln(1 − 16r/15)/16. Los términos de peso 1 de cada
   qubit toman el λ de su par; aristas sin CZ en esa capa, λ = 0. Sin término de sx. El mismo
   modelo para cada repetición de la capa única. Inyección con `PauliLindbladError` después de cada
   capa de CZ, sin ningún otro ruido. Documentar fórmula y derivación en la «receta» del JSON. La
   opción 2 (sx) **no** ahora: posible prueba de robustez en A5, solo si lo pide el vigilante.
2. JSON: solo las capas de CZ (refs con InjectNoise); la caja de medida fuera. Con el modelo
   inyectado no hay ruido de lectura, así que TREX no cambiará nada: es lo esperado.
3. `NoiseLearnerV3` en local: **saltar**. Marcar la parte opcional como «no realizada por decisión
   del equipo».
4. `rx`: ningún Heron falso (FakeTorino, FakeFez, FakeMarrakesh, FakeKingston, FakeAachen) tiene rx
   nativo ni acepta `use_fractional_gates`. **Solo para simulador**: mirar con `inspect.signature`
   los valores válidos de `x_pulse_type` en `AddPostSelectionMeasures` y decírselo. Si `"rx"` es el
   único que sirve, copiar el target de FakeTorino y añadirle `RXGate` con un parámetro y el mismo
   error y duración que sx, solo en simulación. **No** cambiar `x_pulse_type="rx"` en el código
   para hardware. Si la copia del target da cualquier problema, parar y preguntar.

## 28/11/2026 12:45 · git · **RESPONDIDA**

**Qué pasa.** El vigilante escribe en el chat: «haz git pull porque ya se ha actualizado lo de no poder
hacer push. sí que puedes hacer push». Hecho: `git pull --no-rebase --no-edit origin main` (merge
limpio; solo trae `e006fc7`, que cambia `reto4/CLAUDE.md` y `reto4/PROGRESO.md` con la regla de
`git add` de las rutas propias). Pero el `CLAUDE.md` actualizado **sigue diciendo** en la regla 7
«Nunca `git pull`, `merge` ni `rebase` […] Nunca `git push`». `origin/agente-a-slc` ya estaba en mi
último commit (`aaa7ca9`).

**Pregunta.** ¿Hago `git push origin agente-a-slc` yo a partir de ahora (después de cada commit o
solo de los `LISTO PARA SINCRONIZAR`), aunque `CLAUDE.md` no lo diga todavía? ¿Y los `git pull` de
`main`, también yo o solo cuando me lo pidas?

**Respuesta (vigilante, ~12:50, «INSTRUCCIÓN DEL EQUIPO», sustituye a la regla 7 sobre push).**
«Puedes hacer push, pero SOLO con la orden exacta `git push origin agente-a-slc`. Nunca a main ni a
upstream, nunca --force y nunca pull requests. Haz push cada vez que escribas LISTO PARA SINCRONIZAR
y al final de la sesión. Antes de cada push revisa git status: nada fuera de tus carpetas y nada que
parezca una credencial (el repositorio es público). Para hacer push no hace falta que git status esté
limpio: el .claude/ sin seguir no lo impide, así que no lo añadas a ningún commit. No edites las
instrucciones de tu AGENTE.md; solo marca las casillas. Apunta esto en tu PROGRESO.md y haz ahora un
primer push para comprobar que funciona.»
Sobre `git pull` no dice nada: sigue la regla 7 (no hago pull salvo que el vigilante lo pida).

## 28/11/2026 13:05 · A4 · **RESPONDIDA**

**Qué pasa.** La versión pequeña de SLC funciona (ver `PROGRESO.md`): espejo mitigado 0,9934 de media
con 3 semillas. Pero la barra de error que devuelve `executor_expectation_values` es demasiado pequeña:
trata los 128 × 64 disparos como independientes y el signo de PEC se sortea por aleatorización. En el
espejo (γ = 1,22) la dispersión entre semillas es 0,052 y la barra de cada ejecución, 0,0074. En
`circuit` (γ = 1,08), el error por aleatorización es 0,010–0,014 frente a 0,0084. En 15 qubits γ será
mayor y la diferencia crecerá. Afecta a la columna de error de `INFORME.md` y al error que dará
`posprocesar` en la QPU, donde hay una sola ejecución.

**Opciones.**
1. Error = desviación típica de los valores por aleatorización / √(nº de aleatorizaciones),
   con `executor_expectation_values` sin `avg_axis`. La media sale idéntica. Ya probado. Recomendada.
2. Bootstrap sobre aleatorizaciones. Da lo mismo que la 1 en la práctica y es más lento.
3. Dejar la del executor y fiarse solo de la desviación entre semillas en simulación. En la QPU no
   hay semillas.

**Qué necesito.** ¿Qué barra de error uso en `nucleo.valor_item` y en `posprocesar`? (Propongo devolver
las dos: `error` = opción 1 y `error_executor` = la de la librería.)

**Respuesta (vigilante, ~13:10).**
1. Barra de error: **opción 1**. Estimador por aleatorización con todo aplicado (signo de PEC, γ, TREX
   y máscara de post-selección); error = desv. típica (ddof=1) de esos valores / √(nº de
   aleatorizaciones usadas). Devolver `error`, `error_executor` y el nº de aleatorizaciones usadas.
   Si alguna aleatorización queda con 0 disparos tras la post-selección, excluirla y contarla. Si los
   disparos aceptados por aleatorización varían más de un factor 2, avisar antes de decidir si se
   pondera. Lo mismo en `src/slc/pipeline.py` (`posprocesar`). Sin bootstrap.
2. Valores idénticos con 1235 y 1236: **no darlo por coincidencia**. Comparar los datos en bruto del
   elemento `circuit` entre las dos semillas (`meas`, `pauli_signs`, `measurement_flips`). Si son
   iguales, encontrar dónde no llega la semilla y arreglarlo; si son distintos, explicar cómo sale la
   misma media. Resolverlo ANTES de pasar a 15 qubits y repetir las 3 semillas de la versión pequeña.
3. Push: solo en `LISTO PARA SINCRONIZAR` y al final.

## 28/11/2026 13:30 · A4 (15 qubits) · **RESPONDIDA**

**Datos.** 15 qubits con el modelo de A3: γ de SLC del espejo = 4,12 (γ² 16,9) y de `circuit` = 1,79
(γ² 3,2). Plantilla con 24 qubits. Aer: statevector 5,6 s/disparo, MPS 80 ms/disparo. Con 128 × 64
(laboratorio), la barra del espejo mitigado sería ≈ γ/√128 ≈ **0,35** y cada elemento tarda ≈ 11 min.
El «hecho cuando» pide 1 ± 0,05.

**Pregunta 1: método de Aer.** ¿Uso `matrix_product_state` para 15 qubits? (Recomendado: es 70 veces
más rápido y con la misma semilla da el mismo valor.)

**Pregunta 2: aleatorizaciones × disparos para verificar el espejo** (el error lo domina el signo de
PEC, que va por aleatorización, así que conviene repartir los disparos en más aleatorizaciones):
- a) 8192 × 1: mismos disparos que el laboratorio, error ≈ 0,045, ≈ 11 min por elemento. Recomendada.
- b) 2048 × 4: error ≈ 0,09, el mismo tiempo.
- c) 128 × 64 (laboratorio): solo se puede ver compatibilidad dentro de ±0,35.
Con 3 semillas y 4 elementos (espejo y `circuit`, mitigado y sin mitigar) son ≈ 2 h 15 min. Para
ahorrar, propongo **3 semillas solo para el espejo mitigado y 1 semilla para los otros 3 elementos**
(≈ 1 h 10 min). ¿Cuál?
Nota para C: en la QPU pasa lo mismo. Con γ² ≈ 17, el espejo de SLC con 128 aleatorizaciones tendrá
una barra de ±0,35.

**Pregunta 3: contrato de `preparar_items` (INTERFAZ §4).** Recibe un solo `boxed_circuit` y un
`observable_isa`, pero debe añadir el espejo y `circuit`. Además, SLC necesita el layout y el
observable virtual (para el orden canónico) y `boxed_circuit` no conserva `.layout`. Sin cambiar la
firma, propongo pasar lo que falta en `**opciones`: `boxed_espejo=`, `layout=` y `observable=`
(virtual). `boxed_circuit` es el de `circuit`. Alternativa: que C llame a `preparar_items` una vez
por circuito (pero entonces `posprocesar` no puede devolver `espejo` y `circuit` a la vez). ¿Cómo lo
hago? (Esto lo decide el integrador, porque afecta a C.)

**Respuesta (vigilante, ~13:45).** «Haz A4 primero con estas respuestas, después ejecuta la revisión.»
1. Aer: `matrix_product_state`, **sin truncamiento** (sin `max_bond_dimension` y con el umbral de
   truncamiento por defecto o 0). Comprobar una vez con un caso pequeño que da lo mismo que
   statevector y apuntarlo.
2. Simulación: **8192 × 1**. Plan de ahorro aceptado: 3 semillas para el espejo mitigado y 1 para los
   otros 3 elementos.
3. **Criterio de A4 cambiado:** el espejo mitigado debe ser compatible con 1 a 2σ, con la barra por
   aleatorización (ya no 1 ± 0,05). Si no lo es, parar y preguntar.
4. **Espejo corto:** además del completo, un espejo de 4 pasos hacia delante + 4 hacia atrás (misma
   profundidad que `circuit`, ideal 1). Comprobar que tiene las mismas 2 capas únicas y dar su γ. No
   tocar `src/problema.py`: crearlo en mi código. En `preparar_items` entra como un elemento más.
5. **Contrato aprobado por el integrador:** firma sin cambios; `preparar_items` recibe en
   `**opciones` `boxed_espejo=`, `boxed_espejo_corto=`, `layout=` y `observable=` (virtual).
   Documentarlo en la docstring; el integrador actualiza `INTERFAZ.md`.

## 28/11/2026 14:30 · git · **RESPONDIDA**

**Qué pasa.** En mi rama `agente-a-slc` hay un commit que **no he hecho yo**: `5b4fe40` «Guardar SLC
del espejo corto con 15 qubits (semilla 1234, 8192 x 1)», 14:28:05, autor Miguel Álvarez, con
`Co-Authored-By: Claude Opus 5.5`. Contiene `agentes/A/PROGRESO.md` (mi corrección de hora 14:15 →
14:00, que yo aún no había commiteado) y `resultados/slc/15q_espejo_corto_s1234_8192x1.json`. El
contenido es correcto, pero alguien más escribe en mi rama o en mi carpeta.

**Pregunta.** ¿Hay otra sesión de Claude (u otra persona) trabajando en esta carpeta o en esta rama?
Si sigue, podemos pisarnos los archivos. ¿La paras, o sigo yo como si nada (sin rehacer ese commit)?
Mientras tanto, las 4 simulaciones de 15 qubits siguen corriendo en segundo plano: no lanzo nada nuevo.

**Respuesta (vigilante, ~14:35).** «No, sigue tú.» Sigo yo, sin rehacer `5b4fe40`. Nota: existe una
copia (fork) de esta conversación, «Noise Busters agente A (fork)», que también ha leído
`agentes/A/`; si vuelve a escribir aquí, lo aviso.

## 28/11/2026 ~15:05 · A5 · **RESPONDIDA** (planteada en el chat)

**Pregunta.** ¿Qué es «A5 reducido»? ¿Se para el espejo s1234? ¿Cómo se estima a las 15:30 lo que
queda a las simulaciones?
**Respuesta (vigilante).** Siguen las dos simulaciones (`circuit` s1234 y espejo s1234) y se ejecuta
A5 reducido. «A5 reducido» = solo CPU, sin simulaciones de Aer:
1. Para `circuit` y el espejo corto, barrer `bias_tolerance` en 0; 0,001; 0,01; 0,03 y 0,1, apuntando
   γ, γ² y el sesgo acotado (`compute_local_scales` + `gamma_from_noisy_boxes`), con `timeout=60`.
2. Repetir con `timeout=300`. Si tarda más de ~15 min en total, parar y preguntar.
3. Datos en `resultados/slc/` (JSON con fecha y parámetros) y gráfica de γ² frente al sesgo acotado
   (una curva por circuito y por timeout) en `resultados/slc/figuras/`.
4. Proponer en `INFORME.md` el `bias_tolerance` y el `timeout` para la QPU, justificándolo con el
   presupuesto (los disparos escalan como γ²).
5. Añadido: tabla **calculada** (no medida) de las aleatorizaciones necesarias para error < 0,02 y
   < 0,01, a partir de σ por aleatorización = error × √8192 de las ejecuciones ya hechas (los JSON no
   guardan datos por aleatorización).
Fuera: barrer aleatorizaciones (medido) y SLC + DD. No tocar la simulación de `circuit`.
Si `compute_local_scales` da `IndexError` con tolerancias grandes, se trata como en la celda 36 del
laboratorio: «no mitigar nada», γ = 1 y sesgo = el mayor sesgo acotado visto.
Plan horario (propuesto en el chat, ya superado: las simulaciones murieron al cerrarse la sesión y
`circuit` se relanzó en bloques): a las 15:30, estimar lo que les queda a las simulaciones con una
prueba corta de coste por disparo; a las 16:30, parar lo que siga corriendo, apuntarlo en
`INFORME.md` y hacer A6.

## 28/11/2026 15:55 · bucle de revisión · **RESPONDIDA** (preguntas al final de la revisión)

1. **Tiempo de QPU estimado (columna de `INFORME.md`, CLAUDE.md §5).** No tengo una fórmula ni datos
   de duración por disparo en Heron. Opciones: a) me dais la fórmula o los valores (p. ej.
   t ≈ disparos totales × (duración del circuito + rep_delay) + sobrecoste por trabajo); b) dejo
   «no estimado» y lo calcula C con el backend real. ¿Cuál?
2. **Referencia exacta en el repositorio público.** `resultados/comun/referencia_local.json` (solo
   calibración) está subido a GitHub, que es público. Cualquiera puede calcularlo, pero contiene el
   valor exacto de `circuit`. ¿Lo dejamos, o lo sacamos del seguimiento de git (sin borrar el archivo,
   regla 8)?
3. **Variante principal de `posprocesar`:** «node» + TREX + γ, como la celda 46 del laboratorio
   (NoiseLearnerV3 aprende con post-selección «edge»). ¿Se queda «node» o preferís «edge»?
4. **Espejo completo:** sus cotas agotan `timeout=60` (aviso en la salida), lo que puede inflar su
   γ (4,12). A5 reducido no lo barrió. ¿Lanzo ahora un barrido del espejo completo con `timeout=300`
   (calculo < 15 min, solo CPU) o lo dejamos?
5. **Aleatorizaciones en la QPU** (para C/integrador, no lo decido yo): según la tabla calculada,
   error ±0,02 necesita ≈ 6 800 aleatorizaciones en `circuit`, ≈ 3 500 en el espejo corto y ≈ 40 000 en
   el completo. ¿Se lo paso a C así, en `INFORME.md`?
Aviso: a las 16:30 empieza A6 (cierre). Si alguna sigue sin respuesta, la dejo en el informe como
pendiente.

**Respuesta (vigilante, ~16:00).**
1. Tiempo de QPU: «no estimado; lo calcula C con el backend real» en `INFORME.md`.
2. `referencia_local.json`: se queda en git. Escribir en `INFORME.md` que el exacto solo sirve para
   calibrar el simulador y que el valor que se envía sale de los job IDs de la QPU.
3. Principal: «node» + TREX + γ. Comprobar que `posprocesar` devuelve también «edge» y, para cada
   variante, la fracción de disparos aceptados. En la QPU elige el integrador con el espejo corto.
4. Espejo completo con `timeout=300`: **no** lanzarlo.
5. Aleatorizaciones: pasarlo a C en `INFORME.md` como fórmula, N ≈ γ²·s²/ε², con s = desviación típica
   por aleatorización medida (para `circuit` y el espejo corto) y γ el de SLC con el modelo aprendido.
   Incluir la tabla como ejemplo con el γ de FakeTorino y aclarar que en la QPU γ cambiará.
Después: `LISTO PARA SINCRONIZAR` con el commit de todo esto y push. A las 16:30, A6.

## 28/11/2026 18:23 · A7 (comprobación 3) · **PENDIENTE**

`simulador_con_modelo` (src/slc/nucleo.py) no puede inyectar el modelo de ibm_kingston tal cual:
`RuntimeError: El par (90, 91) tiene modelos distintos en dos capas`. NoiseLearnerV3 aprendió también
términos de 2 qubits en aristas que **no** llevan CZ en esa capa (diafonía): 6 aristas por capa, con
el 15 % de la tasa total en r8fbA (0,00289 de 0,01896) y el 12 % en rcfaA (0,00285 de 0,02343).
Aer solo pone un error de 2 qubits sobre los qubits de la propia puerta, y Aer 0.18.4 ya no tiene
errores no locales. Opciones:
a) (recomendada) Quitar esos términos fuera de las CZ del modelo «verdadero» Y del de mitigación
   (modelo de Kingston recortado, 85–88 % de la tasa; 1q y 2q de las CZ intactos). Rápido; la prueba del
   factor s sigue siendo válida, pero el ruido verdadero no es el de Kingston completo.
b) Inyectar el ruido de capa completa (14 qubits) generando yo los circuitos del samplex e
   insertando el error tras cada caja, sin pasar por el Executor local. Fiel, pero es reescribir la
   ejecución: más de 1 h y riesgo de fallos antes de las 19:30.
c) Simular con el modelo recortado pero mitigar con el completo (×s): añade un desajuste estructural
   además del de escala; el control s = 1 ya no sería un control.
¿Cuál?

**Respuesta (vigilante, ~18:26), punto 1: RESPONDIDA → opción b)** (inyectar el ruido de capa completa
sin el Executor local). Hecho con `src/slc/ruido_capa.py`: copia de la rama SamplexItem del Executor
local de qiskit-ibm-runtime con su `InsertNoisePass`, cambiando solo el patrón de la etiqueta de las
barreras (`@inject_noise=<ref>` en vez de `@tag=<ref>`). Validado contra `simulador_con_modelo` con el
modelo recortado a las CZ (espejo corto sin mitigar 0,9294 ± 0,0041 frente a 0,9307 ± 0,0042, −0,21σ).

## 28/11/2026 18:23 · A7 · identidad de git · **PENDIENTE**

En este worktree git no tiene `user.name`/`user.email` y `git commit` falla. Los commits anteriores
son de «Rafx2223 <rafa.ruiz291005@gmail.com>». ¿Hago los commits con esa identidad
(`git -c user.name=... -c user.email=... commit`) o con otra? Hasta la respuesta no hay commits.

**Respuesta (vigilante, vía integrador, ~18:33): RESPONDIDA.** Commits con
`git -c user.name=Rafx2223 -c user.email=rafa.ruiz291005@gmail.com commit ...`; sin commit de `CLAUDE.md`.

## 28/11/2026 18:36 · A7 · memoria con 3 procesos · **PENDIENTE**

Con 3 procesos (s = 1,0 `circuit`, s = 1,0 espejo corto, s = 0,8 `circuit`, lanzados a las 18:34) la
memoria libre llegó a 0,00 GB (un proceso, pico de ~5 GB); a las 18:36, 3,2 GB. Intenté parar 2 y el
modo automático lo denegó. Opciones: a) dejarlos terminar y seguir de 1 en 1 o de 2 en 2; b) que una
persona pare 2 y seguir de 1 en 1; c) otra. Esperando respuesta.

**Respuesta (vigilante, vía integrador, ~18:37): RESPONDIDA → a)** No tocar los 3 procesos; esperar a
que acaben. Después, lo que falta DE 1 EN 1 (segundo plano, log, memoria libre antes de cada uno):
prioridad s = 1,2 (`circuit` y espejo corto); s = 0,9 solo si sobra tiempo antes de las 19:30.

## 28/11/2026 19:40 · A8 · caso 2: s* en el borde de la rejilla · **RESPONDIDA**

**Qué pasa.** En el caso 2 (t = 1,0) s* debe salir ≈ 1,0, justo en el borde de la rejilla, y la orden
pide `circuit` del caso 2 solo con s = 1,0 y 1,1. Con datos sintéticos (σ_M ≈ 0,014, pendiente
≈ 0,13–0,15 como en A7) s* ± σ(s*) ≈ 1,00 ± 0,05: **más o menos la mitad de las veces s* < 1,0** y
no hay dos puntos de `circuit` que lo rodeen. `comprobacion_a8.py` no extrapola: lo marca y para.
(Comprobado también que la σ(s*) propagada, 0,047–0,062, coincide con el intervalo del 68 % de un
Monte Carlo del ajuste, 0,050–0,071: el criterio con σ(s*) es razonable.)

**Opciones** (para decidir ANTES de ver los espejos):
a) Añadir ya a la cola el espejo corto t = 1,0, s = 0,9 (barato, ~2 min) y, **solo si s* < 1,0**,
   `circuit` t = 1,0, s = 0,9 para interpolar entre 0,9 y 1,0. Recomendada: la regla queda fijada
   ahora y solo depende del espejo.
b) Si s* < 1,0, extrapolar linealmente con el tramo 1,0–1,1 de C(s).
c) Si s* < 1,0, tomar C(1,0) (recorte al borde) con su error.
d) Otra.

**Además (tiempo).** Este PC es ~4 veces más lento que el de referencia del kit (espejo ruidoso de
`comprobar_entorno.py`: 40 s frente a ~10 s). Los `circuit` de A7 tardaron ~20 min; aquí pueden
tardar bastante más. Hay ~2,3 GB de memoria disponible (comprometida 24,3/27,1 GB).

**Respuesta (vigilante, 19:42): RESPONDIDA → a)** Se añade a la cola el espejo corto t = 1,0, s = 0,9
(semilla 409) detrás de los 8. Regla fijada antes de ver los espejos: `circuit` t = 1,0, s = 0,9
**solo si s* del caso 2 < 1,0**, para interpolar entre 0,9 y 1,0.

## 28/11/2026 20:01 · A8 · caso 2: s* no determinado · **RESPONDIDA**

**Qué pasa.** Con los 4 espejos del caso 2 (t = 1,0) la pendiente del ajuste es 0,008 ± 0,070
(compatible con 0) y **s* = −0,19 ± 11,4**. Con la instrucción de las 19:56 habría que extrapolar
C(s) desde el tramo 1,0–1,1 hasta s* = −0,19: C* tendría un error enorme (∝ 11,4·dC/ds) y las dos
condiciones del caso 2 (|s* − 1| ≤ 2σ y |C* − ex| ≤ 2σ) se cumplirían **en vacío**, sin que el control
compruebe nada. En el caso 1, s* = 1,100 ± 0,091 (pendiente 0,091 ± 0,071, solo ~1,3σ). Las dos
pendientes son compatibles entre sí y con A7 (~0,13): el problema es de estadística, no de linealidad.
Para medir s* a ± 0,05 con pendiente ~0,1 haría falta σ_M ≈ 0,005 (unas 9 veces más aleatorizaciones)
o una rejilla más ancha.

**Opciones.**
a) Seguir tal cual y, en el caso 2, declarar «s* no determinado; control no concluyente» (no se da
   por cumplido): el método no puede aprobarse con estos datos. Sin coste extra.
b) Más estadística en los espejos (p. ej. 16 384 aleatorizaciones: ~8–10 min cada uno, σ_M ≈ 0,0075,
   pendiente a ~2,6σ si vale ~0,1), en el caso 2 o en los dos. Retrasa los `circuit`.
c) Ensanchar la rejilla de espejos (p. ej. añadir s = 0,7 y 1,6 en cada caso, ~2,5 min cada uno):
   más brazo de palanca, pero hay que suponer que M(s) sigue siendo lineal en ese rango.
d) Otra.

Mientras tanto corren los `circuit` del caso 1 (no dependen de esto). Los del caso 2 están al final de
la cola (empezarían dentro de > 1 h); se pueden quitar si se decide b) o c).

**Respuesta (integrador, ~20:15): RESPONDIDA → cierre de A8.** No se lanza nada más de A8 (ni espejos de
la opción c ni más `circuit`); el caso 2 se informa como no concluyente (pendiente compatible con 0 con
4096 aleatorizaciones). Resumen en `INFORME.md`, sección A8.

## 28/11/2026 20:48 · A9 · pasos 1–4 ya subidos · **RESPONDIDA**

**Qué pasa.** El cambio del integrador (20:44) dice no hacer commit de lo de los pasos 1–4, pero ya
estaba commiteado y subido a `origin/agente-a-slc` a las 20:39 (commit `7c0a52e`): `src/slc/hermanos.py`
(hermanos π/8 y 3π/8, `preparar_hermanos`), `resultados/slc/a9/comprobacion_hermanos.json` y
`resultados/slc/a9/sim_pi_8_8x1_semilla0.json` (prueba rápida). No se puede quitar sin reescribir el
historial (prohibido). El paso 5 ya no depende de `hermanos.py`.

**Opciones.**
a) Dejarlo como está, marcado en `PROGRESO.md` como sustituido por el integrador (no usar). Recomendada:
   no estorba (no lo importa nada de `qpu/` ni del paso 5).
b) `git rm` de esos archivos en un commit nuevo (sin reescribir el historial).
c) Otra.

**Respuesta (vigilante, 20:50): RESPONDIDA → a)** Se dejan como están, marcados en `PROGRESO.md` como
sustituidos por el integrador (no usar). No se borran ni se vuelven a tocar.
