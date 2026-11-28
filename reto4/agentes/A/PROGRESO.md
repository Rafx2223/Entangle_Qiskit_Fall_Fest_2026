# PROGRESO · agente A

Una entrada por vuelta del bucle, la más reciente abajo: hora, tarea, qué se hizo, cifras,
archivos y siguiente paso. Cuando un commit deba llegar a los demás agentes, la entrada empieza por
`LISTO PARA SINCRONIZAR` e incluye el hash del commit.

## 28/11/2026 ~12:20 · A1 · hecha

- Rama `agente-a-slc` creada desde `main` (permiso del vigilante, ver `REVISAR.md`).
- `.venv` con CPython 3.12.16 (gestionado por uv; el vigilante lo descargó/creó). Versiones
  comprobadas con `uv pip list`: coinciden con `requirements.txt` (qiskit 2.6.2, runtime 0.52.1,
  aer 0.18.4, samplomatic 0.21.0, slc 0.2.0, pna 0.2.0, utils 0.4.0, numpy 2.2.6, qc-grader 2026.11.3).
- `src/comprobar_entorno.py`: `ENTORNO OK`. Espejo ideal 1,000000; espejo ruidoso sin mitigar
  (FakeTorino) 0,6305 en 9,3 s.
- Ojo: el `.venv` **no tiene pip** (creado por uv sin `--seed`), así que
  `.venv\Scripts\python.exe -m pip install ...` no funciona. Si hace falta instalar algo, preguntaré.
- Regla de commits (vigilante): `git add` solo de `src/comun`, `src/slc`, `resultados/comun`,
  `resultados/slc`, `agentes/A`.
- Siguiente: A2 (código común).
