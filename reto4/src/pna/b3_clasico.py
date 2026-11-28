"""B3, parte clásica: observable de PNA para el problema real (15 qubits, FakeTorino, modelo de A3).

Ruta encajonada: encajonar (src/comun) + refs_to_noise_model_map = modelo de A3.
inject_noise_before=False porque encajonar usa inject_noise_site="after" (INTERFAZ §2) y el
simulador de A (slc.nucleo.simulador_con_modelo) aplica el ruido después de cada CZ.

Uso:  .venv\\Scripts\\python.exe src\\pna\\b3_clasico.py <elemento> <max_err_terms> <max_obs_terms>
      elemento: circuit | espejo | espejo_corto
Salida: resultados/pna/b3_clasico_<elemento>_<err>_<obs>.json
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
from qiskit_addon_pna import generate_noise_mitigating_observable  # noqa: E402
from qiskit_addon_utils.exp_vals.measurement_bases import get_measurement_bases  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, observable_isa, transpilar  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    elemento, max_err, max_obs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    backend = FakeTorino()
    circuit, mirror, obs = build_problem()
    modelo, meta_modelo = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)
    assert layout == meta_modelo["layout"], (layout, meta_modelo["layout"])
    qc = {"circuit": circuit, "espejo": mirror, "espejo_corto": espejo_corto()}[elemento]
    boxed, _ = encajonar(transpilar(qc, backend, layout))
    obs_isa = observable_isa(obs, layout, backend.num_qubits)

    t = time.time()
    mit = generate_noise_mitigating_observable(
        boxed, obs_isa, modelo, max_err_terms=max_err, max_obs_terms=max_obs,
        num_processes=4, inject_noise_before=False)
    t_pna = time.time() - t
    mit = mit.simplify()
    coef = np.abs(mit.coeffs)
    orden = np.argsort(coef)[::-1]
    soporte = sorted({int(q) for p in mit.paulis for q in np.flatnonzero(p.x | p.z)})
    bases_por_k = {}
    for k in (1, 3, 10, 30, 100, len(mit)):
        if k > len(mit):
            continue
        sub = mit[orden[:k]]
        bases, _ = get_measurement_bases(sub)
        bases_por_k[k] = {"bases": len(bases), "norma1": float(np.abs(sub.coeffs).sum())}
    print(f"{elemento} err={max_err} obs={max_obs}: {len(mit)} términos, ‖O'‖₁ = {coef.sum():.4f}, "
          f"{t_pna:.1f} s; soporte ⊆ layout: {set(soporte) <= set(layout)}", flush=True)
    print("  mayores:", [(mit.paulis[i].to_label().replace('I', '')[:20], round(float(mit.coeffs[i].real), 5))
                         for i in orden[:5]], flush=True)
    print("  bases por nº de términos medidos:", bases_por_k, flush=True)

    datos = {"fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend": "FakeTorino", "elemento": elemento, "layout": layout,
             "max_err_terms": max_err, "max_obs_terms": max_obs, "inject_noise_before": False,
             "num_processes": 4, "terminos": len(mit), "norma1": float(coef.sum()),
             "segundos_pna": t_pna, "soporte_en_layout": set(soporte) <= set(layout),
             "bases_por_k": bases_por_k}
    ruta = RAIZ / "resultados" / "pna" / f"b3_clasico_{elemento}_{max_err}_{max_obs}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), flush=True)


if __name__ == "__main__":
    main()
