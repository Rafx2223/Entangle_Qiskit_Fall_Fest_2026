"""A4 con 15 qubits: SLC con el modelo de A3 inyectado (FakeTorino, Aer MPS sin truncamiento).

Usa el contrato de slc.pipeline (preparar_items / posprocesar) con los metadatos pasados por JSON,
como hará C. Un proceso por (semilla, elemento); se lanzan varios en paralelo.

Uso:
  .venv\\Scripts\\python.exe src\\slc\\prueba_15q.py <semilla> <elemento> [aleat] [disparos] [modo]
  elemento: circuit | espejo | espejo_corto ; modo: 0 los dos elementos, 1 solo mitigado,
  2 solo sin mitigar. Para repartir en bloques, lanzar varios procesos con semillas distintas.
Salida: resultados/slc/15q_<elemento>_s<semilla>_<aleat>x<disparos>[_sin].json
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
from problema import build_problem  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402
from slc.pipeline import espejo_corto, posprocesar, preparar_items  # noqa: E402

RAIZ = _SRC.parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    semilla, elemento = int(sys.argv[1]), sys.argv[2]
    aleat = int(sys.argv[3]) if len(sys.argv) > 3 else 8192
    disparos = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    modo = sys.argv[5] if len(sys.argv) > 5 else "0"  # 0: los dos; 1: solo mitigado; 2: solo sin mitigar
    solo_mitigado, solo_sin = modo == "1", modo == "2"
    t0 = time.time()

    backend = FakeTorino()
    circuit, mirror, obs = build_problem()
    modelo, meta_modelo = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)
    assert layout == meta_modelo["layout"], (layout, meta_modelo["layout"])
    boxed = {n: encajonar(transpilar(qc, backend, layout))[0]
             for n, qc in (("circuit", circuit), ("espejo", mirror), ("espejo_corto", espejo_corto()))}

    program = QuantumProgram(shots=disparos, noise_maps=modelo)
    meta = preparar_items(program, boxed["circuit"], observable_isa(obs, layout, backend.num_qubits), modelo,
                          backend, boxed_espejo=boxed["espejo"], boxed_espejo_corto=boxed["espejo_corto"],
                          layout=layout, observable=obs, num_randomizations=aleat, elementos=(elemento,))
    meta = json.loads(json.dumps(meta))  # como lo recibirá C
    t_clasico = time.time() - t0
    m = meta["circuitos"][elemento]
    print(f"{elemento}: γ = {m['gamma']:.4f} (γ² {m['gamma']**2:.2f}; PEC completo γ² "
          f"{m['gamma_pec_completo']**2:.2f}), capas únicas de CZ {m['num_capas_unicas_cz']}, "
          f"parte clásica {t_clasico:.0f} s", flush=True)

    if solo_mitigado:  # programa con solo el elemento mitigado (plan de ahorro del vigilante)
        program = QuantumProgram(shots=disparos, items=[program.items[m["indice_mitigado"]]], noise_maps=modelo)
        m["indice_mitigado"] = 0
        m["indice_sin_mitigar"] = 0  # se ignora abajo
    if solo_sin:  # solo el elemento sin mitigar (para repartir en más procesos)
        program = QuantumProgram(shots=disparos, items=[program.items[m["indice_sin_mitigar"]]], noise_maps=modelo)
        m["indice_mitigado"] = 0  # se ignora abajo
        m["indice_sin_mitigar"] = 0

    sim = simulador_con_modelo(modelo, meta_modelo["qubits_por_ref"], method="matrix_product_state")
    t = time.time()
    res = Executor(mode=sim, options={"simulator": {"seed_simulator": semilla}}).run(program).result()
    t_exec = time.time() - t
    salida = posprocesar(res, meta, None)  # sin TREX: el simulador no tiene ruido de lectura
    variantes = salida["variantes"][elemento]
    if solo_mitigado:
        variantes.pop("sin_mitigar")
    if solo_sin:  # el "principal" saldría de datos sin mitigar con γ: no tiene sentido
        variantes = {"sin_mitigar": variantes["sin_mitigar"]}
        salida[elemento] = None

    ref = cargar_referencia()
    exacto = {"circuit": ref["circuit"], "espejo": 1.0, "espejo_corto": 1.0}[elemento]
    p = salida[elemento]
    if p is not None:
        print(f"{elemento} semilla {semilla}: SLC ({p['variante']}) {p['valor']:.4f} ± {p['error']:.4f} "
              f"(executor ± {p['error_executor']:.4f}) | |error| vs exacto {abs(p['valor'] - exacto):.4f} = "
              f"{abs(p['valor'] - exacto) / p['error']:.2f} σ", flush=True)
    if not solo_mitigado:
        s = variantes["sin_mitigar"]
        print(f"  sin mitigar {s['valor']:.4f} ± {s['error']:.4f}", flush=True)
    print(f"  Executor {t_exec:.0f} s ({len(program.items)} elementos, {aleat} × {disparos})", flush=True)

    datos = {"AVISO": "Simulación con el modelo de A3 inyectado; el exacto es solo para calibrar.",
             "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend": "FakeTorino", "elemento": elemento, "semilla": semilla,
             "aleatorizaciones": aleat, "disparos_por_aleatorizacion": disparos,
             "solo_mitigado": solo_mitigado, "solo_sin_mitigar": solo_sin,
             "aer": "matrix_product_state sin truncamiento",
             "exacto_calibracion": exacto, "metadatos": meta, "principal": p, "variantes": variantes,
             "segundos_clasico": t_clasico, "segundos_executor": t_exec}
    sufijo = "_sin" if solo_sin else ""
    ruta = RAIZ / "resultados" / "slc" / f"15q_{elemento}_s{semilla}_{aleat}x{disparos}{sufijo}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
