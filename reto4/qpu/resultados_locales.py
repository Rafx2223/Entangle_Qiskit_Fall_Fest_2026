"""Guardar y cargar en disco los resultados de la prueba local (C5), con el mismo acceso que los de
la QPU: `resultado_programa[i]["meas"]` y `resultado_aprendizaje[-1].to_pauli_lindblad_map()`.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from qiskit.quantum_info import QubitSparsePauliList
from qiskit_ibm_runtime.results.noise_learner_v3 import NoiseLearnerV3Result, NoiseLearnerV3Results


def guardar_aprendizaje(mapas, ruta):
    """`mapas`: lista de PauliLindbladMap en el orden de las instrucciones únicas aprendidas."""
    datos = []
    for mapa in mapas:
        terminos = [[etiqueta, [int(i) for i in indices], float(tasa)]
                    for (etiqueta, indices, tasa) in mapa.to_sparse_list()]
        datos.append({"num_qubits": mapa.num_qubits, "terminos": terminos})
    Path(ruta).write_text(json.dumps(datos, indent=1), encoding="utf-8")


def cargar_aprendizaje(ruta):
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    resultados = []
    for d in datos:
        generadores = [QubitSparsePauliList.from_sparse_list([(e, i)], num_qubits=d["num_qubits"])
                       for e, i, _ in d["terminos"]]
        tasas = [t for _, _, t in d["terminos"]]
        resultados.append(NoiseLearnerV3Result.from_generators(generadores, tasas))
    return NoiseLearnerV3Results(resultados)


def guardar_resultado_programa(resultado, carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    n = 0
    for i, datum in enumerate(resultado):
        np.savez_compressed(carpeta / f"item_{i}.npz", **{k: np.asarray(datum[k]) for k in datum.keys()})
        n += 1
    (carpeta / "num_items.txt").write_text(str(n), encoding="utf-8")


def guardar_item(datum, carpeta, indice):
    """Guarda un solo elemento (para ejecutar elemento a elemento y no perder lo ya simulado)."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(carpeta / f"item_{indice}.npz", **{k: np.asarray(datum[k]) for k in datum.keys()})


def cerrar_resultado_programa(carpeta, num_items):
    (Path(carpeta) / "num_items.txt").write_text(str(num_items), encoding="utf-8")


def cargar_resultado_programa(carpeta):
    carpeta = Path(carpeta)
    n = int((carpeta / "num_items.txt").read_text(encoding="utf-8"))
    salida = []
    for i in range(n):
        with np.load(carpeta / f"item_{i}.npz") as f:
            salida.append({k: f[k] for k in f.files})
    return salida
