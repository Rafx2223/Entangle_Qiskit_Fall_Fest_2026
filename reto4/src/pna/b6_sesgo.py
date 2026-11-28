"""Diagnóstico del sesgo de PNA (petición del vigilante, 28/11 16:35). Solo CPU, solo calibrar.

Para el espejo corto y `circuit`: Õ (max_err = max_obs = 1000, como el pipeline) separado en la parte
diagonal en Z (la que medimos) y la parte con X/Y (la que no). Se evalúan con Statevector sobre el
estado IDEAL (aproximación del estado ruidoso: solo da el orden de magnitud del sesgo) y se mira cuánto
queda sin medir si se añaden los K términos X/Y mayores, y cuántas bases harían falta.
Salida: resultados/pna/b6_sesgo.json
"""

import json
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402
from qiskit_addon_utils.exp_vals.measurement_bases import get_measurement_bases  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, observable_isa, transpilar  # noqa: E402
from pna.pipeline import OPCIONES_PNA, observable_pna  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    backend = FakeTorino()
    circuit, _, obs = build_problem()
    modelo, meta = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)
    assert layout == meta["layout"]
    obs_isa = observable_isa(obs, layout, backend.num_qubits)
    salida = {}
    for nombre, qc in (("espejo_corto", espejo_corto()), ("circuit", circuit)):
        boxed, _ = encajonar(transpilar(qc, backend, layout))
        virt, diag, s = observable_pna(boxed, obs_isa, modelo, layout, dict(OPCIONES_PNA))
        sv = Statevector(qc.remove_final_measurements(inplace=False))
        valores = np.real(np.array([sv.expectation_value(p) for p in virt.paulis]))
        coef = np.real(virt.coeffs)
        es_diag = ~np.any(virt.paulis.x, axis=1)
        contrib = coef * valores
        xy = np.flatnonzero(~es_diag)
        orden_xy = xy[np.argsort(np.abs(coef[xy]))[::-1]]
        filas = []
        for k in (0, 10, 30, 100, len(orden_xy)):
            medidos_xy = orden_xy[:k]
            resto = np.setdiff1d(xy, medidos_xy)
            bases = len(get_measurement_bases(virt[np.concatenate([np.flatnonzero(es_diag), medidos_xy])])[0])
            filas.append({"K_xy": int(k), "bases": bases,
                          "sin_medir_ideal": float(contrib[resto].sum()),
                          "norma1_sin_medir": float(np.abs(coef[resto]).sum())})
        r = {"exacto_O": float(np.real(sv.expectation_value(obs))),
             "Otilde_ideal": float(contrib.sum()), "Otilde_Z_ideal": float(contrib[es_diag].sum()),
             "Otilde_XY_ideal": float(contrib[~es_diag].sum()), "n_xy": int(len(xy)),
             "norma1_xy": float(np.abs(coef[xy]).sum()), "por_K": filas}
        salida[nombre] = r
        print(nombre, json.dumps(r, ensure_ascii=False), flush=True)
    (RAIZ / "resultados" / "pna" / "b6_sesgo.json").write_text(json.dumps(salida, indent=1), encoding="utf-8")
    print("guardado: resultados/pna/b6_sesgo.json")


if __name__ == "__main__":
    main()
