"""Script de QPU del reto 4 (tarea C3 del agente C). Lo lanza UNA PERSONA, no el agente.

Flujo (AGENTE.md, C3):
  1. Aprendizaje de ruido con NoiseLearnerV3 sobre las capas únicas (comunes al espejo y a `circuit`).
  2. Justo después y en el mismo backend: UN solo trabajo del Executor con los elementos de SLC y de
     PNA (espejo y `circuit`), construidos con `preparar_items` de cada pipeline.

Por defecto `DRY_RUN = True`: no crea el servicio de IBM ni envía nada. Usa el backend falso
`BACKEND_DRY_RUN` y un modelo de ruido sustituto e imprime el plan (circuitos, disparos y tiempo
estimado de QPU), que también guarda en `resultados/qpu/plan_<fecha>.json`.

Para la QPU real (solo la persona; ver INSTRUCCIONES_QPU.md):
  - poner `DRY_RUN = False` en este archivo,
  - `$env:QPU_PERMITIDO="si"` (desactiva la guardia) y `$env:IBM_INSTANCE="<instancia>"`,
  - `.venv\\Scripts\\python.exe qpu\\ejecutar_qpu.py`
  Pide confirmación (escribir `si`) antes de cada trabajo y guarda los job IDs en `qpu/jobs.json`.
  Si un trabajo ya está en `qpu/jobs.json`, lo reutiliza en vez de reenviarlo.
"""

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "qpu"))
sys.stdout.reconfigure(encoding="utf-8")

import guardia_qpu  # noqa: F401,E402  (siempre lo primero que se importa de Qiskit)

import json  # noqa: E402
from datetime import datetime  # noqa: E402

import numpy as np  # noqa: E402

# ------------------------------------------------------------------------------------ ajustes
DRY_RUN = True
BACKEND_DRY_RUN = "FakeTorino"
FAMILIA_PROCESADOR = "Heron"  # filtro de least_busy, como en los cuadernos de material/

OPCIONES_APRENDIZAJE = {
    "num_randomizations": 32,
    "shots_per_randomization": 128,
    "layer_pair_depths": [1, 2, 4, 8],  # opción: [1, 2, 4, 8, 16]
    # Equivale al antiguo post_selection (edge, rx), que runtime 0.52.1 ya no acepta.
    # Decisión del vigilante (agentes/C/REVISAR.md, 2026-11-28 12:25): solo post_circuit.
    "bit_flip_checks": {
        "post_circuit": {"enable": True, "strategy": "edge", "x_pulse_type": "rx"},
    },
}
OPCIONES_SLC = {}  # se pasan tal cual a slc.preparar_items (vacío = valores por defecto del pipeline)
OPCIONES_PNA = {}  # ídem para pna.preparar_items

RUTA_JOBS = RAIZ / "qpu" / "jobs.json"
DIR_RESULTADOS = RAIZ / "resultados" / "qpu"


# ------------------------------------------------------------------------------- utilidades
def ahora():
    return datetime.now().astimezone()


def cargar_modulos():
    """Usa src/comun, src/slc y src/pna si existen; si no, los sustitutos de qpu/_sustitutos.py."""
    import _sustitutos as sus

    usados = {}
    try:
        from comun import preparacion as comun  # noqa: F401
        usados["comun"] = "src/comun/preparacion.py"
    except ImportError:
        comun = sus
        usados["comun"] = "SUSTITUTO qpu/_sustitutos.py"
    pipelines = {}
    for nombre, modulo, sustituto in (("SLC", "slc.pipeline", sus.SLCSustituto),
                                      ("PNA", "pna.pipeline", sus.PNASustituto)):
        try:
            pipelines[nombre] = __import__(modulo, fromlist=["preparar_items"])
            usados[nombre] = f"src/{modulo.replace('.', '/')}.py"
        except ImportError:
            pipelines[nombre] = sustituto
            usados[nombre] = f"SUSTITUTO qpu/_sustitutos.py ({sustituto.NOMBRE})"
    return comun, pipelines, usados


def cargar_jobs():
    if RUTA_JOBS.exists():
        return json.loads(RUTA_JOBS.read_text(encoding="utf-8"))
    return {}


def guardar_jobs(jobs):
    RUTA_JOBS.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")


