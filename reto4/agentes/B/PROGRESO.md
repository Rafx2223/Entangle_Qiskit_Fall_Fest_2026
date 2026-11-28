# PROGRESO · agente B

Una entrada por vuelta del bucle, la más reciente abajo: hora, tarea, qué se hizo, cifras,
archivos y siguiente paso. Cuando un commit deba llegar a los demás agentes, la entrada empieza por
`LISTO PARA SINCRONIZAR` e incluye el hash del commit.

## 11:00 · B1 · Arranque (hecho)
- Rama `agente-b-pna` comprobada con `git status`.
- `src/comprobar_entorno.py`: `ENTORNO OK`. Espejo ideal 1,000000; espejo ruidoso sin mitigar
  (FakeTorino) 0,6590 en 34,8 s (más lento que los ~10 s orientativos de CLAUDE.md).
- `src/comun/` aún no existe en la rama → sigo con B2.
- Siguiente: B2 (PNA en pequeño, 6 qubits, 2 pasos, modelo sintético).

## 11:03 · B2 · PNA en pequeño (hecho)
- Firma real (qiskit-addon-pna 0.2.0): `generate_noise_mitigating_observable(noisy_circuit,
  observable, refs_to_noise_model_map=None, *, max_err_terms, max_obs_terms, search_step=4,
  num_processes=1, print_progress=False, atol=1e-8, batch_size=1, inject_noise_before=True,
  mp_start_method='spawn')`. Ojo para B3: con circuito encajonado, `inject_noise_before=True` por
  defecto, mientras que `encajonar` de INTERFAZ usa `inject_noise_site="after"` (a revisar en B3).
- Código del quickstart leído del cuaderno oficial (`docs/guides/quickstart.ipynb` del repo
  Qiskit/qiskit-pna). Reproducido tal cual: 207 términos, ideal 0,8073, ruidoso 0,6431,
  PNA 0,8071 (igual que lo publicado), 7,4 s.
