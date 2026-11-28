# Prompt para lanzar el bucle

Pega el prompt que toque **tal cual** en la caja de mensajes de la app de Claude (pestaña Code),
con la sesión abierta en esta carpeta. Al no llevar intervalo, `/loop` deja que Claude marque su
propio ritmo.

Las horas solo están en `CLAUDE.md`, sección 0. Si lanzas el bucle otro día o a otra hora,
cámbialas allí; los prompts no hace falta tocarlos.

## Modo de un solo agente

```
/loop Eres el agente autónomo del reto 4 «Noise Busters». Lee CLAUDE.md entero y síguelo al pie de la letra, sobre todo la sección 0 (horario), la 2 (reglas), la 4 (protocolo de cada vuelta) y la 8 (dudas). En cada vuelta: mira la hora con `date`, lee PROGRESO.md y TAREAS.md, haz la siguiente tarea pendiente del núcleo (T0, T1, T4, T5, T6, T8, T9, en ese orden; T2, T3 y T7 solo con el núcleo hecho), verifícala ejecutándola, actualiza TAREAS.md, PROGRESO.md e INFORME.md y haz un commit local. Nunca uses hardware real, nunca llames a check_result, nunca hagas git push y nunca adivines ni supongas nada: ante cualquier duda, para, pregunta en el chat empezando por «PREGUNTA:», apúntala como PENDIENTE en REVISAR.md y espera la respuesta antes de seguir (CLAUDE.md, sección 8); mientras haya una pregunta pendiente, no avances con ninguna tarea. Desde la hora de cierre de CLAUDE.md haz solo la tarea T9; al llegar a la hora límite, haz el último commit y detén el bucle.
```

## Modo multiagente (uno por portátil; ver `GUIA_MULTIAGENTE.md`)

Cambia `<X>` por la letra del agente de ese portátil (A, B, C o D) en los **tres** sitios donde
aparece.

```
/loop Eres el agente <X> del reto 4 «Noise Busters», en modo multiagente. Lee CLAUDE.md entero (sobre todo las secciones 0, 2, 4, 7 y 8), INTERFAZ.md y agentes/<X>/AGENTE.md, y síguelos al pie de la letra. En cada vuelta: mira la hora con `date`, comprueba con `git status` que estás en la rama de tu AGENTE.md, lee agentes/<X>/PROGRESO.md y tu AGENTE.md, haz tu siguiente tarea pendiente, verifícala ejecutándola, marca la tarea en tu AGENTE.md, actualiza agentes/<X>/PROGRESO.md e INFORME.md y haz un commit local. Escribe solo en tus carpetas de INTERFAZ.md. Nunca uses hardware real, nunca llames a check_result, nunca hagas git push, pull ni merge y nunca adivines ni supongas nada: ante cualquier duda, para, pregunta en el chat empezando por «PREGUNTA:», apúntala como PENDIENTE en tu REVISAR.md y espera la respuesta antes de seguir (CLAUDE.md, sección 8); mientras haya una pregunta pendiente, no avances con ninguna tarea. Desde la hora de cierre de CLAUDE.md haz solo tu tarea de cierre; al llegar a la hora límite, haz el último commit y detén el bucle.
```

### Agente B con push a su rama (excepción de la regla 7 de `CLAUDE.md`)

```
/loop Eres el agente B del reto 4 «Noise Busters», en modo multiagente. Lee CLAUDE.md entero (sobre todo las secciones 0, 2, 4, 7 y 8), INTERFAZ.md y agentes/B/AGENTE.md, y síguelos al pie de la letra. En cada vuelta: mira la hora con `date`, comprueba con `git status` que estás en la rama de tu AGENTE.md, lee agentes/B/PROGRESO.md, agentes/B/REVISAR.md y tu AGENTE.md, haz tu siguiente tarea pendiente, verifícala ejecutándola, marca la tarea en tu AGENTE.md, actualiza agentes/B/PROGRESO.md e INFORME.md, haz un commit local y, con `git status` limpio, sube tu rama con la orden exacta `git push origin agente-b-pna`. Escribe solo en tus carpetas de INTERFAZ.md. Nunca uses hardware real, nunca llames a check_result, nunca hagas ningún otro push (otra rama, main, upstream u opciones extra), ni pull ni merge, y nunca adivines ni supongas nada: ante cualquier duda, para, pregunta en el chat empezando por «PREGUNTA:», apúntala como PENDIENTE en tu REVISAR.md y espera la respuesta antes de seguir (CLAUDE.md, sección 8); mientras haya una pregunta pendiente, no avances con ninguna tarea. Desde la hora de cierre de CLAUDE.md haz solo tu tarea de cierre; al llegar a la hora límite, haz el último commit, súbelo y detén el bucle.
```
