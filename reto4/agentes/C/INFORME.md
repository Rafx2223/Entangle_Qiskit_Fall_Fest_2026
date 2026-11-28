# INFORME · agente C

## Configuración recomendada (C6, final)

Lo que lanza `qpu/ejecutar_qpu.py` con `DRY_RUN = False` (por defecto, confirmado por el integrador):

- **Backend:** el Heron menos ocupado con puertas fraccionarias (`least_busy(..., use_fractional_gates=True)`).
- **Cadena:** `qpu/elegir_qubits.elegir_cadena` con las calibraciones del día; se fija en `qpu/jobs.json`.
- **Aprendizaje:** NoiseLearnerV3 con 32 aleat. × 128 disparos, profundidades [1, 2, 4, 8] y
  `bit_flip_checks.post_circuit` (edge, rx); 2 capas únicas más TREX (las comparten `circuit` y el
  espejo corto).
- **Executor (un solo trabajo):** SLC (A) y PNA (B) reales sobre `circuit` y el espejo corto (4+4
  pasos), mitigado y sin mitigar; **16 disparos × 4096 aleatorizaciones** (el sin mitigar de PNA, 512,
  el valor por defecto de B); espejo completo desactivado (`INCLUIR_ESPEJO_COMPLETO = False`).
- **Elección:** criterio del integrador con el espejo corto (`posprocesar.py`, bloque 3).

### Presupuesto de QPU final (DRY_RUN con SLC y PNA reales, `plan_20261128_163234.json`)

| Trabajo | Circuitos | Disparos | Fórmula propia (cota inferior) | Atajo IBM (2 s + 0,00035 s/ejecución) |
|---|---|---|---|---|
| NoiseLearnerV3 | 2336 | 299 008 | 76 s | 107 s |
| Executor (8 elementos; PNA sin mitigar con 512 aleat.) | 25 600 | 409 600 | 105 s | 145 s |
| **Total** | 27 936 | 708 608 | **181 s (3,0 min)** | **≈ 252 s (4,2 min ≈ 4,2 RU)** |

Presupuesto: 450 s de los ~10 min por cuenta → margen ≈ 198 s con el atajo IBM. Si el aprendizaje
cuesta más de lo previsto, `comprobar_presupuesto` recalcula con su uso real y propone menos
aleatorizaciones antes de enviar el Executor. Cifras con las duraciones de FakeTorino; en la QPU se
recalculan con las del backend real.

### Cadena de 15 qubits (C2, `qpu/elegir_qubits.py`)

Coste `8·Σ −ln(1−e_CZ) + Σ −ln(1−e_lect)` (decidido por el vigilante), búsqueda exhaustiva.
En la QPU real se recalcula con las calibraciones del día.

| Backend falso | Cadena | Coste | Fidelidad estimada e^(−coste) | e_CZ máx | e_lect máx |
|---|---|---|---|---|---|
| FakeTorino | 60-61-62-63-73-82-81-80-92-99-100-101-102-103-93 | 0,727 | 0,483 | 0,0048 | 0,054 |
| FakeFez | 140-141-142-143-136-123-124-125-126-127-137-147-146-145-144 | 0,458 | 0,632 | 0,0040 | 0,0166 |
| FakeMarrakesh | 5-6-7-8-9-10-11-12-13-14-15-19-35-34-33 | 0,302 | 0,739 | 0,0036 | 0,0098 |

### Histórico: plan de QPU de C3 (DRY_RUN con FakeTorino y sustitutos, antes de los pipelines reales)

| Trabajo | Circuitos | Disparos | Tiempo de QPU estimado |
|---|---|---|---|
| NoiseLearnerV3 (32 aleat. × 128 disparos, profundidades [1, 2, 4, 8], post_circuit edge/rx; 2 capas + TREX) | 2336 | 299 008 | ≥ 76 s |
| Executor (12 elementos × 128 aleat. × 64 disparos: SLC y PNA sustitutos, mitigado y sin mitigar, sobre circuit, espejo y espejo corto; INTERFAZ v2) | 1536 | 98 304 | ≥ 25 s |
| **Total** | 3872 | 397 312 | **≥ 101 s (1,7 min)** |

