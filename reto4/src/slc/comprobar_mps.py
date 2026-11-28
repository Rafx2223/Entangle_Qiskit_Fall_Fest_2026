"""Comprobación única: MPS sin truncamiento frente a statevector en el caso pequeño (6 qubits, 2 pasos).

Mismo programa (espejo, mitigado y sin mitigar, 128 × 64) y la misma semilla con los dos métodos.
Uso:  .venv\\Scripts\\python.exe src\\slc\\comprobar_mps.py
"""

import datetime
import json
import pathlib
import sys
import time

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import SparsePauliOp  # noqa: E402
from qiskit_ibm_runtime import Executor, QuantumProgram  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido import construir_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, transpilar  # noqa: E402
from problema import RX_ANGLE, construct_ising_circuit  # noqa: E402
from slc.nucleo import OPCIONES_LAB as o, agregar_item, construir_template, preparar_slc, simulador_con_modelo, valor_item  # noqa: E402

SEMILLA = 1234


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    b = FakeTorino()
    c = construct_ising_circuit(6, 2, RX_ANGLE)
    mirror = QuantumCircuit(6)
    mirror.compose(c, inplace=True)
    mirror.barrier()
    mirror.compose(c.inverse(), inplace=True)
    obs = SparsePauliOp.from_sparse_list([("ZZ", [2, 3], 1.0)], num_qubits=6)
    L = elegir_layout(b, c)
    boxed, u = encajonar(transpilar(mirror, b, L))
    mod, qr, _ = construir_modelo(b, boxed, u)
    prep = preparar_slc(boxed, u, obs, L, mod, b)
    tpl, s = construir_template(boxed, b, o["x_pulse_type"])
    p = QuantumProgram(shots=o["shots_per_randomization"], noise_maps=mod)
    agregar_item(p, tpl, s, prep, True, o["num_randomizations"])
    agregar_item(p, tpl, s, prep, False, o["num_randomizations"])
    salida = {}
    for metodo in ("statevector", "matrix_product_state"):
        t = time.time()
        r = Executor(mode=simulador_con_modelo(mod, qr, method=metodo),
                     options={"simulator": {"seed_simulator": SEMILLA}}).run(p).result()
        salida[metodo] = {"mitigado": valor_item(r[0], prep, True), "sin_mitigar": valor_item(r[1], prep, False),
                          "segundos": time.time() - t, "meas": r[0]["meas"]}
        m, n = salida[metodo]["mitigado"], salida[metodo]["sin_mitigar"]
        print(f"{metodo}: espejo SLC {m['valor']:.4f} ± {m['error']:.4f} | sin mitigar {n['valor']:.4f} ± "
              f"{n['error']:.4f} | {salida[metodo]['segundos']:.1f} s")
    iguales = bool(np.array_equal(salida["statevector"]["meas"], salida["matrix_product_state"]["meas"]))
    resumen = {}
    for et in ("mitigado", "sin_mitigar"):
        a, z = salida["statevector"][et], salida["matrix_product_state"][et]
        sig = abs(a["valor"] - z["valor"]) / np.hypot(a["error"], z["error"])
        resumen[et] = {"statevector": a, "mps": z, "diferencia_sigmas": float(sig)}
        print(f"{et}: diferencia {abs(a['valor'] - z['valor']):.4f} = {sig:.2f} σ")
    print("bits medidos idénticos con la misma semilla:", iguales)
    ruta = _SRC.parent / "resultados" / "slc" / "comprobar_mps.json"
    ruta.write_text(json.dumps({
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "caso": "espejo 6 qubits, 2 pasos, FakeTorino, modelo de A3, 128 × 64", "semilla": SEMILLA,
        "mps_opciones": {"max_bond_dimension": None, "truncation_threshold": 1e-16},
        "bits_identicos": iguales, "resultados": resumen,
        "segundos": {k: v["segundos"] for k, v in salida.items()},
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(_SRC.parent))


if __name__ == "__main__":
    main()