def confirmar(texto):
    print(texto)
    return input("¿Enviar este trabajo a la QPU? Escribe 'si' para continuar: ").strip().lower() == "si"


# ------------------------------------------------------------------- preparación del problema
def preparar_problema(backend, layout, comun):
    """Transpila y encajona el espejo y `circuit` sobre la misma cadena física."""
    from problema import build_problem

    circuit, circuit_mirror, observable = build_problem()
    encajonados, unicos = {}, {}
    for nombre, qc in (("espejo", circuit_mirror), ("circuit", circuit)):
        isa = comun.transpilar(qc, backend, layout)
        encajonados[nombre], unicos[nombre] = comun.encajonar(isa)
    refs = {n: sorted(r for r in (ref_de(i) for i in u) if r) for n, u in unicos.items()}
    if refs["espejo"] != refs["circuit"]:
        raise RuntimeError(f"El espejo y circuit no comparten capas únicas: {refs}")
    medida = {n: [encajonados[n].find_bit(q).index for q in encajonados[n].data[-1].qubits]
              for n in encajonados}
    if medida["espejo"] != medida["circuit"]:
        raise RuntimeError("La caja de medida del espejo y la de circuit no coinciden")
    import _sustitutos as sus

    for nombre, boxed in encajonados.items():
        # clbit i debe medir el qubit físico layout[i] (qubit virtual i de `measure_active`).
        if sus.layout_desde_medidas(boxed) != list(layout):
            raise RuntimeError(f"{nombre}: el layout leído de las medidas no es la cadena pedida")
    obs_isa = comun.observable_isa(observable, layout, backend.num_qubits)
    return {"encajonados": encajonados, "unicos": unicos["espejo"], "refs": refs["espejo"],
            "observable_isa": obs_isa}


def ref_de(instruccion):
    for anotacion in getattr(instruccion.operation, "annotations", []):
        if type(anotacion).__name__ == "InjectNoise":
            return anotacion.ref
    return None


def construir_programa(problema_, modelo, backend, pipelines):
    """Un QuantumProgram con los elementos de SLC y de PNA (espejo y circuit)."""
    from qiskit_ibm_runtime import QuantumProgram

    import _sustitutos as sus

    shots = getattr(pipelines["SLC"], "SHOTS_POR_ALEATORIZACION", sus.SHOTS_POR_ALEATORIZACION)
    program = QuantumProgram(shots=shots, noise_maps=modelo)
    metadatos = {}
    for nombre, opciones in (("SLC", OPCIONES_SLC), ("PNA", OPCIONES_PNA)):
        antes = len(program.items)
        metadatos[nombre] = pipelines[nombre].preparar_items(
            program, problema_["encajonados"], problema_["observable_isa"], modelo, backend,
            **opciones)
        metadatos[nombre]["_items_programa"] = list(range(antes, len(program.items)))
    return program, metadatos


# ------------------------------------------------------------------------ estimación de tiempo
# Fórmula (CLAUDE.md §5 pide explicarla):
#   t_QPU ≈ Σ_circuitos  disparos · (rep_delay + T_circuito)
#   - rep_delay: `default_rep_delay` del backend.
#   - T_circuito (aprendizaje, profundidad d en pares): 2·d·(t_CZ + 2·t_1q) + t_medida
#     + (t_1q + t_medida) por la comprobación post-circuito.
#   - T_circuito (Executor): n_cajas_2q·(t_CZ + 2·t_1q) + 2·t_medida (medida final y de post-selección).
#   - Nº de circuitos de aprendizaje Lindblad: capas_únicas · len(layer_pair_depths) · 9 bases ·
#     num_randomizations (docstring de NoiseLearnerV3Options); TREX: num_randomizations · 1 base
#     (aproximación, no comprobada).
#   No incluye el tiempo fijo por trabajo ni la compilación, así que es una cota inferior. Contraste:
#   con la configuración del laboratorio SLC (64 aleatorizaciones, 5 profundidades) la fórmula da
#   ≈ 3,2 min, y el cuaderno cita «about 3 minutes».
def tiempos_backend(backend):
    """Duraciones medianas y rep_delay. Nunca falla: si falta un dato, ese término vale 0 y se anota
    en "avisos" (la estimación es solo informativa y no debe impedir el envío)."""
    t = backend.target
    avisos = []

    def mediana(op):
        try:
            d = [p.duration for p in t[op].values() if p is not None and p.duration]
        except KeyError:
            d = []
        if not d:
            avisos.append(f"sin duración de '{op}' (cuenta como 0 s)")
            return 0.0
        return float(np.median(d))

    try:
        rep = backend.configuration().default_rep_delay
    except Exception:  # noqa: BLE001 (cualquier backend sin ese dato)
        rep = None
    if rep is None:
        avisos.append("sin default_rep_delay (cuenta como 0 s)")
    return {"t_cz": mediana("cz"), "t_1q": mediana("sx"), "t_medida": mediana("measure"),
            "rep_delay": float(rep) if rep is not None else 0.0, "avisos": avisos}


