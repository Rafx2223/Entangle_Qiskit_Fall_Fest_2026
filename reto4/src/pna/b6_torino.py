"""B6 con el modelo sintético de A3 (FakeTorino): ¿la sobrecorrección viene de max_err_terms?

Uso:
  .venv\\Scripts\\python.exe src\\pna\\b6_torino.py clasico
      Parte clásica (espejo corto y circuit): coef. de Z6Z7 y ‖Õ_Z‖₁ con max_err_terms 1000 / 10 000
      (max_obs_terms = 1000) y, como control, inject_noise_before=True con 1000.
      Salida: resultados/pna/b6_torino_clasico.json
  .venv\\Scripts\\python.exe src\\pna\\b6_torino.py simular <semilla> <elemento> <max_err> [K] [max_obs]
      Como b3_prueba.py pero con max_err_terms y K. Salida: resultados/pna/b6_torino_<elem>_e<max_err>_K<K>_s<sem>.json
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
from pna.pipeline import OPCIONES_PNA, grupos_por_base, observable_pna, posprocesar, preparar_items  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent
Z67 = "IIIIIIIZZIIIIII"


def preparar():
    backend = FakeTorino()
    circuit, _, obs = build_problem()
    modelo, meta = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)
    assert layout == meta["layout"]
    boxed = {n: encajonar(transpilar(qc, backend, layout))[0]
             for n, qc in (("espejo_corto", espejo_corto()), ("circuit", circuit))}
    return backend, obs, modelo, meta, layout, boxed


def clasico():
    backend, obs, modelo, meta, layout, boxed = preparar()
    obs_isa = observable_isa(obs, layout, backend.num_qubits)
    filas = []
    for nombre, bx in boxed.items():
        for max_err, antes in ((1000, False), (10_000, False), (1000, True)):
            o = {**OPCIONES_PNA, "max_err_terms": max_err, "inject_noise_before": antes}
            virt, diag, s = observable_pna(bx, obs_isa, modelo, layout, o)
            zz = float(next(c.real for p, c in zip(virt.paulis, virt.coeffs) if p.to_label() == Z67))
            fila = {"elemento": nombre, "max_err_terms": max_err, "max_obs_terms": 1000,
                    "inject_noise_before": antes, "coef_Z6Z7": zz, "norma1": s["norma1"],
                    "norma1_diagonal_z": float(abs(diag.coeffs).sum()), "segundos_pna": s["segundos_pna"],
                    "fraccion_norma1_diagonal_z": s["fraccion_norma1_diagonal_z"]}
            filas.append(fila)
            print(f"RES {nombre} err={max_err} before={antes}: Z6Z7 {zz:.5f}, ‖Õ‖₁ {s['norma1']:.4f}, "
                  f"‖Õ_Z‖₁ {fila['norma1_diagonal_z']:.4f}, {s['segundos_pna']:.1f} s", flush=True)
    ruta = RAIZ / "resultados" / "pna" / "b6_torino_clasico.json"
    ruta.write_text(json.dumps({"fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                                "backend": "FakeTorino", "modelo": "A3", "filas": filas}, indent=1,
                               ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), flush=True)


def simular(semilla, elemento, max_err, K, max_obs=1000):
    t0 = time.time()
    backend, obs, modelo, meta_modelo, layout, boxed = preparar()
    program = QuantumProgram(shots=1, noise_maps=modelo)
    kw = {"boxed_espejo_corto": boxed["espejo_corto"]}
    meta = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo,
                          backend, layout=layout, observable=obs, elementos=(elemento,),
                          max_err_terms=max_err, max_obs_terms=max_obs, K=K, **kw)
    meta = json.loads(json.dumps(meta))
    s = meta["circuitos"][elemento]["pna"]
    print(f"RES {elemento} err={max_err} K={K}: {s['bases']} bases, sin medir {s['fraccion_norma1_sin_medir']:.1%}, "
          f"propagación {s['segundos_pna']:.1f} s", flush=True)
    sim = simulador_con_modelo(modelo, meta_modelo["qubits_por_ref"], method="matrix_product_state")
    t = time.time()
    res = Executor(mode=sim, options={"simulator": {"seed_simulator": semilla}}).run(program).result()
    t_exec = time.time() - t
    salida = posprocesar(res, meta, None)
    exacto = {"circuit": cargar_referencia()["circuit"], "espejo_corto": 1.0}[elemento]
    p = salida[elemento]
    sm = salida["variantes"][elemento]["sin_mitigar"]
    print(f"RES {elemento} err={max_err} K={K} semilla {semilla}: PNA {p['valor']:.4f} ± {p['error']:.4f} | "
          f"|error| {abs(p['valor'] - exacto):.4f} = {abs(p['valor'] - exacto) / p['error']:.2f} σ; "
          f"sin mitigar {sm['valor']:.4f} ± {sm['error']:.4f}; Executor {t_exec:.0f} s", flush=True)
    datos = {"AVISO": "Simulación con el modelo de A3 inyectado; el exacto es solo para calibrar.",
             "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend": "FakeTorino", "elemento": elemento, "semilla": semilla, "max_err_terms": max_err,
             "max_obs_terms": max_obs, "K": K,
             "exacto_calibracion": exacto, "metadatos": meta, "principal": p,
             "variantes": salida["variantes"][elemento], "segundos_executor": t_exec}
    ruta = RAIZ / "resultados" / "pna" / f"b6_torino_{elemento}_e{max_err}_o{max_obs}_K{K}_s{semilla}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "clasico":
        clasico()
    else:
        simular(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]),
                int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5] != "None" else None,
                int(sys.argv[6]) if len(sys.argv) > 6 else 1000)