Sin espejos (`INCLUIR_ESPEJO = INCLUIR_ESPEJO_CORTO = False`) el Executor baja a 4 elementos y el
total a ≥ 84 s. Cada espejo añade 4 elementos (≈ 8,4 s). La elección SLC/PNA se hace con el espejo
corto (INTERFAZ v2).

### Tabla para elegir disparos y aleatorizaciones (decisión del vigilante, 14:20)

Configuración por defecto desde las 14:20: espejo corto sí, espejo completo no (`circuit` y
`espejo_corto`, con mitigado y sin mitigar, en SLC y en PNA: 4 elementos por estrategia). Disparos
por aleatorización (`SHOTS_POR_ALEATORIZACION`, global) y aleatorizaciones (`NUM_RANDOMIZATIONS_SLC`,
`NUM_RANDOMIZATIONS_PNA`) son parámetros de `qpu/ejecutar_qpu.py`. **Los elige el integrador** con
esta tabla, que imprime el `DRY_RUN` (FakeTorino, `plan_20261128_144320.json`; aprendizaje de ruido
fijo: 76 s).

| Disparos/aleat. | Aleat./elemento | SLC | PNA | Total con aprendizaje |
|---|---|---|---|---|
| 4 | 256 | 1 s | 1 s | 78 s (1,3 min) |
| 4 | 1024 | 4 s | 4 s | 84 s (1,4 min) |
| 4 | 4096 | 17 s | 17 s | 109 s (1,8 min) |
| 16 | 256 | 4 s | 4 s | 84 s (1,4 min) |
| 16 | 1024 | 17 s | 17 s | 109 s (1,8 min) |
| 16 | 4096 | 67 s | 67 s | 210 s (3,5 min) |
| 64 | 256 | 17 s | 17 s | 109 s (1,8 min) |
| 64 | 1024 | 67 s | 67 s | 210 s (3,5 min) |
| 64 | 4096 | 268 s | 268 s | 611 s (10,2 min) |

Mezclar: aprendizaje + SLC de una fila + PNA de otra. Con el espejo completo se suman 2 elementos por
estrategia (+50 % en esas columnas). Cota inferior: no incluye el tiempo fijo por trabajo ni el
tiempo fijo por circuito, que no conocemos. Con pocos disparos y muchas aleatorizaciones puede dominar.
Las cifras se calculan con las duraciones de FakeTorino; en la QPU se recalculan con las del backend
real.

Fórmula: `t ≈ Σ disparos · (rep_delay + T_circuito)`, con rep_delay = 250 µs y T_circuito sacado de
las duraciones medianas de CZ, SX y medida del backend (detalle en `qpu/ejecutar_qpu.py`). Es una
cota inferior: no incluye el tiempo fijo por trabajo. Contraste: con la configuración del laboratorio
SLC da ≈ 3,2 min, y el cuaderno cita ~3 min. Los elementos del Executor cambiarán cuando lleguen los
pipelines de verdad: SLC reducirá γ y PNA puede necesitar varias bases de medida.

### Tiempo fijo (guía oficial de IBM, leída el 28/11)

La guía «Workload usage» da: 2 s por sub-trabajo + (rep_delay + duración del circuito) × ejecuciones;
atajo `2 + 0,00035·ejecuciones`. No documenta tiempo fijo por circuito ni por aleatorización. Con el
atajo, la tabla da entre 112 s (4 × 256) y 843 s (64 × 4096); el `DRY_RUN` imprime las dos columnas.
rep_delay en Heron: 250 µs. Uso en RU: 1 RU = 1 min de QPU. `dry_run` del servidor: no disponible en el
plan Open.

## Resultados en simulador

