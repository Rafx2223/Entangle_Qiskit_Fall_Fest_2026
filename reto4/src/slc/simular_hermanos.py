"""A9 · paso 5: simulación de los circuitos hermanos con SLC (encargo del integrador, 28/11 ~20:10).

Montaje de A7/A8: FakeKingston, layout del modelo de ibm_kingston, ruido verdadero = el modelo aprendido
(t = 1,0) de capa completa con slc.ruido_capa (Aer MPS sin truncamiento; único ruido), mitigación con el
mismo modelo, opciones de la QPU (lote v2), 4096 aleatorizaciones × 1 disparo.

Variantes: todas las que devuelve slc.pipeline.posprocesar sin mapa de medida: sin post-selección,
"node" y "edge", **sin TREX**. TREX no se puede aplicar aquí: el modelo de Kingston guardado solo tiene
las capas de CZ (no hay mapa de la caja de medidas) y el simulador no tiene ruido de lectura.
El exacto de cada hermano es conocido (Statevector) y se puede usar: para eso están los hermanos.

Uso (desde reto4/):
  .venv\\Scripts\\python.exe src\\slc\\simular_hermanos.py <pi_8|3pi_8> [aleat] [semilla]
Salida: resultados/slc/a9/sim_<nombre>_<aleat>x1_semilla<semilla>.json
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

RAIZ = _SRC.parent
SALIDA = RAIZ / "resultados" / "slc" / "a9"
OPCIONES_SLC_QPU = {"incluir_sin_mitigar": False}  # = qpu/ejecutar_qpu.py, OPCIONES_SLC (lote v2)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from qiskit_ibm_runtime import QuantumProgram
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    from comun.modelo_ruido_io import cargar_modelo
    from slc import ruido_capa
    from slc.hermanos import ANGULOS, MODELO_KINGSTON, preparar_hermanos
    from slc.pipeline import posprocesar, preparar_items

    nombre = sys.argv[1]
    aleat = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    semilla = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    if nombre not in ANGULOS:
        raise ValueError(f"hermano: {list(ANGULOS)}")
    ruta = SALIDA / f"sim_{nombre}_{aleat}x1_semilla{semilla}.json"
    if ruta.exists():
        raise FileExistsError(f"{ruta} ya existe (regla 8: no se sobrescribe)")
    t0 = time.time()

    backend = FakeKingston()
    modelo, meta_modelo = cargar_modelo(MODELO_KINGSTON)
    layout = list(meta_modelo["layout"])
    h = preparar_hermanos(backend, layout, {nombre: ANGULOS[nombre]})[nombre]  # comprueba las capas

    program = QuantumProgram(shots=1, noise_maps=modelo)
    meta = preparar_items(program, h["boxed"], h["observable_isa"], modelo, backend, layout=h["layout"],
                          observable=h["observable"], num_randomizations=aleat, elementos=("circuit",),
                          **OPCIONES_SLC_QPU)
    meta = json.loads(json.dumps(meta))
    m = meta["circuitos"]["circuit"]
    t_clasico = time.time() - t0
    print(f"{nombre} (θ = {h['theta']:.6f}, exacto {h['exacto']:.6f}): γ = {m['gamma']:.4f} "
          f"(γ² {m['gamma'] ** 2:.3f}), sesgo acotado {m['sesgo_acotado']:.2e}, parte clásica {t_clasico:.0f} s",
          flush=True)

    t1 = time.time()
    res, n_errores = ruido_capa.ejecutar(program, modelo, semilla)
    t_exec = time.time() - t1
    if n_errores != [16]:
        raise RuntimeError(f"Se esperaban 16 errores de capa por circuito y hay {n_errores}")
    variantes = posprocesar(res, meta, None)["variantes"]["circuit"]
    tabla = {}
    for clave, v in variantes.items():
        err = abs(v["valor"] - h["exacto"])
        tabla[clave] = {"valor": v["valor"], "error": v["error"], "abs_error_vs_exacto": err,
                        "abs_error_sigmas": err / v["error"] if v["error"] else float("nan"),
                        "fraccion_disparos_aceptados": v["fraccion_disparos_aceptados"]}
        print(f"  {clave}: {v['valor']:.5f} ± {v['error']:.5f} | |x − exacto| = {err:.4f} "
              f"({tabla[clave]['abs_error_sigmas']:.2f}σ) | aceptados {v['fraccion_disparos_aceptados']:.3f}",
              flush=True)
    print(f"  Executor {t_exec:.0f} s", flush=True)

    datos = {
        "AVISO": "Simulación de un HERMANO (exacto conocido y utilizable). No es el objetivo.",
        "tarea": "A9 · paso 5: simulación de los circuitos hermanos",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": "FakeKingston", "modelo": str(MODELO_KINGSTON.relative_to(RAIZ)),
        "factor_t_ruido_verdadero": 1.0, "factor_s_modelo_mitigacion": 1.0,
        "hermano": nombre, "theta": h["theta"], "exacto": h["exacto"], "semilla_simulador": semilla,
        "aleatorizaciones": aleat, "disparos_por_aleatorizacion": 1,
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
