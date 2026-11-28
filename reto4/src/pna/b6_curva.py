"""B6: preparación de la ejecución única de PNA en hardware (curva sesgo-varianza). SOLO simulador.

Configuración propuesta (vigilante, 28/11 ~19:15): max_err = max_obs = 10 000, K = 300, posprocesar con
variantes K' = 1, 10, 30, 100, 300 sobre los mismos datos.
Uso:
  .venv\\Scripts\\python.exe src\\pna\\b6_curva.py seco
      Kingston (modelo real, FakeKingston, layout del archivo): nº de elementos/bases y fracción sin medir
      con el reparto propuesto (base principal 4096 × 16, extras 39 × 16, sin mitigar 512 × 16).
  .venv\\Scripts\\python.exe src\\pna\\b6_curva.py sim <semilla>
      FakeTorino + A3 (MPS), espejo corto con la misma configuración pero pocas aleatorizaciones
      (principal 512, extras 8, sin mitigar 64; 1 disparo): comprueba que posprocesar da la curva.
Salida: resultados/pna/b6_curva_<modo>.json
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

from qiskit_ibm_runtime import Executor, QuantumProgram  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeKingston, FakeTorino  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, observable_isa, transpilar  # noqa: E402
from pna.pipeline import posprocesar, preparar_items  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent
CONFIG = dict(max_err_terms=10_000, max_obs_terms=10_000, K=300)


def seco():
    backend = FakeKingston()
    circuit, _, obs = build_problem()
    modelo, meta = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json")
    layout = [int(q) for q in meta["layout"]]
    boxed = {n: encajonar(transpilar(qc, backend, layout))[0]
             for n, qc in (("circuit", circuit), ("espejo_corto", espejo_corto()))}
    shots = 16
    program = QuantumProgram(shots=shots, noise_maps=modelo)
    t = time.time()
    m = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo, backend,
                       layout=layout, observable=obs, boxed_espejo_corto=boxed["espejo_corto"],
                       num_randomizations=4096, num_randomizations_base_extra=39, num_randomizations_sin_mitigar=512,
                       **CONFIG)
    m = json.loads(json.dumps(m))
    total = 0
    resumen = {}
    for nombre, c in m["circuitos"].items():
        al = sum(e["aleatorizaciones"] for e in c["elementos_mitigado"]) + 512
        total += al * shots
        s = c["pna"]
        resumen[nombre] = {"bases": s["bases"], "elementos": len(c["indices_mitigado"]) + 1,
                           "sin_medir": s["fraccion_norma1_sin_medir"], "norma1": s["norma1"],
                           "disparos": al * shots, "segundos_pna": s["segundos_pna"]}
        print(f"RES {nombre}: {s['bases']} bases, {len(c['indices_mitigado']) + 1} elementos, sin medir "
              f"{s['fraccion_norma1_sin_medir']:.1%} de ‖Õ‖₁ = {s['norma1']:.3f}, {al * shots} disparos, "
              f"propagación {s['segundos_pna']:.0f} s", flush=True)
    print(f"RES total: {len(program.items)} elementos, {total} disparos; parte clásica {time.time() - t:.0f} s",
          flush=True)
    return {"backend": "FakeKingston", "modelo": "ibm_kingston_20261128", "config": CONFIG, "shots": shots,
            "circuitos": resumen, "elementos": len(program.items), "disparos_totales": total}


def sim(semilla):
    backend = FakeTorino()
    circuit, _, obs = build_problem()
    modelo, meta = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)
    assert layout == meta["layout"]
    boxed = {n: encajonar(transpilar(qc, backend, layout))[0]
             for n, qc in (("circuit", circuit), ("espejo_corto", espejo_corto()))}
    program = QuantumProgram(shots=1, noise_maps=modelo)
    m = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo, backend,
                       layout=layout, observable=obs, boxed_espejo_corto=boxed["espejo_corto"],
                       elementos=("espejo_corto",), num_randomizations=512, num_randomizations_base_extra=8,
                       num_randomizations_sin_mitigar=64, **CONFIG)
    m = json.loads(json.dumps(m))
    print(f"RES espejo corto: {m['circuitos']['espejo_corto']['pna']['bases']} bases, {len(program.items)} elementos",
          flush=True)
    sim_ = simulador_con_modelo(modelo, meta["qubits_por_ref"], method="matrix_product_state")
    t = time.time()
    res = Executor(mode=sim_, options={"simulator": {"seed_simulator": semilla}}).run(program).result()
    sal = posprocesar(res, m, None)
    v = sal["variantes"]["espejo_corto"]
    print(f"RES Executor {time.time() - t:.0f} s; principal (K=300 + libres) {sal['espejo_corto']['valor']:.4f} ± "
          f"{sal['espejo_corto']['error']:.4f}", flush=True)
    for Kp, d in v["por_K"].items():
        print(f"RES K'={Kp}: node {d['node_sin_trex']['valor']:.4f} ± {d['node_sin_trex']['error']:.4f}; "
              f"edge {d['edge_sin_trex']['valor']:.4f} ± {d['edge_sin_trex']['error']:.4f}", flush=True)
    return {"backend": "FakeTorino", "modelo": "A3", "semilla": semilla, "config": CONFIG,
            "principal": sal["espejo_corto"], "por_K": v["por_K"], "sin_mitigar": v["sin_mitigar"]}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    modo = sys.argv[1]
    datos = seco() if modo == "seco" else sim(int(sys.argv[2]))
    datos["fecha"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    ruta = RAIZ / "resultados" / "pna" / f"b6_curva_{modo}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), flush=True)