Pruebas de cableado (C5), no de precisión: con 4 aleatorizaciones los valores mitigados no significan
nada estadísticamente.

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|
| SLC real (A) + `circuit` y espejo corto | FakeTorino, cadena C2; simulador de A (MPS, solo el modelo de A) | corto, sin mitigar: 1,0000; mitigado: 1,5534 (4 × 1: = γ·1) | −0,90 ± 0,90 | sin sentido con 4 disparos | 1 semilla (1234) | γ espejo corto 1,55 (4 × 1) | 16 (SLC) + 16 (PNA sustituto) | — | `prueba_slc_real_20261128_153350`; preparación 216 s, simulación 27 s |
| **SLC (A) + PNA (B) reales**, `circuit` y espejo corto (C5 final) | igual | SLC 1,5534 (= γ·1); PNA 1,1587 ± 0,0005; sin mitigar 1,0000 | SLC +1,79; PNA +0,60 ± 0,60 | sin sentido con 4 disparos | 1 semilla (1234) | γ SLC espejo corto 1,55 | SLC 16; PNA 4 × 1 (mitigado) + 512 × 1 (sin mitigar, valor por defecto de B) | — | `prueba_slc_real_20261128_162346`, posprocesado `posprocesado_20261128_162946.json`; preparación 132 s, simulación 212 s (200 s el `circuit` sin mitigar de PNA, con 512 aleatorizaciones); el criterio de elección funciona (con 4 × 1 da AVISO, lo esperado) |

Los valores de las estrategias con estadística real son los de A y B (`agentes/A/INFORME.md` y
`agentes/B/INFORME.md`); C solo prueba el cableado de los scripts de QPU.

**Simulación con sustitutos y ruido de FakeTorino** (13:48–16:23): parada sin terminar por orden del
integrador, para liberar la CPU (≈ 55 000 s de CPU, sin resultados parciales: el Executor local no
guarda nada hasta acabar). `resultados/qpu/prueba_local_20261128_134840/ABORTADA.txt`.

## Riesgos al pasar a la QPU real

1. **La rama real no se ha ejecutado contra IBM.** Su lógica (envío, reutilización de job IDs, trabajos
   en ERROR o CANCELLED, comprobación del presupuesto, propuesta de menos aleatorizaciones) está probada
   con dobles locales en `qpu/prueba_flujo_qpu.py` (7 casos), y los codificadores de los dos trabajos
   los comprobó la revisión independiente.
2. **Índices del modelo aprendido.** Convenio comprobado en el código (samplomatic, NoiseLearnerV3, SLC,
   modelo de A), pero no con un resultado real. `comprobar_modelo_aprendido` lo verifica antes de enviar
   el Executor; si falla, para sin gastar más QPU.
3. **Tiempo de QPU.** Las estimaciones usan duraciones de FakeTorino y la fórmula de IBM, sin tiempo fijo
   por circuito (la guía no lo documenta); un trabajo grande puede partirse en sub-trabajos (+2 s cada
   uno). Mitigación: margen respecto a los 450 s y `comprobar_presupuesto` con el uso real del
   aprendizaje. El `dry_run` del servidor no está disponible en el plan Open.
4. **`job.usage()` puede tardar en estar disponible** (vale 0 hasta ser definitivo): el script reintenta
   y, si no llega, avisa y usa la estimación.
5. **Deriva de la calibración** si se reutiliza un aprendizaje antiguo: el script muestra la fecha del
   aprendizaje reutilizado; si es de horas antes, mejor borrar las entradas de `qpu/jobs.json` y repetir.
6. **PNA sin mitigar con 512 aleatorizaciones** (valor por defecto de B): el plan usa las formas reales
   del programa, pero la tabla del `DRY_RUN` escala todos los elementos con las mismas aleatorizaciones.
7. **Backend elegido por `least_busy`.** Solo entre los que admiten puertas fraccionarias; la cadena se
   recalcula con las calibraciones del día y queda fijada en `qpu/jobs.json` para el Executor.
8. **Elección SLC/PNA.** Criterio automático del integrador con el espejo corto; si ningún método es
   válido, AVISO y decide el integrador (plan B: línea base del Estimator).