- Nuestro circuito (copia de `construct_ising_circuit` con ruido antes de cada CZ; comprobado que
  sin ruido es el mismo operador), 6 q, 2 pasos, Z2Z3 (mid = n//2): exacto 0,75000; ruidoso
  0,68991; PNA 0,74989 (|err| 0,06009 → 0,00011), 4 términos, 4,3 s. Espejo: 0,85651 → 0,99967,
  32 términos, 4,9 s. Modelo sintético con la receta del quickstart (tasas U[0,1)·2e‑3).
- Archivos: `src/pna/b2_pna_pequeno.py`, `resultados/pna/b2_pna_pequeno.json`,
  `resultados/pna/modelo_sintetico_b2.json`.
- `src/comun/` sigue sin llegar a la rama → B3 bloqueada; aviso al vigilante y espero.

## 11:13–12:36 · B3 bloqueada (esperando)
- Vueltas a las 11:13, 11:35 y 12:36: ni `src/comun/` ni `resultados/comun/` en la rama ni en
  `origin` (no hay rama de A en el remoto). Aviso al vigilante en cada vuelta.

## 12:48 · Decisión del vigilante sobre pull y push
- Pregunta de 12:46 en `REVISAR.md` (RESPONDIDA). El vigilante: «sube la rama de b, donde podrás
  seguir trabajando con libertad de push». Subo `agente-b-pna` con `git push origin agente-b-pna`
  tras cada commit mío. No hago pull (sin autorización expresa; regla 7).
- Siguiente: B3 en cuanto llegue `src/comun/`.

## 13:27 · Documento LaTeX de B2
- Por orden del vigilante, guardado su LaTeX en `agentes/B/pna_tex/pna_b2.tex` (commit 26a30cc,
  subido). Sin compilar: no hay LaTeX en el PC (pregunta en `REVISAR.md`).

## 13:32 · Ampliación del contrato de `preparar_items` (del integrador, vía el vigilante)
- La firma de `preparar_items` (INTERFAZ §4) no cambia, pero en `**opciones` recibe:
  `boxed_espejo=`, `boxed_espejo_corto=` (4 pasos adelante + 4 atrás, ideal 1), `layout=` y
  `observable=` (virtual). Usar esos mismos nombres en `src/pna/pipeline.py` y añadir también el
  espejo corto como elemento. `INTERFAZ.md` de esta rama aún no lo recoge.
- Aplica a B3, que sigue esperando a `src/comun/`. Dudas de detalle en `REVISAR.md`.

## 13:41 · Decisiones del vigilante
- Mientras falte `src/comun/`: esperar (no adelantar B3 ni B4).
- Contrato de B3 respondido (detalles en `REVISAR.md`, 13:32): espejo corto mitigado y sin mitigar,
  clave `"espejo_corto"` en `posprocesar`; los tres circuitos con el mismo `observable_isa` y error
  claro si la disposición final no coincide con `layout`; `layout=`/`observable=` obligatorios,
  `boxed_espejo=`/`boxed_espejo_corto=` opcionales (`None` → no se añade, clave con `None`).
- LaTeX: compilarlo solo cuando esté en espera; el reto va primero. Pendiente autorizar la descarga
  de tectonic (`REVISAR.md`, 13:45).

## 14:42 · PDF del LaTeX de B2 (en espera de A)
- Tectonic 0.17.0 (descargado por el vigilante) no trae `quantikz2`; el vigilante eligió la opción c
  y descargó quantikz de CTAN. Copiada `tikzlibraryquantikz2.code.tex` (v1.0.1, CC-BY 4.0) junto al
  `.tex` y compilado: `agentes/B/pna_tex/pna_b2.pdf`, 3 páginas. Defecto: comillas «» y · del
  subtítulo con glifos equivocados (pregunta en `REVISAR.md`, 14:42).
- 14:44, decisión del vigilante: el PDF se queda así; en futuros documentos para tectonic/XeTeX, sin
  `fontenc` T1 ni `inputenc`.

## 14:54 · B3 sigue bloqueada
- `origin/main` trae `INTERFAZ.md` v2 (f5273c9 y ca05978, leído con `git show`; no está aún en mi
  rama): coincide con lo respondido a las 13:41. Novedades: en la QPU el `layout` sale de
  `qpu/elegir_qubits.py` (C); `"error"` = desviación típica / √(aleatorizaciones), el del Executor
  aparte como `"error_executor"`; el espejo corto se usa para elegir entre SLC y PNA.
- `src/comun/` y `resultados/comun/` siguen sin existir en ninguna rama (tampoco en `origin/main`).

## 15:02–15:20 · B3 · en curso
- 15:02: el vigilante trajo `main` con el código común de A (merge `6b6423d`). Instrucción del
  integrador: B3 ya; nada de LaTeX hasta acabarla; `num_randomizations=` en `preparar_items`.
- Cambios en mi rama en `CLAUDE.md`, `GUIA_MULTIAGENTE.md` y `PROMPT_BUCLE.md` respecto a `main`:
  solo el commit `ba735bc` (11:07, autor `h0urz`, coautor Claude): la excepción de push de B. No lo
  hizo este bucle de B. No los vuelvo a tocar.
- `src/pna/b3_clasico.py`: espejo corto, max_err = max_obs = 1000, `inject_noise_before=False`
  (encajonar usa site "after" y el simulador de A pone el ruido tras cada CZ; PNA ordena los qubits
  de la caja igual que el modelo de A): 1000 términos, ‖Õ‖₁ 1,442, **18 s**. Mayor: Z6Z7 × 1,1667.
- Valores decididos por el vigilante a las 15:18 (`REVISAR.md`). Términos con X/Y del top 10 del espejo
  corto: 0,069 = 4,8 % de ‖Õ‖₁ (< 5 %) → solo base Z, con todos los términos diagonales en Z.
- `src/pna/pipeline.py` (contrato v2 + `num_randomizations`) y `src/pna/b3_prueba.py` (como
  `slc/prueba_15q.py`). Prueba en seco del espejo corto: correcta.
- **Corriendo en segundo plano (15:20):** `b3_prueba.py 1234 espejo_corto` (2048 × 1 mitigado + 512 × 1
  sin mitigar, MPS). Luego `circuit`.

## 15:31 · B3 · espejo corto hecho, `circuit` corriendo
- Espejo corto (semilla 1234, 15 q, FakeTorino + modelo de A3, MPS sin truncamiento): **PNA 1,0183 ±
  0,0123** (|error| 0,018 = 1,5 σ); sin mitigar 0,8398 ± 0,0240. Propagación 19,8 s; Executor 23 s
  (mucho menos que SLC: sin signos de PEC). Õ: 33 términos diagonales en Z = 81,8 % de ‖Õ‖₁; medidos
  ‖Õ_Z‖₁ = 1,180. X/Y del top 10: 4,8 % (< 5 %) → solo base Z.
  → `resultados/pna/b3_15q_espejo_corto_s1234.json`.
- **Corriendo desde 15:21:** `b3_prueba.py 1234 circuit` (lleva > 10 min; la salida va con búfer, no
  sé aún si está en la propagación o en el Executor).

## 15:33 · B3 · `circuit` hecho
- `circuit` (semilla 1234, mismas condiciones): **PNA 0,7379 ± 0,0211**; exacto (solo calibrar) 0,6953 →
  |error| 0,0426 = 2,0 σ; sin mitigar 0,5820 ± 0,0360. Propagación 18,8 s; Executor 674 s (11 min).
  Õ: 1000 términos, ‖Õ‖₁ 1,414; 19 diagonales en Z = 85,8 %; X/Y del top 10 = 3,9 % (< 5 %) → solo Z.
  → `resultados/pna/b3_15q_circuit_s1234.json`. Posibles causas del 2 σ en `INFORME.md` (no comprobadas).
- Bases de medida (`get_measurement_bases`): con la regla del vigilante, 1 (Z) en los dos circuitos;
  si se midieran los K mayores términos: 10 → 6 bases, 30 → 16, 100 → 35 (espejo corto, `b3_clasico`).
- B3 marcada: espejo corto ≈ 1 con el modelo inyectado (1,018 ± 0,012) y fila de PNA de `circuit`.

## LISTO PARA SINCRONIZAR · 28/11/2026 15:34 · B3 · pipeline PNA · commit `a6d92ed`
- **Para C:** `src/pna/pipeline.py` → `preparar_items(program, boxed_circuit, observable_isa, modelo,
  backend, layout=..., observable=..., boxed_espejo=..., boxed_espejo_corto=..., num_randomizations=...)`
  y `posprocesar(resultado, metadatos, resultado_aprendizaje)`, con el contrato v2 (espejos opcionales →
  None; layout comprobado en los tres circuitos con la función de A; error claro si falta `layout` u
  `observable`). Opciones extra: `num_randomizations_sin_mitigar` (512), `max_err_terms` /
  `max_obs_terms` (1000), `num_processes` (4). Crear `QuantumProgram(shots=1, noise_maps=modelo)`.
- 2 elementos por circuito (mitigado: Õ diagonal en base Z, 2048 × 1; sin mitigar: Z6Z7 en Z, 512 × 1),
  `noise_scales` = 0 en todas las refs. Si los términos X/Y del top 10 de Õ pesan > 5 % de ‖Õ‖₁,
  `preparar_items` lanza ValueError (hay que preguntar).
- Parte clásica: ~20 s por circuito (multiproceso: `if __name__ == "__main__":`). Uso de ejemplo:
  `src/pna/b3_prueba.py`.
- Cifras: espejo corto 1,018 ± 0,012 (sin mitigar 0,840); `circuit` 0,738 ± 0,021 (exacto 0,695, 2,0 σ).

## 15:35 · B4 reducido · en curso
- B3 hecha antes de las 16:00 → B4 reducido (integrador): barrido de `max_obs_terms` (1000; 10 000;
  50 000), solo CPU, con `max_err_terms` = 1000 fijo (valor de B3). `src/pna/b4_barrido.py`.
- **Corriendo en segundo plano desde 15:35.**

## 15:42 · B4 reducido · hecho
- Barrido terminado (`resultados/pna/b4_barrido_max_obs.json`, figura
  `resultados/pna/figuras/b4_max_obs.png`, scripts `b4_barrido.py` y `b4_figura.py`). Tabla en
  `INFORME.md`. CPU: 19 → 33 → 93 s (espejo corto) y 18 → 39 → 133 s (`circuit`). Coef. de Z6Z7 estable
  (< 3·10⁻⁴); ‖Õ_Z‖₁ cambia < 1 %; con 50 000 el espejo corto pasa el umbral del 5 % de X/Y.
- **Recomendada: 1000 / 1000** (la del pipeline). B4 marcada (versión reducida que pidió el
  integrador: sin barrer `max_err_terms`, `search_step` ni términos medidos, y sin simular).
- Siguiente: B5 a las 16:30.

## 16:06 · Semillas de B3 (decisión del vigilante, 15:43)
- Espejo corto, semillas 1235 y 1236 (~1 min cada una): 1,0070 ± 0,0127 y 1,0137 ± 0,0124. Media de 3:
  **1,0130 ± 0,0072** (dispersión 0,0057; 1,8 σ de 1).
- `circuit`, semillas 1235 y 1236 en paralelo (~20 min): 0,7356 y 0,7333. Media de 3: **0,7356 ± 0,0122**
  (dispersión 0,0023); exacto 0,6953 → **3,3 σ**: sesgo sistemático. Causa probable y corrección
  recomendada (sin cambiar el pipeline) en `INFORME.md`: términos X/Y de Õ no medidos (14,2 % de ‖Õ‖₁).
- `src/pna/b3_semillas.py` → `resultados/pna/b3_semillas.json`.

## 16:17 · Documento LaTeX de B2 + B3 (petición del vigilante)
- `agentes/B/pna_tex/pna_b2_b3.tex` (B2 tal cual + B3: montaje, pipeline, Õ, 3 semillas, sesgo y cómo
  reducirlo), sin `inputenc`/`fontenc` T1 (lección del PDF de B2). Compilado con tectonic →
  `pna_b2_b3.pdf`, 4 páginas, comillas bien. `pna_b2.tex` y su PDF no se tocan.
- 16:22: añadido B4 al final (tabla del barrido, figura `b4_max_obs.png` y configuración recomendada),
  a petición del vigilante. 5 páginas.

## 16:33 · B5 · Cierre (hecho)
- `INFORME.md` completo: tabla (B2, B3 con 1 y 3 semillas), configuración recomendada (B4: 1000/1000,
  base Z, 2048 × 1 + 512 × 1) y 8 riesgos al pasar a la QPU (modelo aprendido ≠ real, lectura/TREX,
  sesgo X/Y, convención de índices sin comprobar, `inject_noise_before`, paradas del pipeline,
  varianza, tiempos). B5 marcada. Último commit y push antes de las 17:00.

## 16:56 · Diagnóstico del sesgo (petición del vigilante: LaTeX del sesgo)
- `src/pna/b6_sesgo.py`: en el estado ideal, los términos X/Y de Õ en `circuit` aportan −0,0107 → solo
  ~¼ del sesgo de +0,040. Indicio de sobrecorrección (coef. Z6Z7 1,208 frente a 1,128 efectivo). En
  `INFORME.md`. LaTeX `agentes/B/pna_tex/pna_sesgo.tex` → `pna_sesgo.pdf` (1 página, compilado y
  revisado): síntoma, hipótesis X/Y (~¼ del sesgo), sobrecorrección y qué hacer.
- Último commit del bucle (hora límite 17:00).

## 17:15–17:50 · B6 · PNA con bases extra (en curso)
- 17:20: `CLAUDE.md` con las horas nuevas (29/11 9:00 y 9:30) por orden del vigilante; sin commit
  (fuera de mis rutas; pendiente de quién lo commitea).
- 17:35: el vigilante trajo `main` (`b7302c8`): modelos de Kingston y Fez. Tarea B6 del integrador
  (Kingston principal, Fez comprobación), apuntada en `AGENTE.md`.
- `src/pna/b6_clasico.py` (Kingston): con K = 10 / 30 queda sin medir 11,4 % / 8,7 % (espejo corto) y
  9,2 % / 7,5 % (`circuit`) de ‖Õ‖₁; el 5 % pide K ≈ 100–150 (40–56 bases). Pregunta → (b)+(d): umbral
  configurable como aviso y aprovechar los términos libres.
- `src/pna/pipeline.py`: opción `K` (top K agrupados con get_measurement_bases + términos libres; un
  elemento por base; base principal 2048, extras 512, sin mitigar 512), aviso si la fracción sin medir
  > `umbral_sin_medir` (0,05; `umbral_como_error` lo vuelve error), `posprocesar` combina bases (barras en
  cuadratura) con node/edge y TREX; `indice_mitigado` (base principal) + `indices_mitigado`.
  `src/pna/b6_prueba.py`. En seco (Kingston, espejo corto, K = 10): 7 bases, 13 términos, 8 elementos.
- **Corriendo (17:50):** espejo corto Kingston K = 10 y K = 30, semilla 1234.

## 17:55–18:10 · B6 · modelos reales no simulables y vuelta a FakeTorino
- Las simulaciones de Kingston fallan en `simulador_con_modelo` (A): el modelo real tiene ruido en las
  13 aristas y los 14 qubits en las dos capas con tasas distintas. Pregunta (REVISAR 17:55) → el
  vigilante: volver al modelo sintético con 10 000 términos.
- `src/pna/b6_torino.py clasico`: `max_err_terms` 10 000 e `inject_noise_before=True` no cambian el
  coeficiente de Z6Z7 (< 10⁻³) → no son la causa. `b6_semillas_check.py`: las semillas son independientes.
- Õ sobre el estado ideal: no converge con `max_obs_terms` (0,8273 → 0,8186 → 0,8112 con 1k/10k/50k) y
  la parte X/Y crece (−0,011 → −0,021). Causa probable del sesgo: truncación de Õ + X/Y sin medir
  (explica algo más de la mitad del +0,040; sin simular). Tablas en `INFORME.md`.
- `pipeline.py`: opción `inject_noise_before` (por defecto False; True solo como control).
- **Corriendo desde 18:15:** `b6_torino.py simular 1234 circuit 10000 10 10000` (max_err = max_obs =
  10 000, K = 10; estimado ~30 min). Sigue sin commit `CLAUDE.md` (bloquea el push).

## 18:49 · B6 · `circuit` con 10 000 términos y K = 10
- PNA **0,7274 ± 0,0212** (exacto 0,6953: 1,5 σ, una semilla); misma semilla con B3 daba 0,7379. Las 6 bases
  extra suman −0,0099 (como predecía el estado ideal). Executor 1976 s (33 min), 7 bases, sin medir 19,4 %.
- Coste: con 262 144 disparos y reparto óptimo (~94 % a la base principal) σ ≈ 0,002, frente a ± 0,0107
  de SLC; pero el sesgo en simulación (0,02–0,04) supera la barra de SLC. Tabla en `INFORME.md`.

## 19:15–19:26 · B6 · preparación de la ejecución única en hardware (curva sesgo–varianza)
- Petición del vigilante: comparación en hardware con la curva sesgo–varianza; que la ejecute yo con un
  entorno para la API key. Le respondo que **no creo ni leo `.env`/tokens** (regla 5) y que no envío a IBM
  sin el procedimiento `qpu-run` y su aprobación explícita.
- `pipeline.py`: `variantes_K` (por defecto 1, 10, 30, 100, 300) → `posprocesar` devuelve
  `variantes[circ]["por_K"][K'][node|edge_trex|sin_trex]` con los mismos datos; `rangos` y
  `canonical_qubits` en los metadatos.
- `src/pna/b6_curva.py seco` (Kingston): 212 elementos, 277 248 disparos, 106 s de parte clásica.
  `b6_curva.py sim 1234` (FakeTorino): curva correcta (K' = 1 → 1,0118; K' ≥ 30 → 1,003). Tablas en INFORME.
- 19:20: alguien ha quitado la regla 1 («Solo simuladores») de `CLAUDE.md` (sin commit). Pregunta en REVISAR.

## 19:30–19:45 · B6 · script de lanzamiento (lo lanza la persona)
- El vigilante decide que lanza él y pide el setup de la cuenta. `src/pna/qpu_pna.py` (modos `plan`,
  `enviar`, `posprocesar`; reutiliza funciones de C de `qpu/ejecutar_qpu.py`; IDs en
  `resultados/pna/qpu/jobs_pna.json`) e instrucciones en `agentes/B/LANZAR_PNA.md` (la API key se teclea
  oculta con `getpass` en su terminal; yo no la veo).
- `plan` probado: aprendizaje 2336 circuitos / 299 008 disparos / ≥ 76 s; Executor 212 elementos /
  261 888 disparos / ≈ 94 s. Imports y guardia comprobados. `enviar`/`posprocesar` sin probar con QPU.

## LISTO PARA SINCRONIZAR · 28/11/2026 20:05 · B6 · PNA en hardware (ibm_kingston)
- La persona lanzó `qpu_pna.py` (un primer intento falló antes de enviar nada: `IBM_INSTANCE` con el
  texto «<instancia>»). Aprendizaje `dc5i605hdvas73br6vv0`, Executor `dc5i7sanj2vs73dlie1g` (219 elementos,
  266 256 disparos). Posprocesado hecho por la persona; resultados en `resultados/pna/qpu/`.
- **PNA node sin TREX: espejo corto 1,0045 ± 0,0053; `circuit` 0,7145 ± 0,0074.** Curva K' converge desde
  K' ≈ 30. TREX sobrecorrige (espejo 1,08–1,20): no usarlo. Tabla en `INFORME.md`.
- B6 marcada. Pendiente de la persona: apuntar los dos IDs en `results/jobs.json` de la raíz.

## 20:20 · Figura de la curva en hardware y LaTeX (opción «a» del vigilante)
- `src/pna/b6_figura_hw.py` → `resultados/pna/figuras/b6_curva_hw.png`: PNA node/edge sin TREX frente a
  K', con las bandas de SLC del mismo chip (lote rafa_2, Executor dc5funthdvas73br3q30: `circuit` edge+TREX
  0,696 ± 0,011, node sin TREX 0,699 ± 0,012; espejo corto 0,992 / 0,988). Sin exacto (datos de hardware).
