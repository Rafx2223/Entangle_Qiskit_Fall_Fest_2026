"""B3 con 15 qubits: PNA con el modelo de A3 inyectado (FakeTorino, Aer MPS sin truncamiento).

Como src/slc/prueba_15q.py (A): usa el contrato de pna.pipeline con los metadatos pasados por JSON.
Uso:  .venv\\Scripts\\python.exe src\\pna\\b3_prueba.py <semilla> <elemento> [seco]
      elemento: circuit | espejo | espejo_corto ; seco: solo parte clásica y elementos, sin simular.
Salida: resultados/pna/b3_15q_<elemento>_s<semilla>.json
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
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, observable_isa, transpilar  # noqa: E402
from comun.referencia import cargar_referencia  # noqa: E402
from pna.pipeline import posprocesar, preparar_items  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    semilla, elemento = int(sys.argv[1]), sys.argv[2]
    seco = len(sys.argv) > 3 and sys.argv[3] == "seco"
    t0 = time.time()
    backend = FakeTorino()
    circuit, mirror, obs = build_problem()
    modelo, meta_modelo = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)  # una sola vez
    assert layout == meta_modelo["layout"], (layout, meta_modelo["layout"])
    qcs = {"circuit": circuit, "espejo": mirror, "espejo_corto": espejo_corto()}
    boxed = {n: encajonar(transpilar(qc, backend, layout))[0] for n, qc in qcs.items()}

    program = QuantumProgram(shots=1, noise_maps=modelo)
    meta = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo,
                          backend, boxed_espejo=boxed["espejo"], boxed_espejo_corto=boxed["espejo_corto"],
                          layout=layout, observable=obs, elementos=(elemento,))
    meta = json.loads(json.dumps(meta))  # como lo recibirá C
    t_clasico = time.time() - t0
    s = meta["circuitos"][elemento]["pna"]
    print(f"{elemento}: Õ {s['terminos']} términos, ‖Õ‖₁ {s['norma1']:.4f}, propagación {s['segundos_pna']:.1f} s; "
          f"diagonales en Z {s['terminos_diagonales_z']} ({s['fraccion_norma1_diagonal_z']:.1%} de ‖Õ‖₁); "
          f"X/Y en el top 10: {s['peso_xy_top10']:.4f} ({s['fraccion_xy_top10']:.2%}); "
          f"{len(program.items)} elementos; parte clásica {t_clasico:.0f} s", flush=True)
    print("  top 10:", s["top10"], flush=True)
    if seco:
        return

    sim = simulador_con_modelo(modelo, meta_modelo["qubits_por_ref"], method="matrix_product_state")
    t = time.time()
    res = Executor(mode=sim, options={"simulator": {"seed_simulator": semilla}}).run(program).result()
    t_exec = time.time() - t
    salida = posprocesar(res, meta, None)  # sin TREX: el simulador no tiene ruido de lectura
    ref = cargar_referencia()
    exacto = {"circuit": ref["circuit"], "espejo": 1.0, "espejo_corto": 1.0}[elemento]
    p = salida[elemento]
    sm = salida["variantes"][elemento]["sin_mitigar"]
    print(f"{elemento} semilla {semilla}: PNA ({p['variante']}) {p['valor']:.4f} ± {p['error']:.4f} | "
          f"|error| vs exacto {abs(p['valor'] - exacto):.4f} = {abs(p['valor'] - exacto) / p['error']:.2f} σ",
          flush=True)
    print(f"  sin mitigar {sm['valor']:.4f} ± {sm['error']:.4f}; Executor {t_exec:.0f} s", flush=True)
    datos = {"AVISO": "Simulación con el modelo de A3 inyectado; el exacto es solo para calibrar.",
             "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend": "FakeTorino", "elemento": elemento, "semilla": semilla,
             "aer": "matrix_product_state sin truncamiento", "exacto_calibracion": exacto,
             "metadatos": meta, "principal": p, "variantes": salida["variantes"][elemento],
             "segundos_clasico": t_clasico, "segundos_executor": t_exec}
    ruta = RAIZ / "resultados" / "pna" / f"b3_15q_{elemento}_s{semilla}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