def plan_aprendizaje(problema_, backend):
    tb = tiempos_backend(backend)
    o = OPCIONES_APRENDIZAJE
    n_capas = len(problema_["refs"])
    n_trex = len(problema_["unicos"]) - n_capas
    circuitos, segundos = 0, 0.0
    for d in o["layer_pair_depths"]:
        n = n_capas * 9 * o["num_randomizations"]
        dur = 2 * d * (tb["t_cz"] + 2 * tb["t_1q"]) + tb["t_medida"] + tb["t_1q"] + tb["t_medida"]
        circuitos += n
        segundos += n * o["shots_per_randomization"] * (tb["rep_delay"] + dur)
    n = n_trex * o["num_randomizations"]
    circuitos += n
    segundos += n * o["shots_per_randomization"] * (tb["rep_delay"] + tb["t_1q"] + 2 * tb["t_medida"])
    return {"capas_lindblad": n_capas, "cajas_trex": n_trex, "circuitos": circuitos,
            "disparos": circuitos * o["shots_per_randomization"], "segundos_qpu": segundos,
            "tiempos_backend": tb}


def plan_executor(program, metadatos, problema_, backend):
    tb = tiempos_backend(backend)
    n2q = {n: sum(1 for i in b.data if i.operation.name == "box"
                  and "cz" in i.operation.body.count_ops())
           for n, b in problema_["encajonados"].items()}
    detalle, circuitos, disparos, segundos = [], 0, 0, 0.0
    for estrategia, meta in metadatos.items():
        for circ, items in meta["items"].items():
            for etiqueta, indice in items.items():
                aleat = int(np.prod(program.items[indice].shape))
                dur = n2q[circ] * (tb["t_cz"] + 2 * tb["t_1q"]) + 2 * tb["t_medida"]
                dis = aleat * program.shots
                seg = dis * (tb["rep_delay"] + dur)
                detalle.append({"estrategia": estrategia, "circuito": circ, "elemento": etiqueta,
                                "indice": indice, "aleatorizaciones": aleat, "disparos": dis,
                                "gamma": (meta.get("gamma", {}).get(circ)
                                          if etiqueta == "mitigado" else None),
                                "segundos_qpu": seg})
                circuitos += aleat
                disparos += dis
                segundos += seg
    return {"items": detalle, "circuitos": circuitos, "disparos": disparos,
            "shots_por_aleatorizacion": program.shots, "segundos_qpu": segundos}


