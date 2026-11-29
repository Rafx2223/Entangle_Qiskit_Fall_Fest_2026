# Guion de la presentación (borrador de 7 diapositivas, 5 minutos)

Texto de cada diapositiva y notas del orador, extraído de la presentación en claude.ai. Las capturas están en `diapositivas_borrador/` (fuentes aproximadas).

## Diapositiva 1 · cover

- Qiskit Fall Fest Madrid 2026 · Reto 4 · Noise Busters
- ⟨Z₆Z₇⟩ en hardware real de IBM
- 0,693 ± 0,003
- Circuito de Ising de 15 qubits con 8 pasos de Trotter, medido en ibm_kingston. Exacto: 0,6953. Regla fijada antes de los datos y confirmada con 2 ejecuciones nuevas esta mañana.
- Equipo Qversed · Rafael Ruiz, Miguel Álvarez, Daniel Fernández, Marcos Herrero, Paulo Reis, Sol Vázquez y Carlos Herranz

**Notas del orador:** 0:00–0:20. Empezar por el resultado: 0,693 más o menos 0,003 en hardware real, frente a un exacto de 0,695, con una regla escrita antes de ver los datos y confirmada esta mañana con dos ejecuciones nuevas. Anunciar la historia: cómo llegamos, el 100 que conseguimos y que nosotros mismos refutamos, y lo que aprendimos al refutarlo.

## Diapositiva 2 · metodo

- El reto y cómo lo atacamos
- Dos métodos, agentes de IA y reglas previas
- El reto
- Estimar ⟨Z₆Z₇⟩ de un circuito fijo: Ising transversal, 15 qubits, 8 pasos de Trotter. Nota 100 si el error es ≤ 0,001; 0 si es ≥ 0,1.
- Dos métodos
- SLC (PEC con conos de luz) y PNA (absorción del ruido propagado), los dos sobre un modelo de ruido Pauli-Lindblad aprendido en cada ejecución.
- Cómo trabajamos
- Agentes de Claude Code en paralelo: A en SLC, B en PNA y C en los scripts de QPU. Cada envío a hardware lo aprobó una persona.

**Notas del orador:** 0:20–0:50. El reto: un circuito fijo de 15 qubits; la nota depende solo del error frente al exacto. Usamos dos métodos independientes que comparten la idea de aprender el ruido del chip y deshacerlo. Trabajamos con agentes de IA en paralelo, pero con dos barreras: ninguna ejecución en hardware sin aprobación humana y nunca usar el exacto para elegir. Las reglas de combinación se escribieron antes de ver los datos.

## Diapositiva 3 · viaje

- Qué dieron los datos
- La mitigación lleva el valor de 0,55 a 0,69
- [Figura: Valor de ⟨Z₆Z₇⟩ en cada ejecución: sin mitigar 0,53–0,59; SLC y PNA mitigados en torno a 0,69; exacto 0,695]
- 0,53–0,59
- Hardware sin mitigar
- 0,6874 y 0,6875
- SLC y PNA, con las variantes validadas: coinciden
- 0,6953
- Valor exacto (Statevector)

**Notas del orador:** 0:50–1:25. Sin mitigar, el hardware da entre 0,53 y 0,59. Con 12 ejecuciones mitigadas nos acercamos a 0,69. Lo importante: dos métodos distintos, SLC y PNA, una vez validadas sus variantes, dan prácticamente el mismo número. Queda un hueco de unas 0,008 con el exacto, y el resto de la charla es cómo lo entendimos.

## Diapositiva 4 · arbitro

- Cómo elegir la variante
- El espejo no sirve de árbitro; los hermanos sí
- [Figura: Espejo frente a circuito en las 9 ejecuciones de SLC, correlación r = 0,15]
- Espejo frente a circuito: r = 0,15. El control habitual no predice el error del circuito.
- [Figura: Sesgo de cada variante medido en circuitos hermanos con respuesta conocida; PNA con TREX sesgado +0,031]
- Hermanos con respuesta conocida. TREX infla PNA en +0,031, justo la variante que elegía el espejo.

**Notas del orador:** 1:25–2:15. El control estándar es el espejo: el circuito hacia delante y hacia atrás, que debería dar 1. En nuestros datos no predice el circuito: correlación 0,15. Y nos llevó a elegir la variante de PNA más sesgada. La solución fueron los hermanos: el mismo circuito con otro ángulo, mismas capas y mismo ruido, pero con respuesta calculable. Son un conjunto de validación dentro del propio trabajo en hardware.

## Diapositiva 5 · refutado

- El 100 puesto a prueba
- Una corrección global dio 100 y no se reprodujo
- [Figura: Sesgo de los hermanos frente al ángulo en las 4 ejecuciones con hermanos: cambia de una cadena a otra]
- −0,010 ± 0,003
- Sesgo de los hermanos en las cadenas originales. Corregido: 0,6953, nota 100
- +0,006 ± 0,004
- El mismo sesgo en dos cadenas nuevas, con la prueba fijada antes
- 3,2σ
- No se reproduce: el sesgo es de cada cadena, no del chip

