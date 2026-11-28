"""Guardar y cargar modelos de ruido de Pauli-Lindblad (INTERFAZ.md, secciones 2 y 3).

En memoria, `modelo` es `dict[ref -> PauliLindbladMap]`, igual que `refs_2_plm` del laboratorio
SLC (`NoiseLearnerV3Results.to_dict(...)`). Cada mapa es LOCAL a su caja: `num_qubits` = nº de
qubits de la caja, y el índice local k corresponde al k-ésimo qubit físico de la caja en orden
creciente (convención comprobada con `generate_noise_model_paulis`, ver
`preparacion.qubits_por_ref`).

En el JSON (formato de INTERFAZ.md, sección 3) los índices son FÍSICOS:
`capas[i].qubits` es la lista ordenada de qubits físicos de la caja, y los índices de
`generadores` son físicos. Al cargar se traducen de vuelta a índices locales.

`metadatos` (al guardar) debe tener: "backend", "receta", "layout" y "qubits_por_ref"
(ref -> qubits físicos ordenados, de `preparacion.qubits_por_ref`). "fecha" es opcional (si no
está, se pone la hora actual). `cargar_modelo` devuelve esas mismas claves.
"""

import datetime
import json
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

from qiskit.quantum_info import PauliLindbladMap  # noqa: E402


def guardar_modelo(ruta, modelo: dict, metadatos: dict) -> None:
    qubits_por_ref = metadatos["qubits_por_ref"]
    capas = []
    for ref, plm in modelo.items():
        qubits = [int(q) for q in qubits_por_ref[ref]]
        if plm.num_qubits != len(qubits):
            raise ValueError(f"{ref}: el mapa tiene {plm.num_qubits} qubits y la caja {len(qubits)}")
        generadores, tasas = [], []
        for etiqueta, indices, tasa in plm.to_sparse_list():
            generadores.append([etiqueta, [qubits[int(i)] for i in indices]])
            tasas.append(float(tasa))
        capas.append({"ref": ref, "qubits": qubits, "generadores": generadores, "tasas": tasas})
    datos = {
        "backend": metadatos["backend"],
        "fecha": metadatos.get("fecha")
        or datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "receta": metadatos["receta"],
        "layout": [int(q) for q in metadatos["layout"]],
        "capas": capas,
    }
    ruta = pathlib.Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")


def cargar_modelo(ruta):
    datos = json.loads(pathlib.Path(ruta).read_text(encoding="utf-8"))
    modelo, qubits_por_ref = {}, {}
    for capa in datos["capas"]:
        qubits = capa["qubits"]
        local = {q: k for k, q in enumerate(qubits)}
        terminos = [
            (etiqueta, [local[q] for q in indices], tasa)
            for (etiqueta, indices), tasa in zip(capa["generadores"], capa["tasas"])
        ]
        modelo[capa["ref"]] = PauliLindbladMap.from_sparse_list(terminos, num_qubits=len(qubits))
        qubits_por_ref[capa["ref"]] = qubits
    metadatos = {k: datos[k] for k in ("backend", "fecha", "receta", "layout")}
    metadatos["qubits_por_ref"] = qubits_por_ref
    return modelo, metadatos


if __name__ == "__main__":
    # Prueba de ida y vuelta con un modelo de juguete (no es el modelo de A3).
    import tempfile

    import numpy as np

    sys.stdout.reconfigure(encoding="utf-8")
    plm = PauliLindbladMap.from_sparse_list(
        [("X", [0], 1e-3), ("ZZ", [0, 1], 2e-3), ("XY", [1, 2], 5e-4)], num_qubits=3
    )
    meta = {"backend": "prueba", "receta": "juguete", "layout": [5, 6, 7],
            "qubits_por_ref": {"r0": [5, 6, 9]}}
    with tempfile.TemporaryDirectory() as d:
        ruta = pathlib.Path(d) / "m.json"
        guardar_modelo(ruta, {"r0": plm}, meta)
        print(ruta.read_text(encoding="utf-8"))
        modelo, meta2 = cargar_modelo(ruta)
    a = sorted((lab, tuple(idx), float(r)) for lab, idx, r in plm.to_sparse_list())
    b = sorted((lab, tuple(idx), float(r)) for lab, idx, r in modelo["r0"].to_sparse_list())
    assert a == b and modelo["r0"].num_qubits == 3, (a, b)
    assert np.isclose(plm.gamma(), modelo["r0"].gamma())
    assert meta2["qubits_por_ref"] == {"r0": [5, 6, 9]} and meta2["layout"] == [5, 6, 7]
    print("IDA Y VUELTA OK")
