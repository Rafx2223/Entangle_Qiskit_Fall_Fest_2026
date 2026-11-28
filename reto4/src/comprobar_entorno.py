"""Comprueba que el entorno funciona: imports, circuitos, simulador ruidoso y espejo.

Uso:  .venv\\Scripts\\python.exe src\\comprobar_entorno.py
"""

import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

import guardia_qpu  # noqa: F401,E402

from qiskit import transpile  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402
from qiskit_aer import AerSimulator  # noqa: E402
from qiskit_aer.primitives import EstimatorV2 as AerEstimator  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from problema import build_problem  # noqa: E402

import importlib  # noqa: E402

for mod in ["samplomatic", "qiskit_addon_slc", "qiskit_addon_pna", "qiskit_addon_utils",
            "qiskit_mitigation", "mitiq", "qc_grader"]:
    importlib.import_module(mod)
print("Imports OK")

circuit, circuit_mirror, observable = build_problem()
print(f"circuit: profundidad {circuit.depth()}, CZ {circuit.count_ops().get('cz', 0)}")

ideal_mirror = Statevector(circuit_mirror).expectation_value(observable).real
print(f"Espejo ideal <Z6Z7> = {ideal_mirror:.6f} (debe ser 1)")

backend = FakeTorino()  # Heron de 133 qubits con su modelo de ruido
sim = AerSimulator.from_backend(backend)
isa = transpile(circuit_mirror, backend, optimization_level=1, seed_transpiler=1)
obs_isa = observable.apply_layout(isa.layout)
t = time.time()
est = AerEstimator.from_backend(backend, options={"default_precision": 0.01})
val = float(est.run([(isa, obs_isa)]).result()[0].data.evs)
print(f"Espejo ruidoso sin mitigar <Z6Z7> = {val:.4f}  ({time.time() - t:.1f} s)")
print("ENTORNO OK")
