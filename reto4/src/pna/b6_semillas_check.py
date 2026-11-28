"""¿Son independientes las semillas del Executor local? (B6, 28/11)

Espejo corto (FakeTorino, modelo de A3, MPS), elemento sin mitigar en Z con 512 × 1, con dos semillas.
Compara los bits medidos y las inversiones de medida (twirl) de las dos ejecuciones.
Uso: .venv\\Scripts\\python.exe src\\pna\\b6_semillas_check.py <semilla1> <semilla2>
"""

import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit_ibm_runtime import Executor, QuantumProgram  # noqa: E402

from comun.preparacion import observable_isa  # noqa: E402
from pna.b6_torino import preparar  # noqa: E402
from pna.pipeline import preparar_items  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402


def correr(semilla, backend, obs, modelo, meta, layout, boxed):
    program = QuantumProgram(shots=1, noise_maps=modelo)
    m = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo,
                       backend, layout=layout, observable=obs, boxed_espejo_corto=boxed["espejo_corto"],
                       elementos=("espejo_corto",))
    i = m["circuitos"]["espejo_corto"]["indice_sin_mitigar"]
    program = QuantumProgram(shots=1, items=[program.items[i]], noise_maps=modelo)
    sim = simulador_con_modelo(modelo, meta["qubits_por_ref"], method="matrix_product_state")
    res = Executor(mode=sim, options={"simulator": {"seed_simulator": semilla}}).run(program).result()
    d = res[0]
    return np.asarray(d["meas"]), np.asarray(d["measurement_flips.meas"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    s1, s2 = int(sys.argv[1]), int(sys.argv[2])
    ctx = preparar()
    m1, f1 = correr(s1, *ctx)
    m2, f2 = correr(s2, *ctx)
    print(f"RES forma meas {m1.shape}; bits medidos iguales: {np.mean(m1 == m2):.4f}; "
          f"measurement_flips iguales: {np.mean(f1 == f2):.4f}; "
          f"filas (aleatorizaciones) idénticas en meas: {np.mean(np.all(m1.reshape(m1.shape[0], -1) == m2.reshape(m2.shape[0], -1), axis=1)):.4f}",
          flush=True)
