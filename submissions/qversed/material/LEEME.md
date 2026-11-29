# Material para hacer las diapositivas · Qversed (reto 4, Noise Busters)

Todo lo necesario para montar la presentación de 5 minutos: cifras clave, la historia en orden, qué dice cada figura y
los datos por ejecución. El README de la carpeta de arriba tiene el detalle técnico completo.

| Archivo | Qué es |
| --- | --- |
| `../README.md` | Descripción completa: método, resultados, pruebas de esta mañana, reproducción, IA usada |
| `../figuras/f1…f8` | Las 8 figuras en PNG (200 dpi), con comas decimales |
| `GUION.md` | Texto y notas del orador de un borrador de 7 diapositivas (5 min) |
| `diapositivas_borrador/` | Capturas de ese borrador, como referencia de maquetación (fuentes aproximadas) |
| `datos_por_ejecucion.csv` | Una fila por ejecución de SLC: valor, error, espejo, sesgos de los hermanos y valor corregido |
| `../../../reto4/qpu/REGLA_HERMANOS.md` | Todas las reglas, escritas antes de los datos (con hora y commit) |

## Cifras clave (para la portada y el cierre)

- **Resultado:** ⟨Z₆Z₇⟩ = **0,6934 ± 0,0033** (regla fijada antes; 6 ejecuciones corregidas). Exacto: 0,6953.
- **Sin mitigar:** 0,53–0,59 → mitigado ≈ 0,69 (la mitigación recupera ~95 % del hueco).
- **Grader:** 91,7 con 0,6936 (noche del 28). Mejor nota: 100 con una corrección global que después **no se reprodujo**.
- **Hardware:** 18 ejecuciones en ibm_kingston e ibm_fez (33 trabajos), 5+2 cuentas del plan Open; coste real de una
  ejecución completa: 4,25 min (aprendizaje 1,44 + Executor 2,81).
- **Equipo:** agentes de Claude Code en paralelo (A: SLC, B: PNA, C: scripts de QPU) + integrador; cada envío a hardware
  aprobado por una persona.

## La historia en 8 pasos

1. **Dos métodos, un modelo de ruido aprendido.** SLC (PEC con conos de luz) y PNA, sobre Pauli-Lindblad. → F1
2. **El control habitual engaña.** El espejo (circuito hacia delante y hacia atrás) no predice el circuito (r = 0,15) y
   eligió la variante más sesgada. → F3
3. **Hermanos: el mismo circuito con otro ángulo y respuesta calculable.** Eligen bien la variante; SLC y PNA coinciden
   (0,6874 y 0,6875). TREX infla PNA +0,031. → F4
4. **El 100 que refutamos.** Una corrección global dio 100; en dos cadenas nuevas no se reprodujo (3,2σ): el sesgo es
   de cada ejecución. → F5, F2
5. **Corrección por ejecución.** Corregir cada ejecución con sus propios hermanos: χ²/gl 2,06 → 0,91. → F6
6. **Confirmado esta mañana, con regla fijada antes.** En 2 ejecuciones nuevas, el χ² frente al exacto baja de 8,5 a 1,7.
   Valor final 0,6934 ± 0,0033. → F7 (derecha)
7. **Los Clifford no bastan para escalar.** C4 refutado (p = 0,012): calibrar en puntos Clifford no sustituye a los
   hermanos cercanos. → F7
8. **¿De dónde viene el error del modelo?** En una cadena es sistemático (sale igual con aprendizaje nuevo y 30 min
   después); en otra, volver a aprender lo cambia 10σ y mueve el objetivo 0,08. **Hay que validar cada modelo dentro del
   mismo trabajo.** → F8

Lo que no salió y se dice: la inyección de sesgo (modelo al 70 %) no tuvo señal; el sesgo inducido fue ~3 veces menor de
lo estimado.

## Qué dice cada figura (título = mensaje)

| Figura | Mensaje |
| --- | --- |
| F1 `f1_viaje_del_valor.png` | La mitigación lleva ⟨Z₆Z₇⟩ de 0,55 a ~0,69 |
| F2 `f2_notas_grader.png` | Las 9 notas del grader: de 29,6 a 91,7; el 100 vino de una corrección que no se reprodujo |
| F3 `f3_espejo_vs_circuito.png` | El espejo no predice el circuito (r = 0,15) |
| F4 `f4_variantes_hermanos.png` | Los hermanos eligen la variante; TREX infla PNA (+0,031) |
| F5 `f5_sesgo_por_cadena.png` | El sesgo cambia de una cadena a otra; la corrección global no se reproduce |
| F6 `f6_correccion_por_ejecucion.png` | Corregir cada ejecución con sus hermanos hace que concuerden (χ²/gl 2,1 → 0,91) |
| F7 `f7_prueba_final.png` | Esta mañana: el error del modelo cambia por ejecución (hermano π); Clifford ≠ cercanos |
| F8 `f8_deriva.png` | Origen del error: sistemático en una cadena; en otra, reaprender lo cambia 10σ |

## Para el premio de aplicabilidad

- **Quién tiene este problema:** BasQ (IBM Quantum System Two de San Sebastián, Heron de 156 qubits, ~30 empresas) e
  IBM + Algorithmiq (*Observable Estimation in the Absence of Classical Verification*, arXiv:2607.25998: «validar el
  resultado es validar el modelo de ruido»).
- **Qué aportamos:** la medida en hardware de cómo falla el modelo aprendido (sistemático por cadena + variable entre
  aprendizajes), que los controles Clifford no bastan (frente a Kim et al. 2023 y CDR) y una validación barata dentro
  del mismo trabajo (2–4 hermanos).
- **Comparación clásica:** con 15 qubits gana Statevector; el valor está en el protocolo para cuando el objetivo ya no
  sea verificable. Para escalar: hermanos casi Clifford y varias cadenas en paralelo (la QPU se cobra por disparo).

Notas del CSV: `V_K_corregido` usa el punto medio de los hermanos 3π/16 y 5π/16; `sesgo_pi_clifford` es el valor
mitigado del hermano rx = π menos 1. Las figuras se regeneran con los scripts de `reto4/analisis/` (ver README).