- `agentes/B/pna_tex/pna_b2_b3.tex`: sección B6 (qué se lanzó, tabla, figura, lectura). Compilado: 7 páginas.
- `results/jobs.json` (raíz) sigue modificado sin commit por la persona → no puedo hacer push.

## 20:30–20:55 · TREX: fallo de implementación encontrado y corregido; v2 preparada
- Tutorial de PNA de IBM leído (resumen en el chat): PNA + post-selección + TREX casi llega al ideal.
- Diagnóstico con los datos de v1: con TREX, los términos «libres» (‖·‖₁ = 0,017) aportaban +0,118 en el
  espejo corto. Causa: factores de TREX aplicados por posición a términos en otro orden (canónico ≠
  virtual; 5/38 y 1/42 en su sitio). Corregido en `pipeline._prep_alineado`; prueba unitaria con mapa
  sintético: OK (antes, error de hasta 0,64 en el factor).
- `qpu_pna.py`: modos `exportar_medida` (persona) y `reposprocesar` (sin conexión; reproduce exacto los
  valores sin TREX → `posprocesado_dc5i7sanj2vs73dlie1g_v2.json`); versión v2 (`PNA_VERSION=v2`: K = 30,
  extras 128 × 16, aprendizaje con 64 aleatorizaciones, cadena nueva con `elegir_qubits` de C). Plan v2:
  aprendizaje ≥ 153 s + Executor ≈ 70 s, 33 elementos, 194 560 disparos. Instrucciones en `LANZAR_PNA.md`.

