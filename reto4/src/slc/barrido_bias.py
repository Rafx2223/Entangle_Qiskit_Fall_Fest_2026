"""A5 reducido (solo CPU): barrido de bias_tolerance con las cotas de SLC (decisión del vigilante, 28/11).

Las cotas (backward, forward, merge) no dependen de bias_tolerance: se calculan una vez por circuito
y luego se repite compute_local_scales para cada tolerancia.

Uso:  .venv\\Scripts\\python.exe src\\slc\\barrido_bias.py <circuit|espejo_corto|espejo> <timeout>
Salida: resultados/slc/barrido_bias_<circuito>_t<timeout>.json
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
from qiskit_addon_slc.bounds import (  # noqa: E402
    compute_backward_bounds, compute_forward_bounds, compute_local_scales, merge_bounds,
    tighten_with_speed_limit,
)
from qiskit_addon_slc.utils import generate_noise_model_paulis, map_modifier_ref_to_ref  # noqa: E402
from qiskit_addon_utils.noise_management import gamma_from_noisy_boxes  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import encajonar, transpilar  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.nucleo import OPCIONES_LAB  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent
TOLERANCIAS = [0.0, 0.001, 0.01, 0.03, 0.1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    nombre, timeout = sys.argv[1], int(sys.argv[2])
    o = {**OPCIONES_LAB, "timeout": timeout}
    t0 = time.time()
    b = FakeTorino()
    circuit, mirror, obs = build_problem()
    qc = {"circuit": circuit, "espejo": mirror, "espejo_corto": espejo_corto()}[nombre]
    modelo, meta = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = meta["layout"]
    boxed, u = encajonar(transpilar(qc, b, layout))
    obs_isa = obs.apply_layout(layout, num_qubits=boxed.num_qubits)
    paulis = {r: p for r, p in generate_noise_model_paulis(u, b.coupling_map, boxed).items() if r in modelo}
    t = time.time()
    bwd = compute_backward_bounds(boxed, paulis, evolution_max_terms=o["evolution_max_terms"], timeout=timeout)
    t_bwd = time.time() - t
    t = time.time()
    fwd = compute_forward_bounds(boxed, paulis, obs_isa, evolution_max_terms=o["evolution_max_terms"],
                                 eigval_max_qubits=o["eigval_max_qubits"], atol=o["atol"], timeout=timeout)
    fwd = tighten_with_speed_limit(fwd, boxed, paulis, obs_isa)
    t_fwd = time.time() - t
    merged = merge_bounds(boxed, fwd, bwd, modelo)
    id_map = map_modifier_ref_to_ref(boxed)
    refs = list(id_map)
    triviales = {k: int(sum((np.asarray(bnd[r].rates) >= 2 - 1e-9).sum() for r in refs))
                 for k, bnd in (("backward", bwd), ("forward", fwd), ("merged", merged))}
    n_terminos = int(sum(np.asarray(merged[r].rates).size for r in refs))
    gamma_pec = float(gamma_from_noisy_boxes(modelo, id_map))

    filas, techo = [], 0.0
    for tol in TOLERANCIAS:
        try:
            ls, coste, sesgo = compute_local_scales(boxed, merged, modelo, sampling_cost_budget=np.inf,
                                                    bias_tolerance=tol)
            g = float(gamma_from_noisy_boxes(modelo, id_map, ls))
            techo = max(techo, float(sesgo))
            fila = {"bias_tolerance": tol, "gamma": g, "gamma2": g * g, "coste_compute_local_scales": float(coste),
                    "sesgo_acotado": float(sesgo), "nada_que_mitigar": False}
        except IndexError:  # celda 36 del laboratorio: tolerancia > sesgo total -> no mitigar nada
            fila = {"bias_tolerance": tol, "gamma": 1.0, "gamma2": 1.0, "coste_compute_local_scales": 1.0,
                    "sesgo_acotado": techo, "nada_que_mitigar": True}
        filas.append(fila)
        print(f"{nombre} t={timeout}: tol {tol:<6} γ {fila['gamma']:.4f} γ² {fila['gamma2']:.3f} "
              f"sesgo acotado {fila['sesgo_acotado']:.3e}{' (nada que mitigar)' if fila['nada_que_mitigar'] else ''}",
              flush=True)
    datos = {"fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend": "FakeTorino", "circuito": nombre, "timeout": timeout, "opciones": o,
             "modelo": "resultados/comun/modelo_ruido_FakeTorino.json", "gamma_pec_completo": gamma_pec,
             "cotas_triviales_de_2": triviales, "num_terminos": n_terminos,
             "segundos_backward": t_bwd, "segundos_forward": t_fwd, "barrido": filas,
             "segundos_totales": time.time() - t0}
    ruta = RAIZ / "resultados" / "slc" / f"barrido_bias_{nombre}_t{timeout}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{nombre} t={timeout}: cotas triviales {triviales} de {n_terminos}; backward {t_bwd:.0f} s, "
          f"forward {t_fwd:.0f} s; guardado {ruta.relative_to(RAIZ)} ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
