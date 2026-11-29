"""Imprime, separados por comas, los qubits de ibm_kingston que ya ha usado alguna ejecución (lotes de SLC y PNA).
Sirve para QPU_EXCLUIR_QUBITS y forzar una cadena nueva (REGLA_HERMANOS.md: «cadena distinta de todas las anteriores»).

Uso (desde reto4/):  QPU_EXCLUIR_QUBITS="$(.venv/bin/python qpu/qubits_usados.py)" ...
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BACKEND = sys.argv[1] if len(sys.argv) > 1 else "ibm_kingston"

usados = set()
rutas = [*(RAIZ / "resultados" / "qpu" / "lote").glob("*/jobs.json"), *(RAIZ / "resultados" / "pna" / "qpu").glob("jobs_pna*.json"),
         *(RAIZ / "qpu").glob("jobs*.json")]
for ruta in rutas:
    d = json.loads(ruta.read_text(encoding="utf-8"))
    for clave in ("aprendizaje", "executor"):
        e = d.get(clave) or {}
        if e.get("backend") == BACKEND and e.get("layout"):
            usados |= set(e["layout"])
print(",".join(map(str, sorted(usados))))