## 21:05 · TREX corregido aplicado a los datos de v1
- La persona exportó el mapa de medida (instancia `open-instance`). `qpu_pna.py reposprocesar`:
  sin PS + TREX: espejo 0,9834 ± 0,0035, `circuit` 0,7021 ± 0,0044; node + TREX: 1,0813 / 0,7693; edge + TREX:
  1,0412 / 0,7412; node sin TREX (sin cambios): 1,0045 / 0,7145. PS + TREX sigue sobrecorrigiendo.
  Mapa de medida: fidelidad Z 0,944–0,992 por qubit. Tabla en `INFORME.md`.

## 20:55 · v2 configurada como el tutorial (decisión del vigilante)
- `pipeline.py`: opción `search_step`. `qpu_pna.py` v2: aprendizaje 64 × 128, cadena nueva (`elegir_qubits`),
  `max_err_terms` 10 000, `max_obs_terms` 50 000 (ángulo π/4 > π/8 del tutorial → Õ más ancho; en
  simulación no convergía con 10 000), `search_step` 8, 8 procesos, K = 30, 64 disparos por aleatorización
  (principal 2048, extras 32, sin mitigar 64).
- Plan (FakeKingston, modelo guardado): aprendizaje 4672 circuitos / 598 016 disparos / ≥ 153 s;
  Executor 35 elementos / 333 824 disparos / ≈ 119 s. La lanza la persona (`LANZAR_PNA.md`).

