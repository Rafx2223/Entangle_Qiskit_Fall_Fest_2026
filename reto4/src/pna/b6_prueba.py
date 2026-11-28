"""B6: PNA con K términos (bases extra) y el modelo REAL (Kingston o Fez) inyectado en Aer MPS.

Uso:  .venv\\Scripts\\python.exe src\\pna\\b6_prueba.py <kingston|fez> <semilla> <elemento> <K> [seco]
      elemento: circuit | espejo_corto ; seco: solo parte clásica y elementos, sin simular.
Backend falso FakeKingston / FakeFez con el layout del archivo del modelo. Aleatorizaciones: las de
OPCIONES_PNA (base principal 2048, extras 512, sin mitigar 512), 1 disparo cada una.
Salida: resultados/pna/b6_<backend>_<elemento>_K<K>_s<semilla>.json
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
from qiskit_ibm_runtime.fake_provider import FakeFez, FakeKingston  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import encajonar, observable_isa, transpilar  # noqa: E402
from comun.referencia import cargar_referencia  # noqa: E402
from pna.pipeline import posprocesar, preparar_items  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent
BACKENDS = {"kingston": (FakeKingston, "modelo_ruido_ibm_kingston_20261128.json"),
            "fez": (FakeFez, "modelo_ruido_ibm_fez_20261128.json")}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    clave, semilla, elemento, K = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    seco = len(sys.argv) > 5 and sys.argv[5] == "seco"
    t0 = time.time()
    clase, archivo = BACKENDS[clave]
    backend = clase()
    circuit, _, obs = build_problem()
    modelo, meta_modelo = cargar_modelo(RAIZ / "resultados" / "comun" / archivo)
    layout = [int(q) for q in meta_modelo["layout"]]
    qcs = {"circuit": circuit, "espejo_corto": espejo_corto()}
    boxed = {n: encajonar(transpilar(qc, backend, layout))[0] for n, qc in qcs.items()}

    program = QuantumProgram(shots=1, noise_maps=modelo)
    meta = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo,
                          backend, boxed_espejo_corto=boxed["espejo_corto"], layout=layout, observable=obs,
                          elementos=(elemento,), K=K)
    meta = json.loads(json.dumps(meta))  # como lo recibirá C
    t_clasico = time.time() - t0
    s = meta["circuitos"][elemento]["pna"]
    print(f"{clave} {elemento} K={K}: {s['bases']} bases, {s['terminos_medidos']} términos medidos, "
          f"sin medir {s['fraccion_norma1_sin_medir']:.1%} de ‖Õ‖₁ = {s['norma1']:.4f}; "
          f"{len(program.items)} elementos; propagación {s['segundos_pna']:.1f} s", flush=True)
    if seco:
        return

    sim = simulador_con_modelo(modelo, meta_modelo["qubits_por_ref"], method="matrix_product_state")
    t = time.time()
    res = Executor(mode=sim, options={"simulator": {"seed_simulator": semilla}}).run(program).result()
    t_exec = time.time() - t
    salida = posprocesar(res, meta, None)  # sin TREX: el simulador no tiene ruido de lectura
    exacto = {"circuit": cargar_referencia()["circuit"], "espejo_corto": 1.0}[elemento]
    p = salida[elemento]
    sm = salida["variantes"][elemento]["sin_mitigar"]
    print(f"{clave} {elemento} K={K} semilla {semilla}: PNA ({p['variante']}) {p['valor']:.4f} ± {p['error']:.4f} "
          f"| |error| vs exacto {abs(p['valor'] - exacto):.4f} = {abs(p['valor'] - exacto) / p['error']:.2f} σ",
          flush=True)
    print(f"  sin mitigar {sm['valor']:.4f} ± {sm['error']:.4f}; Executor {t_exec:.0f} s", flush=True)
    datos = {"AVISO": "Simulación con el modelo real inyectado; el exacto es solo para calibrar.",
             "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend_falso": clase.__name__, "modelo": archivo, "elemento": elemento, "K": K,
             "semilla": semilla, "aer": "matrix_product_state sin truncamiento", "exacto_calibracion": exacto,
             "metadatos": meta, "principal": p, "variantes": salida["variantes"][elemento],
             "segundos_clasico": t_clasico, "segundos_executor": t_exec}
    ruta = RAIZ / "resultados" / "pna" / f"b6_{clave}_{elemento}_K{K}_s{semilla}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
