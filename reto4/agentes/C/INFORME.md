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

## Resultados en simulador

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|

## Riesgos al pasar a la QPU real

(pendiente)
