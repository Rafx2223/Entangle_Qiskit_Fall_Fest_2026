"""A7 · comprobación 3 de la normalización por espejo (encargo del integrador, 28/11 ~18:15).

Ruido "verdadero": el modelo aprendido en ibm_kingston (resultados/comun/
modelo_ruido_ibm_kingston_20261128.json), COMPLETO (con los términos de diafonía en aristas sin CZ),
inyectado por capa con slc.ruido_capa (Aer MPS sin truncamiento; es el único ruido de la simulación:
sin lectura ni fugas). simulador_con_modelo no sirve aquí: solo pone errores sobre los qubits de cada
CZ (decisión del vigilante, REVISAR.md 28/11 18:23: opción b).
Modelo de mitigación DESAJUSTADO: el mismo con todas las tasas × s (PauliLindbladMap.scale_rates). Se
pasa a preparar_items (cotas, local_scales, γ) y a noise_maps del QuantumProgram; el simulador sigue
con el ruido verdadero.

Opciones del pipeline: las de la QPU (qpu/ejecutar_qpu.py, modo lote v2): las del laboratorio
(slc.nucleo.OPCIONES_LAB) con incluir_sin_mitigar=False. Variante usada: sin post-selección y sin
TREX ("sin_ps_sin_trex"), porque en simulación no hay ruido de lectura ni fugas.

Uso (backend: FakeKingston, mismo mapa de acoplamiento que ibm_kingston):
  .venv\\Scripts\\python.exe src\\slc\\comprobacion3.py <s> <elemento> [aleat] [semilla]
  elemento: circuit | espejo_corto
Salida: resultados/slc/comprobacion3/c3_<elemento>_s<s>_<aleat>x1_semilla<semilla>.json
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

from qiskit_ibm_runtime import QuantumProgram  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeKingston  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import encajonar, observable_isa, transpilar  # noqa: E402
from comun.referencia import cargar_referencia  # noqa: E402
from problema import build_problem  # noqa: E402
from slc import ruido_capa  # noqa: E402
from slc.pipeline import espejo_corto, posprocesar, preparar_items  # noqa: E402

RAIZ = _SRC.parent
MODELO = RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json"
SALIDA = RAIZ / "resultados" / "slc" / "comprobacion3"
OPCIONES_SLC_QPU = {"incluir_sin_mitigar": False}  # = qpu/ejecutar_qpu.py, OPCIONES_SLC (lote v2)
VARIANTE = "sin_ps_sin_trex"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s = float(sys.argv[1])
    elemento = sys.argv[2]
    aleat = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
    semilla = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    if elemento not in ("circuit", "espejo_corto"):
        raise ValueError("elemento: circuit | espejo_corto")
    t0 = time.time()

    backend = FakeKingston()
    circuit, _, obs = build_problem()
    verdadero, meta_modelo = cargar_modelo(MODELO)
    layout = list(meta_modelo["layout"])
    mitigacion = {ref: plm.scale_rates(s) for ref, plm in verdadero.items()}

    qc = circuit if elemento == "circuit" else espejo_corto()
    boxed, _ = encajonar(transpilar(qc, backend, layout))
    obs_isa = observable_isa(obs, layout, backend.num_qubits)

    program = QuantumProgram(shots=1, noise_maps=mitigacion)
    kw = {"boxed_espejo_corto": boxed} if elemento == "espejo_corto" else {}
    meta = preparar_items(program, boxed, obs_isa, mitigacion, backend, layout=layout, observable=obs,
                          num_randomizations=aleat, elementos=(elemento,), **OPCIONES_SLC_QPU, **kw)
    meta = json.loads(json.dumps(meta))
    m = meta["circuitos"][elemento]
    t_clasico = time.time() - t0
    print(f"s={s} {elemento}: γ = {m['gamma']:.4f} (γ² {m['gamma'] ** 2:.3f}), sesgo acotado "
          f"{m['sesgo_acotado']:.2e}, parte clásica {t_clasico:.0f} s", flush=True)

    # Ruido verdadero de CAPA COMPLETA (opción b del vigilante, 18:23): slc.ruido_capa, validado en
    # comprobacion3_validar.py contra simulador_con_modelo con el modelo recortado a las CZ.
    t = time.time()
    res, n_errores = ruido_capa.ejecutar(program, verdadero, semilla)
    t_exec = time.time() - t
    if n_errores != [16]:
        raise RuntimeError(f"Se esperaban 16 errores de capa por circuito y hay {n_errores}")
    salida = posprocesar(res, meta, None)
    variantes = salida["variantes"][elemento]
    v = variantes[VARIANTE]

    exacto = {"circuit": cargar_referencia()["circuit"], "espejo_corto": 1.0}[elemento]
    print(f"  {VARIANTE}: {v['valor']:.5f} ± {v['error']:.5f} | |x − exacto| = "
          f"{abs(v['valor'] - exacto) / v['error']:.2f} σ | Executor {t_exec:.0f} s", flush=True)

    datos = {
        "AVISO": "Simulación (ruido de ibm_kingston inyectado). El exacto es SOLO para calibrar (regla 3).",
        "tarea": "A7 · comprobación 3 de la normalización por espejo",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": "FakeKingston", "modelo_verdadero": str(MODELO.relative_to(RAIZ)),
        "factor_s_modelo_mitigacion": s, "elemento": elemento, "semilla_simulador": semilla,
        "aleatorizaciones": aleat, "disparos_por_aleatorizacion": 1,
        "opciones_pipeline": {**OPCIONES_SLC_QPU, "num_randomizations": aleat},
        "aer": "matrix_product_state sin truncamiento; único ruido: el modelo verdadero de capa completa "
               "(14 qubits, con diafonía) tras las CZ de cada caja (slc.ruido_capa)",
        "errores_de_capa_por_circuito": n_errores,
        "variante": VARIANTE, "valor": v, "exacto_calibracion": exacto,
        "metadatos": meta, "variantes": variantes,
        "segundos_clasico": t_clasico, "segundos_executor": t_exec,
    }
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / f"c3_{elemento}_s{s:.1f}_{aleat}x1_semilla{semilla}.json"
    if ruta.exists():
        raise FileExistsError(f"{ruta} ya existe (regla 8: no se sobrescribe)")
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