def imprimir_plan(backend, layout, usados, pa, pe, instancia):
    print("=" * 78)
    print(f"PLAN {'(DRY_RUN: no se envía nada)' if DRY_RUN else '(QPU REAL)'}")
    print(f"Backend: {backend.name}   Instancia (IBM_INSTANCE): {instancia or '(sin definir)'}")
    print(f"Cadena de 15 qubits: {layout}")
    print("Módulos: " + "; ".join(f"{k} = {v}" for k, v in usados.items()))
    print("-" * 78)
    print("Trabajo 1 · NoiseLearnerV3")
    print(f"  opciones: {json.dumps(OPCIONES_APRENDIZAJE, ensure_ascii=False)}")
    print(f"  capas Lindblad: {pa['capas_lindblad']}, cajas TREX: {pa['cajas_trex']}")
    print(f"  circuitos: {pa['circuitos']}, disparos: {pa['disparos']}, "
          f"tiempo de QPU estimado ≥ {pa['segundos_qpu']:.0f} s ({pa['segundos_qpu'] / 60:.1f} min)")
    print("-" * 78)
    print(f"Trabajo 2 · Executor (un solo trabajo, {pe['shots_por_aleatorizacion']} disparos por "
          "aleatorización)")
    for it in pe["items"]:
        g = f", γ = {it['gamma']:.3f} (γ² = {it['gamma'] ** 2:.2f})" if it["gamma"] else ""
        print(f"  [{it['indice']}] {it['estrategia']:4s} {it['circuito']:8s} {it['elemento']:12s} "
              f"{it['aleatorizaciones']} aleat. × {pe['shots_por_aleatorizacion']} = "
              f"{it['disparos']} disparos, ≥ {it['segundos_qpu']:.1f} s{g}")
    print(f"  total: {pe['circuitos']} circuitos, {pe['disparos']} disparos, tiempo de QPU estimado "
          f"≥ {pe['segundos_qpu']:.0f} s ({pe['segundos_qpu'] / 60:.1f} min)")
    print("-" * 78)
    total = pa["segundos_qpu"] + pe["segundos_qpu"]
    print(f"TOTAL estimado ≥ {total:.0f} s ({total / 60:.1f} min) de QPU (cota inferior, sin "
          "tiempo fijo por trabajo)")
    for aviso in pa["tiempos_backend"]["avisos"]:
        print(f"AVISO estimación: {aviso}")
    print("=" * 78)


