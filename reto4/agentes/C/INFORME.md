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

Fórmula: `t ≈ Σ disparos · (rep_delay + T_circuito)`, con rep_delay = 250 µs y T_circuito sacado de
las duraciones medianas de CZ, SX y medida del backend (detalle en `qpu/ejecutar_qpu.py`). Es una
cota inferior: no incluye el tiempo fijo por trabajo. Contraste: con la configuración del laboratorio
SLC da ≈ 3,2 min, y el cuaderno cita ~3 min. Los elementos del Executor cambiarán cuando lleguen los
pipelines de verdad: SLC reducirá γ y PNA puede necesitar varias bases de medida.

## Resultados en simulador

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|

## Riesgos al pasar a la QPU real

(pendiente)
