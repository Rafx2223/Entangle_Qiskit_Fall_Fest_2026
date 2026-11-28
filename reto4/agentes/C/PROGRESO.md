# PROGRESO · agente C

Una entrada por vuelta del bucle, la más reciente abajo: hora, tarea, qué se hizo, cifras,
archivos y siguiente paso. Cuando un commit deba llegar a los demás agentes, la entrada empieza por
`LISTO PARA SINCRONIZAR` e incluye el hash del commit.

## 2026-11-28 12:01 · C1 · Arranque
- Rama comprobada: `agente-c-qpu` (al día con `origin/agente-c-qpu`).
- `src/comprobar_entorno.py`: `Imports OK`, circuit profundidad 40 y 112 CZ, espejo ideal 1,000000,
  espejo ruidoso sin mitigar (FakeTorino, precisión 0,01) 0,6918 en 55 s → `ENTORNO OK`.
- Aún no existen `src/comun/`, `src/slc/pipeline.py` ni `src/pna/pipeline.py`: usaré sustitutos en
  `qpu/_sustitutos.py` cuando una tarea los necesite (C3).
- El directorio `.claude/` (permisos del kit, puesto por la persona) está sin seguir en git; no es
  carpeta mía, así que hago `git add` solo de mis carpetas para no incluirlo.
- Siguiente: C2 (`qpu/elegir_qubits.py`).