def guardar_plan(backend, layout, usados, pa, pe, metadatos):
    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
    marca = ahora()
    ruta = DIR_RESULTADOS / f"plan_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    resumen_meta = {k: {c: v for c, v in m.items() if c != "plantillas"} for k, m in metadatos.items()}
    ruta.write_text(json.dumps({"fecha": marca.isoformat(), "dry_run": DRY_RUN,
                                "backend": backend.name, "layout": layout, "modulos": usados,
                                "opciones_aprendizaje": OPCIONES_APRENDIZAJE,
                                "aprendizaje": pa, "executor": pe, "metadatos": resumen_meta},
                               indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return ruta


def guardar_metadatos(metadatos):
    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
    ruta = DIR_RESULTADOS / f"metadatos_executor_{ahora().strftime('%Y%m%d_%H%M%S')}.json"
    ruta.write_text(json.dumps(metadatos, indent=2, ensure_ascii=False), encoding="utf-8")
    return ruta


# ------------------------------------------------------------------------------------- modos
def modo_dry_run():
    from qiskit_ibm_runtime import fake_provider

    import _sustitutos as sus
    from elegir_qubits import elegir_cadena

    instancia = os.environ.get("IBM_INSTANCE")
    backend = getattr(fake_provider, BACKEND_DRY_RUN)()
    comun, pipelines, usados = cargar_modulos()
    usados["modelo de ruido"] = "SUSTITUTO (errores del backend falso; en QPU sale de NoiseLearnerV3)"
    layout = elegir_cadena(backend)["cadena"]
    problema_ = preparar_problema(backend, layout, comun)
    modelo = sus.modelo_sustituto(problema_["unicos"], problema_["encajonados"]["espejo"], backend)
    program, metadatos = construir_programa(problema_, modelo, backend, pipelines)
    pa = plan_aprendizaje(problema_, backend)
    pe = plan_executor(program, metadatos, problema_, backend)
    imprimir_plan(backend, layout, usados, pa, pe, instancia)
    print(f"Plan guardado en {guardar_plan(backend, layout, usados, pa, pe, metadatos).relative_to(RAIZ)}")


def modo_qpu():
    if os.environ.get("QPU_PERMITIDO", "").lower() != "si":
        sys.exit("Falta $env:QPU_PERMITIDO=\"si\" (solo la persona lo pone). No se envía nada.")
    instancia = os.environ.get("IBM_INSTANCE")
    if not instancia:
        sys.exit("Falta $env:IBM_INSTANCE con la instancia de IBM Quantum. No se envía nada.")

    from qiskit_ibm_runtime import Executor, QiskitRuntimeService
    from qiskit_ibm_runtime.noise_learner_v3 import NoiseLearnerV3

    service = QiskitRuntimeService(instance=instancia)
    flujo_qpu(service, instancia, NoiseLearnerV3, Executor)


def flujo_qpu(service, instancia, NoiseLearnerV3, Executor):
    """La rama real, con el servicio y las clases recibidos como argumentos (así se puede probar
    con dobles locales en qpu/prueba_flujo_qpu.py sin tocar la guardia)."""
    from elegir_qubits import elegir_cadena

    jobs = cargar_jobs()
    comun, pipelines, usados = cargar_modulos()

    # Backend: el del aprendizaje ya hecho (mismo backend para los dos trabajos) o least_busy.
    if "aprendizaje" in jobs:
        nombre = jobs["aprendizaje"]["backend"]
        print(f"Reutilizo el aprendizaje {jobs['aprendizaje']['job_id']} en {nombre}")
    else:
        nombre = service.least_busy(
            operational=True, simulator=False,
            filters=lambda b: b.processor_type.get("family") == FAMILIA_PROCESADOR).name
    backend = service.backend(nombre, use_fractional_gates=True)  # se vuelve a pedir con rx nativa
    # La cadena se fija con el primer trabajo y se reutiliza, para que coincida con el modelo.
    layout = jobs.get("aprendizaje", {}).get("layout") or elegir_cadena(backend)["cadena"]
    problema_ = preparar_problema(backend, layout, comun)
    pa = plan_aprendizaje(problema_, backend)

    # --- Trabajo 1: aprendizaje de ruido
    if "aprendizaje" in jobs:
        trabajo_nl = service.job(jobs["aprendizaje"]["job_id"])
    else:
        if not confirmar(f"Trabajo 1 · NoiseLearnerV3 en {backend.name}, cadena {layout}\n"
                         f"  {pa['circuitos']} circuitos, {pa['disparos']} disparos, "
                         f"≥ {pa['segundos_qpu']:.0f} s de QPU estimados\n"
                         f"  opciones: {json.dumps(OPCIONES_APRENDIZAJE)}"):
            sys.exit("Cancelado por la persona. No se ha enviado nada.")
        trabajo_nl = NoiseLearnerV3(mode=backend, options=OPCIONES_APRENDIZAJE).run(problema_["unicos"])
        jobs["aprendizaje"] = {"job_id": trabajo_nl.job_id(), "backend": backend.name,
                               "layout": layout, "fecha": ahora().isoformat(),
                               "opciones": OPCIONES_APRENDIZAJE}
        guardar_jobs(jobs)
        print(f"Enviado aprendizaje: {trabajo_nl.job_id()} (guardado en {RUTA_JOBS})")
    if trabajo_nl.backend().name != backend.name:
        sys.exit(f"El aprendizaje es de {trabajo_nl.backend().name}, no de {backend.name}")
    print("Esperando el resultado del aprendizaje...")
    resultado_nl = trabajo_nl.result()
    modelo = resultado_nl.to_dict(problema_["unicos"], require_refs=False)

    # --- Trabajo 2: un solo Executor con SLC y PNA
    if "executor" in jobs:
        print(f"El Executor ya está enviado: {jobs['executor']['job_id']}. Posprocesa con "
              "qpu/posprocesar.py")
        return
    program, metadatos = construir_programa(problema_, modelo, backend, pipelines)
    pe = plan_executor(program, metadatos, problema_, backend)
    imprimir_plan(backend, layout, usados, pa, pe, instancia)
    if not confirmar(f"Trabajo 2 · Executor en {backend.name}: {pe['circuitos']} circuitos, "
                     f"{pe['disparos']} disparos, ≥ {pe['segundos_qpu']:.0f} s de QPU estimados"):
        sys.exit("Cancelado por la persona. El aprendizaje queda guardado para reutilizarlo.")
    ruta_meta = guardar_metadatos(metadatos)
    trabajo_ex = Executor(mode=backend).run(program)
    jobs["executor"] = {"job_id": trabajo_ex.job_id(), "backend": backend.name, "layout": layout,
                        "fecha": ahora().isoformat(),
                        "metadatos": str(ruta_meta.relative_to(RAIZ)).replace("\\", "/"),
                        "modulos": usados}
    guardar_jobs(jobs)
    print(f"Enviado Executor: {trabajo_ex.job_id()} (guardado en {RUTA_JOBS}). "
          "Cuando termine: .venv\\Scripts\\python.exe qpu\\posprocesar.py")


if __name__ == "__main__":
    modo_dry_run() if DRY_RUN else modo_qpu()