**Notas del orador:** 2:15–3:05. Con los hermanos medimos un sesgo común de −0,010 y, al corregirlo, salió exactamente el exacto: nota 100. Pero esa corrección la decidimos conociendo ya la respuesta, así que la pusimos a prueba: escribimos los criterios antes, gastamos una cuenta nueva en dos cadenas nunca usadas y el sesgo salió +0,006. Diferencia de 3,2 sigmas: la corrección global no se reproduce. El sesgo no es del chip, cambia de una cadena a otra.

## Diapositiva 6 · final

- Lo que aprendimos al fallar
- Corregir cada ejecución con sus propios hermanos
- [Figura: Cada ejecución antes y después de corregirla con sus hermanos; la dispersión baja de χ²/gl 2,1 a 0,91]
- El control habitual engañó; los circuitos con respuesta conocida, no. El sesgo es de cada ejecución y de su modelo de ruido.
- 0,694 ± 0,004
- Media de las 4 ejecuciones corregidas (anoche). Nota 91,7
- χ²/gl 2,1 → 0,91
- Tras corregir, las ejecuciones concuerdan: una prueba que no usa el exacto
- Confirmado hoy
- 2 ejecuciones nuevas con la regla fijada antes: frente al exacto, χ² 8,5 → 1,7. Valor: 0,6934 ± 0,0033

**Notas del orador:** 3:05–3:55. Si el sesgo es de cada ejecución, los hermanos de esa misma ejecución deberían medirlo. Al corregir cada ejecución con los suyos, las cuatro pasan a concordar entre sí: chi cuadrado reducido de 2,1 a 0,91, y eso no usa el exacto. Resultado: 0,694 más o menos 0,004, nota 91,7. Esta corrección la decidimos a posteriori, así que esta mañana la pusimos a prueba con dos ejecuciones nuevas y la regla escrita antes: se cumple, y en esas ejecuciones el desacuerdo con el exacto baja de un chi cuadrado de 8,5 a 1,7 al corregir. El valor de la regla con las seis ejecuciones es 0,6934 más o menos 0,0033.

## Diapositiva 7 · aplicacion

- Aplicabilidad
- ¿Para qué sirve fuera del hackathon?
- Quién tiene esta pregunta
- BasQ · IBM-Euskadi, San Sebastián
- Heron de 156 qubits, como ibm_kingston. Cristal de tiempo 2D con 144 qubits (DIPC y CFM-MPC, 2026). Unas 30 empresas con acceso, entre ellas Iberdrola.
- IBM y Algorithmiq (2026)
- Medir observables sin verificación clásica: validar el resultado es validar el modelo de ruido. El Advantage Tracker exige barras de error rigurosas.
- Lo que medimos esta mañana (regla fijada antes)
- El error del modelo cambia
- En una cadena es sistemático; en otra, reaprender lo mueve 10σ
- Corregir en la misma ejecución
- Confirmado fuera de muestra: χ² frente al exacto 8,5 → 1,7
- Clifford no basta
- C4 refutado (p = 0,012): no sustituyen a los cercanos
- Conclusión práctica: ni fiarse de un aprendizaje ni reaprender lo arregla: hay que validar cada modelo dentro del mismo trabajo. Para escalar, hermanos casi Clifford y varias cadenas en paralelo (la QPU se cobra por disparo).

**Notas del orador:** 3:55–5:00. ¿Para qué sirve esto fuera del hackathon? Cualquier grupo que mida observables con mitigación basada en un modelo de ruido tiene nuestra misma pregunta cuando ya no hay simulación clásica: ¿cómo sé que la mitigación acertó? Dos ejemplos reales. En San Sebastián, BasQ tiene el primer IBM Quantum System Two de Europa, un Heron como el nuestro, y ya ha hecho un cristal de tiempo con 144 qubits. Y el artículo de IBM y Algorithmiq de este verano dice que validar el resultado se reduce a validar el modelo de ruido. Esta mañana lo pusimos a prueba con una regla escrita antes y dos ejecuciones nuevas. Primero: el error del modelo aprendido cambia. El hermano en rx = pi lo mide con mucha precisión: en una cadena el error es sistemático, sale igual con un aprendizaje nuevo y media hora después; en la otra, volver a aprender el modelo cinco minutos después lo cambia en 10 sigmas y mueve el objetivo 0,08. Segundo: corregir con los hermanos de la misma ejecución funciona fuera de muestra. Tercero: los hermanos Clifford no sustituyen a los cercanos; la prueba los refuta. Así que para escalar hacen falta hermanos casi Clifford, calculables dentro del cono de luz, y varias cadenas en paralelo. Así que ni fiarse de un aprendizaje ni reaprender lo arregla: hay que validar cada modelo dentro del mismo trabajo. La inyección de sesgo no dio señal y lo decimos. Cierre: no nos quedamos con el 100; intentamos refutarlo, y lo que aprendimos al fallar es lo que se puede llevar a otros problemas.
