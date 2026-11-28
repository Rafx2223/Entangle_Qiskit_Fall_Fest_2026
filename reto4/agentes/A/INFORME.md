# INFORME · agente A

## Configuración recomendada

(pendiente)

## Resultados en simulador

| Estrategia | Backend falso | Valor espejo (ideal 1) | Valor `circuit` | \|error\| vs exacto | Desv. típica (semillas) | γ o sobrecoste | Disparos totales | Tiempo de QPU estimado | Notas |
|---|---|---|---|---|---|---|---|---|---|

## Preparación común (A2)

- Layout FakeTorino (nivel 3): `[60, 61, 62, 63, 73, 82, 81, 80, 92, 99, 100, 101, 102, 103, 93]`.
- 2 capas únicas de CZ (7 CZ, 14 qubits cada una) + caja de medidas; `circuit` y espejo comparten
  las mismas refs. Referencia exacta del espejo: 1,000000 (solo calibrar).

## Modelo de ruido inyectado (A3)

- Despolarizante por CZ (opción 1, receta en `resultados/comun/modelo_ruido_FakeTorino.json`):
  105 tasas no nulas por capa, γ por capa 1,064 y 1,069.
- Sin mitigar con el modelo inyectado (Aer, 10 000 disparos, 1 semilla): espejo 0,7190 ± 0,0039;
  `circuit` 0,6162 ± 0,0021. Validado con muestreo independiente (0,003 σ).

## Riesgos al pasar a la QPU real

- (provisional) La convención de índices locales del modelo aprendido en hardware no está
  comprobada sin QPU; ver `PROGRESO.md`, A2.
