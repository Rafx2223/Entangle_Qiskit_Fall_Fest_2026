"""A9 · paso 5: simulación de los circuitos hermanos con SLC (cambio del integrador, 28/11 ~20:44).

Los pasos 1–4 (construcción para la QPU) los hace el integrador en qpu/ejecutar_qpu.py
(QPU_HERMANOS=si). Aquí SOLO la simulación, con los hermanos que fija el integrador:
    rx = 3π/16 (exacto 0,837844) y rx = 5π/16 (exacto 0,541565).
Cada hermano se construye con `construct_ising_circuit(15, 8, θ)` de src/problema.py (el constructor
del objetivo; solo cambia θ). No depende de slc/hermanos.py.

Montaje de A7/A8: FakeKingston, layout del modelo de ibm_kingston, transpilado y encajonado con
comun.preparacion (sin modificarlo), ruido verdadero = el modelo aprendido (t = 1,0) de capa completa con
slc.ruido_capa (Aer MPS sin truncamiento; único ruido), mitigación con el mismo modelo, opciones de la
QPU (lote v2), 4096 aleatorizaciones × 1 disparo. preparar_items comprueba que las refs de las capas del
hermano son las del modelo.

Variantes: las que devuelve slc.pipeline.posprocesar sin mapa de medida: sin post-selección, "node" y
"edge", **sin TREX** (el modelo de Kingston guardado solo tiene las capas de CZ, sin mapa de la caja de
medidas, y el simulador no tiene ruido de lectura). Por variante: valor ± σ y sesgo = valor − exacto.

Uso (desde reto4/):
  .venv\\Scripts\\python.exe src\\slc\\simular_hermanos.py <3pi_16|5pi_16> [aleat] [semilla]
Salida: resultados/slc/a9/sim_<nombre>_<aleat>x1_semilla<semilla>.json
"""

import datetime
import json
import math
import pathlib
import sys
import time

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

RAIZ = _SRC.parent
SALIDA = RAIZ / "resultados" / "slc" / "a9"
MODELO_KINGSTON = RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json"
OPCIONES_SLC_QPU = {"incluir_sin_mitigar": False}  # = qpu/ejecutar_qpu.py, OPCIONES_SLC (lote v2)

# Fijados por el integrador (28/11 ~20:44): ángulo y exacto de cada hermano.
HERMANOS = {
    "3pi_16": {"theta": 3 * math.pi / 16, "exacto": 0.837844},
    "5pi_16": {"theta": 5 * math.pi / 16, "exacto": 0.541565},
}
TOL_EXACTO = 5e-6  # los exactos dados tienen 6 decimales


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from qiskit.quantum_info import Statevector
    from qiskit_ibm_runtime import QuantumProgram
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    from comun.modelo_ruido_io import cargar_modelo
    from comun.preparacion import encajonar, observable_isa, transpilar
    from problema import build_problem, construct_ising_circuit
    from slc import ruido_capa
    from slc.pipeline import posprocesar, preparar_items

    nombre = sys.argv[1]
    aleat = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    semilla = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    if nombre not in HERMANOS:
        raise ValueError(f"hermano: {list(HERMANOS)}")
    theta, exacto = HERMANOS[nombre]["theta"], HERMANOS[nombre]["exacto"]
    ruta = SALIDA / f"sim_{nombre}_{aleat}x1_semilla{semilla}.json"
    if ruta.exists():
        raise FileExistsError(f"{ruta} ya existe (regla 8: no se sobrescribe)")
    t0 = time.time()

    qc = construct_ising_circuit(15, 8, theta)
    obs = build_problem()[2]  # Z6Z7, el mismo observable que el objetivo
    exacto_sv = float(Statevector(qc).expectation_value(obs).real)
    if abs(exacto_sv - exacto) > TOL_EXACTO:
        raise RuntimeError(f"{nombre}: exacto Statevector {exacto_sv:.6f} ≠ dado {exacto:.6f} (PREGUNTAR)")

    backend = FakeKingston()
    modelo, meta_modelo = cargar_modelo(MODELO_KINGSTON)
    layout = list(meta_modelo["layout"])
    boxed, _ = encajonar(transpilar(qc, backend, layout))
    obs_isa = observable_isa(obs, layout, backend.num_qubits)

    program = QuantumProgram(shots=1, noise_maps=modelo)
    meta = preparar_items(program, boxed, obs_isa, modelo, backend, layout=layout, observable=obs,
                          num_randomizations=aleat, elementos=("circuit",), **OPCIONES_SLC_QPU)
    meta = json.loads(json.dumps(meta))
    m = meta["circuitos"]["circuit"]
    t_clasico = time.time() - t0
    print(f"{nombre} (θ = {theta:.6f}; exacto dado {exacto:.6f}, Statevector {exacto_sv:.6f}): "
          f"γ = {m['gamma']:.4f} (γ² {m['gamma'] ** 2:.3f}), sesgo acotado {m['sesgo_acotado']:.2e}, "
          f"parte clásica {t_clasico:.0f} s", flush=True)

    t1 = time.time()
    res, n_errores = ruido_capa.ejecutar(program, modelo, semilla)
    t_exec = time.time() - t1
    if n_errores != [16]:
        raise RuntimeError(f"Se esperaban 16 errores de capa por circuito y hay {n_errores}")
    variantes = posprocesar(res, meta, None)["variantes"]["circuit"]
    tabla = {}
    for clave, v in variantes.items():
        sesgo = v["valor"] - exacto
        tabla[clave] = {"valor": v["valor"], "error": v["error"], "sesgo": sesgo,
                        "sesgo_sigmas": sesgo / v["error"] if v["error"] else float("nan"),
                        "fraccion_disparos_aceptados": v["fraccion_disparos_aceptados"]}
        print(f"  {clave}: {v['valor']:.5f} ± {v['error']:.5f} | sesgo {sesgo:+.4f} "
              f"({tabla[clave]['sesgo_sigmas']:+.2f}σ) | aceptados {v['fraccion_disparos_aceptados']:.3f}",
              flush=True)
    print(f"  Executor {t_exec:.0f} s", flush=True)

    datos = {
        "AVISO": "Simulación de un HERMANO (exacto conocido y utilizable). No es el objetivo.",
        "tarea": "A9 · paso 5 (cambio del integrador 20:44): simulación de los hermanos 3π/16 y 5π/16",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": "FakeKingston", "modelo": str(MODELO_KINGSTON.relative_to(RAIZ)),
        "constructor": "problema.construct_ising_circuit(15, 8, theta)",
        "factor_t_ruido_verdadero": 1.0, "factor_s_modelo_mitigacion": 1.0,
        "hermano": nombre, "theta": theta, "exacto": exacto, "exacto_statevector": exacto_sv,
        "semilla_simulador": semilla, "aleatorizaciones": aleat, "disparos_por_aleatorizacion": 1,
        "opciones_pipeline": {**OPCIONES_SLC_QPU, "num_randomizations": aleat},
        "aer": "matrix_product_state sin truncamiento; único ruido: el modelo de Kingston de capa completa "
               "(slc.ruido_capa). Sin ruido de lectura ni fugas: TREX no aplicable.",
        "errores_de_capa_por_circuito": n_errores,
        "tabla": tabla, "metadatos": meta, "variantes": variantes,
        "segundos_clasico": t_clasico, "segundos_executor": t_exec,
    }
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