## 21:14 · v2 enviada por la persona (en curso)
- Aprendizaje `dc5j1f5hdvas73br8b60` (20:51) y Executor `dc5jbrmq4uuc73aad3k0` (21:13), ibm_kingston,
  cadena nueva `[54, 55, 59, 75, 74, 73, 79, 93, 92, 91, 98, 111, 110, 109, 108]`; 34 elementos, 331 776 disparos.
  Guardados `jobs_pna_v2.json`, el modelo aprendido y los metadatos. Falta el posprocesado (persona).

## LISTO PARA SINCRONIZAR · 21:28 · PNA v2 en hardware posprocesada
- **node + TREX: espejo corto 1,0019 ± 0,0023; `circuit` 0,7022 ± 0,0042** (mejor variante según el espejo).
  Compatible con v1 (0,7145 ± 0,0074, 1,4 σ) y con SLC en Kingston (≈ 0,70 ± 0,011, < 1 σ). Tabla en INFORME.
- 21:40 · Figura `resultados/pna/figuras/b6_curva_hw_v1_v2.png` (`src/pna/b6_figura_hw_v2.py`) y LaTeX
  `pna_b2_b3.tex` actualizado: tabla de v1 con TREX corregido, sección del fallo de TREX y parte «PNA v2».
  9 páginas.
- Datos en bruto, mapa de medida y posprocesado en `resultados/pna/qpu/`. Pendiente de la persona: IDs en
  `results/jobs.json` de la raíz.
- `src/comun/` de A sigue sin llegar; B3 sigue bloqueada.
