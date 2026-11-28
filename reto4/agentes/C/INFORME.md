# INFORME · agente C

## Configuración recomendada

(pendiente; se completa en C6)

### Cadena de 15 qubits (C2, `qpu/elegir_qubits.py`)

Coste `8·Σ −ln(1−e_CZ) + Σ −ln(1−e_lect)` (decidido por el vigilante), búsqueda exhaustiva.
En la QPU real se recalcula con las calibraciones del día.

| Backend falso | Cadena | Coste | Fidelidad estimada e^(−coste) | e_CZ máx | e_lect máx |
|---|---|---|---|---|---|
| FakeTorino | 60-61-62-63-73-82-81-80-92-99-100-101-102-103-93 | 0,727 | 0,483 | 0,0048 | 0,054 |
| FakeFez | 140-141-142-143-136-123-124-125-126-127-137-147-146-145-144 | 0,458 | 0,632 | 0,0040 | 0,0166 |
| FakeMarrakesh | 5-6-7-8-9-10-11-12-13-14-15-19-35-34-33 | 0,302 | 0,739 | 0,0036 | 0,0098 |

### Plan de QPU (C3, `qpu/ejecutar_qpu.py`, DRY_RUN con FakeTorino y sustitutos)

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

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|

## Riesgos al pasar a la QPU real

(pendiente)
