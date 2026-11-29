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
# MODO LOTE (28/11, tras la ejecución 1): se configura con variables de entorno, sin editar código.
#   QPU_DRY_RUN=no   → QPU real (además hace falta QPU_PERMITIDO=si). Por defecto: prueba en seco.
#   QPU_NOMBRE=ana_1 → carpeta propia resultados/qpu/lote/ana_1/ (jobs.json, metadatos, posprocesado).
#                      Un nombre nuevo por ejecución (ana_1, ana_2...): cada una con su aprendizaje.
#   QPU_BACKEND=ibm_kingston → backend fijo en vez de least_busy.
DRY_RUN = os.environ.get("QPU_DRY_RUN", "si").strip().lower() != "no"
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
# Modo lote v2 (integrador, 28/11 17:45): sin los elementos sin mitigar (ya los tenemos de las
# ejecuciones 1 y 2) y el doble de aleatorizaciones en los mitigados: mismo coste, σ/√2.
OPCIONES_SLC = {"incluir_sin_mitigar": False}
OPCIONES_PNA = {}  # ídem para pna.preparar_items

# Disparos y aleatorizaciones del Executor: PARÁMETROS, no se fijan aquí (decisión del vigilante,
# 14:20, Q3). Los valores de abajo son PROVISIONALES: el integrador los elige con la tabla que imprime
# el DRY_RUN (TABLA_DISPAROS × TABLA_ALEATORIZACIONES).
SHOTS_POR_ALEATORIZACION = 16   # `shots` del QuantumProgram: global, compartido por SLC y PNA
NUM_RANDOMIZATIONS_SLC = 8192   # aleatorizaciones de cada elemento de SLC
NUM_RANDOMIZATIONS_PNA = 4096   # aleatorizaciones de cada elemento de PNA (el sin mitigar de B usa
#                                 su valor por defecto, 512: decisión del integrador, ~16:12)
# 16 × 4096 confirmado por el integrador (~16:12).
ALEATORIZACIONES_PROPUESTAS = [2048, 1024, 512, 256, 128]  # si tras el aprendizaje no cabe 4096
OPCION_ALEATORIZACIONES = "num_randomizations"  # nombre de la opción en preparar_items
TABLA_DISPAROS = [4, 16, 64]
TABLA_ALEATORIZACIONES = [256, 1024, 4096]
PRESUPUESTO_QPU_S = 450  # tope total (aprendizaje incluido) de la decisión del integrador (~15:52)

# Espejos de control en el trabajo del Executor (contrato v2; decisión del vigilante, 14:20, Q1).
# Cada uno añade elementos (y tiempo de QPU) a SLC y a PNA. `circuit` va siempre.
INCLUIR_ESPEJO_CORTO = True       # espejo corto (4+4 pasos, ideal 1): decide entre SLC y PNA
INCLUIR_ESPEJO_COMPLETO = False   # espejo completo (8+8 pasos, ideal 1): solo si sobra presupuesto
PASOS_ESPEJO_CORTO = 4

# HERMANOS (integrador, 28/11 ~20:30; regla en qpu/REGLA_HERMANOS.md): el mismo circuito con otro ángulo
# de rx (mismas capas → mismo modelo de ruido), cuyo exacto sí se conoce. Solo si QPU_HERMANOS=si.
# Cada hermano lleva las MISMAS aleatorizaciones que `circuit` (solo el elemento mitigado).
_H = os.environ.get("QPU_HERMANOS", "").strip().lower()
INCLUIR_HERMANOS = _H in ("si", "sí", "4", "clifford")
HERMANOS = {"hermano_3pi16": 3 / 16, "hermano_5pi16": 5 / 16}  # ángulo de rx en unidades de π
if _H == "4":  # confirmación (REGLA_HERMANOS.md, 29/11 ~00:50): 4 ángulos, la mitad de aleatorizaciones cada uno
    HERMANOS = {"hermano_3pi16": 3 / 16, "hermano_7pi32": 7 / 32, "hermano_9pi32": 9 / 32, "hermano_5pi16": 5 / 16}
if _H == "clifford":  # REGLA_HERMANOS.md, 29/11 ~07:50 (v2 ~08:10): 2 cercanos + 2 Clifford (rx = π/2 → 0; rx = π → 1)
    HERMANOS = {"hermano_3pi16": 3 / 16, "hermano_5pi16": 5 / 16, "hermano_pi2": 1 / 2, "hermano_pi": 1.0}
    # Sin espejo corto (v2): los datos muestran que no predice el circuito (r = 0,15); la alarma de fallos
    # gruesos la hacen los hermanos, que tienen respuesta conocida. Ahorra ~33 s de QPU por ejecución.
    INCLUIR_ESPEJO_CORTO = False
# PRUEBA DE INYECCIÓN (REGLA_HERMANOS.md, 29/11 ~08:35): como «clifford» y, además, el circuito y los 4 hermanos
# mitigados con el modelo ESCALADO por ESCALA_INYECCION (sesgo conocido y grande, en la misma ejecución).
INYECCION = _H == "inyeccion"
ESCALA_INYECCION = 0.7
if INYECCION:
    HERMANOS = {"hermano_3pi16": 3 / 16, "hermano_5pi16": 5 / 16, "hermano_pi2": 1 / 2, "hermano_pi": 1.0}
    INCLUIR_ESPEJO_CORTO = False
    INCLUIR_HERMANOS = True
    # 29/11 ~09:15 (antes de datos): 2 ejecuciones en una cuenta de 10 min → los 10 elementos con 3584
    # aleatorizaciones cada uno (coste real medido: ~4,5 min por ejecución).
    NUM_RANDOMIZATIONS_SLC = int(os.environ.get("QPU_ALEAT", "3584"))  # QPU_ALEAT: prueba de deriva (29/11 ~09:50)
FRACCION_ALEAT_HERMANOS = 0.5 if _H in ("4", "clifford") else 1.0

RUTA_JOBS = RAIZ / "qpu" / "jobs.json"
DIR_RESULTADOS = RAIZ / "resultados" / "qpu"

NOMBRE_LOTE = os.environ.get("QPU_NOMBRE", "").strip().lower()
if NOMBRE_LOTE:
    import re as _re
    if not _re.fullmatch(r"[a-z0-9_-]{1,40}", NOMBRE_LOTE):
        sys.exit("QPU_NOMBRE solo puede tener letras minúsculas, números, '_' y '-' (p. ej. ana_1)")
    DIR_RESULTADOS = RAIZ / "resultados" / "qpu" / "lote" / NOMBRE_LOTE
    RUTA_JOBS = DIR_RESULTADOS / "jobs.json"
    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
BACKEND_ELEGIDO = os.environ.get("QPU_BACKEND", "").strip()


# ------------------------------------------------------------------------------- utilidades
def ahora():
    return datetime.now().astimezone()


def cargar_modulos():
    """Usa src/comun, src/slc y src/pna si EXISTEN sus archivos; si no, los sustitutos.

    Si el archivo existe pero falla al importarse, el error se propaga (no se cambia en silencio a
    un sustituto: hallazgo 1 de la revisión independiente)."""
    import importlib

    import _sustitutos as sus

    usados = {}
    if (RAIZ / "src" / "comun" / "preparacion.py").exists():
        comun = importlib.import_module("comun.preparacion")
        usados["comun"] = "src/comun/preparacion.py"
    else:
        comun = sus
        usados["comun"] = "SUSTITUTO qpu/_sustitutos.py"
    pipelines = {}
    for nombre, carpeta, sustituto in (("SLC", "slc", sus.SLCSustituto),
                                       ("PNA", "pna", sus.PNASustituto)):
        if (RAIZ / "src" / carpeta / "pipeline.py").exists():
            pipelines[nombre] = importlib.import_module(f"{carpeta}.pipeline")
            usados[nombre] = f"src/{carpeta}/pipeline.py"
        else:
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
    respuesta = input("¿Enviar este trabajo a la QPU? Escribe 'si' para continuar: ")
    return respuesta.strip().lower() in ("si", "sí")


# ------------------------------------------------------------------- preparación del problema
def espejo_corto(pasos=None):
    """`pasos` pasos adelante + los mismos atrás, construido igual que el espejo de
    `problema.build_problem` (sin tocar problema.py). Ideal ⟨Z6Z7⟩ = 1."""
    from qiskit import QuantumCircuit

    from problema import NUM_QUBITS, RX_ANGLE, construct_ising_circuit

    corto = construct_ising_circuit(NUM_QUBITS, pasos or PASOS_ESPEJO_CORTO, RX_ANGLE)
    espejo = QuantumCircuit(NUM_QUBITS)
    espejo.compose(corto, inplace=True)
    espejo.barrier()
    espejo.compose(corto.inverse(), inplace=True)
    return espejo


def preparar_problema(backend, layout, comun):
    """Transpila y encajona `circuit` (y los espejos incluidos) sobre la misma cadena física."""
    from problema import build_problem

    circuit, circuit_mirror, observable = build_problem()
    circuitos = {"circuit": circuit}
    if INCLUIR_ESPEJO_COMPLETO:
        circuitos["espejo"] = circuit_mirror
    if INCLUIR_ESPEJO_CORTO:
        circuitos["espejo_corto"] = espejo_corto()
    if INCLUIR_HERMANOS:
        from problema import NUM_QUBITS, NUM_TROTTER_STEPS, construct_ising_circuit

        for nombre, fraccion in HERMANOS.items():
            circuitos[nombre] = construct_ising_circuit(NUM_QUBITS, NUM_TROTTER_STEPS, fraccion * np.pi)
    encajonados, unicos = {}, {}
    for nombre, qc in circuitos.items():
        isa = comun.transpilar(qc, backend, layout)
        encajonados[nombre], unicos[nombre] = comun.encajonar(isa)
    refs = {n: sorted(r for r in (ref_de(i) for i in u) if r) for n, u in unicos.items()}
    if any(r != refs["circuit"] for r in refs.values()):
        raise RuntimeError(f"Los circuitos no comparten capas únicas (hay que aprender más): {refs}")
    medida = {n: [encajonados[n].find_bit(q).index for q in encajonados[n].data[-1].qubits]
              for n in encajonados}
    if any(m != medida["circuit"] for m in medida.values()):
        raise RuntimeError("Las cajas de medida de los circuitos no coinciden")
    import _sustitutos as sus

    for nombre, boxed in encajonados.items():
        # clbit i debe medir el qubit físico layout[i] (qubit virtual i de `measure_active`).
        if sus.layout_desde_medidas(boxed) != list(layout):
            raise RuntimeError(f"{nombre}: el layout leído de las medidas no es la cadena pedida")
    unicos_c = unicos["circuit"]
    # La caja de medida (TREX) tiene que ser la última aprendida: posprocesar usa resultado[-1].
    if ref_de(unicos_c[-1]) is not None or "measure" not in unicos_c[-1].operation.body.count_ops():
        raise RuntimeError("La última instrucción única no es la caja de medida")
    obs_isa = comun.observable_isa(observable, layout, backend.num_qubits)
    return {"encajonados": encajonados, "unicos": unicos_c, "refs": refs["circuit"],
            "observable_isa": obs_isa, "observable": observable, "layout": list(layout)}


def ref_de(instruccion):
    for anotacion in getattr(instruccion.operation, "annotations", []):
        if type(anotacion).__name__ == "InjectNoise":
            return anotacion.ref
    return None


def construir_programa(problema_, modelo, backend, pipelines):
    """Un QuantumProgram con los elementos de SLC y de PNA (circuit y espejos incluidos)."""
    from qiskit_ibm_runtime import QuantumProgram

    program = QuantumProgram(shots=SHOTS_POR_ALEATORIZACION, noise_maps=modelo)
    enc = problema_["encajonados"]
    metadatos = {}
    for nombre, opciones in (
            ("SLC", {**OPCIONES_SLC, OPCION_ALEATORIZACIONES: NUM_RANDOMIZATIONS_SLC}),
            # PNA fuera (integrador, 28/11 16:52): con el modelo real de ibm_fez los términos con X/Y
            # pesan 7,0 % (circuit) y 10,9 % (espejo corto); PNA solo mide la base Z (ver src/pna/pipeline.py).
            # ("PNA", {**OPCIONES_PNA, OPCION_ALEATORIZACIONES: NUM_RANDOMIZATIONS_PNA}),
            ):
        antes = len(program.items)
        metadatos[nombre] = pipelines[nombre].preparar_items(
            program, enc["circuit"], problema_["observable_isa"], modelo, backend,
            boxed_espejo=enc.get("espejo"), boxed_espejo_corto=enc.get("espejo_corto"),
            layout=problema_["layout"], observable=problema_["observable"], **opciones)
        metadatos[nombre]["_items_programa"] = list(range(antes, len(program.items)))
    for nombre, fraccion in (HERMANOS.items() if INCLUIR_HERMANOS else ()):
        antes = len(program.items)
        clave = f"SLC_{nombre}"
        metadatos[clave] = pipelines["SLC"].preparar_items(
            program, enc[nombre], problema_["observable_isa"], modelo, backend,
            layout=problema_["layout"], observable=problema_["observable"], elementos=("circuit",),
            **{**OPCIONES_SLC, OPCION_ALEATORIZACIONES: max(1, int(NUM_RANDOMIZATIONS_SLC * FRACCION_ALEAT_HERMANOS))})
        metadatos[clave]["_items_programa"] = list(range(antes, len(program.items)))
        metadatos[clave]["hermano"] = {"nombre": nombre, "rx_en_pi": fraccion,
                                       "exacto": exacto_hermano(fraccion)}
    if INYECCION:  # mismos circuitos, modelo escalado por s; el del objetivo NO lleva exacto (no se usa para decidir)
        n_esc = max(1, int(NUM_RANDOMIZATIONS_SLC * FRACCION_ALEAT_HERMANOS))
        etiqueta = f"s{round(ESCALA_INYECCION * 100):03d}"
        for nombre, fraccion in [("objetivo", None), *HERMANOS.items()]:
            antes = len(program.items)
            clave = f"SLC_esc_{etiqueta}_{nombre}"
            metadatos[clave] = pipelines["SLC"].preparar_items(
                program, enc["circuit" if fraccion is None else nombre], problema_["observable_isa"], modelo,
                backend, layout=problema_["layout"], observable=problema_["observable"], elementos=("circuit",),
                escala_modelo=ESCALA_INYECCION, **{**OPCIONES_SLC, OPCION_ALEATORIZACIONES: n_esc})
            metadatos[clave]["_items_programa"] = list(range(antes, len(program.items)))
            metadatos[clave]["escalado"] = {"nombre": nombre, "escala_modelo": ESCALA_INYECCION,
                                            "rx_en_pi": 0.25 if fraccion is None else fraccion,
                                            "exacto": None if fraccion is None else exacto_hermano(fraccion)}
    return program, metadatos


def exacto_hermano(fraccion):
    """⟨Z6Z7⟩ exacto (Statevector) del hermano con rx = fraccion·π. Solo para los hermanos (regla 3)."""
    from qiskit.quantum_info import Statevector

    from problema import NUM_QUBITS, NUM_TROTTER_STEPS, build_problem, construct_ising_circuit

    observable = build_problem()[2]
    qc = construct_ising_circuit(NUM_QUBITS, NUM_TROTTER_STEPS, fraccion * np.pi)
    return float(Statevector(qc).expectation_value(observable).real)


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
    """Plan del Executor. Nunca falla: si los metadatos de un pipeline real no tienen la forma
    esperada (INTERFAZ.md no la fija), da un resumen mínimo con un aviso (hallazgo 5 de la revisión)."""
    try:
        return _plan_executor(program, metadatos, problema_, backend)
    except Exception as exc:  # noqa: BLE001
        aleat = sum(int(np.prod(it.shape)) for it in program.items)
        return {"items": [], "circuitos": aleat, "disparos": aleat * program.shots,
                "shots_por_aleatorizacion": program.shots, "segundos_qpu": float("nan"),
                "aviso": f"plan detallado no disponible ({type(exc).__name__}: {exc})"}


def items_y_gamma(meta):
    """{circuito: {"mitigado": índice, "sin_mitigar": índice}} y {circuito: γ} desde los metadatos de
    un pipeline. Admite los dos formatos que hay hoy: el de los sustitutos (meta["items"],
    meta["gamma"]) y el de src/slc/pipeline.py de A (meta["circuitos"][c]["indice_mitigado" /
    "indice_sin_mitigar" / "gamma"]). Si no es ninguno de los dos, KeyError (el plan da un aviso)."""
    if "items" in meta:
        return meta["items"], meta.get("gamma", {})
    items, gamma = {}, {}
    for circ, m in meta["circuitos"].items():
        items[circ] = {"mitigado": m["indice_mitigado"]}
        if m.get("indice_sin_mitigar") is not None:
            items[circ]["sin_mitigar"] = m["indice_sin_mitigar"]
        gamma[circ] = m.get("gamma")
    return items, gamma


def _plan_executor(program, metadatos, problema_, backend):
    tb = tiempos_backend(backend)
    n2q = {n: sum(1 for i in b.data if i.operation.name == "box"
                  and "cz" in i.operation.body.count_ops())
           for n, b in problema_["encajonados"].items()}
    detalle, circuitos, disparos, segundos = [], 0, 0, 0.0
    for estrategia, meta in metadatos.items():
        items_meta, gamma_meta = items_y_gamma(meta)
        for circ, items in items_meta.items():
            for etiqueta, indice in items.items():
                aleat = int(np.prod(program.items[indice].shape))
                dur = n2q[circ] * (tb["t_cz"] + 2 * tb["t_1q"]) + 2 * tb["t_medida"]
                dis = aleat * program.shots
                seg = dis * (tb["rep_delay"] + dur)
                detalle.append({"estrategia": estrategia, "circuito": circ, "elemento": etiqueta,
                                "indice": indice, "aleatorizaciones": aleat, "disparos": dis,
                                "segundos_por_disparo": tb["rep_delay"] + dur,
                                "gamma": (gamma_meta.get(circ) if etiqueta == "mitigado" else None),
                                "segundos_qpu": seg})
                circuitos += aleat
                disparos += dis
                segundos += seg
    return {"items": detalle, "circuitos": circuitos, "disparos": disparos,
            "shots_por_aleatorizacion": program.shots, "segundos_qpu": segundos}


def tabla_tiempos(pa, pe):
    """Tiempo de QPU estimado (misma fórmula) para cada combinación disparos × aleatorizaciones
    (decisión del vigilante, 14:20, Q3), con los mismos elementos que el plan actual. Como el tiempo es
    lineal, se da por estrategia (SLC, PNA, con esas aleatorizaciones en cada elemento) y el total con
    el aprendizaje de ruido. Para mezclar aleatorizaciones distintas por estrategia, sumar
    aprendizaje + SLC de una fila + PNA de otra."""
    if not pe["items"]:
        return None
    por_disparo = {}
    for it in pe["items"]:
        por_disparo[it["estrategia"]] = por_disparo.get(it["estrategia"], 0.0) + it["segundos_por_disparo"]
    n_elementos = len(pe["items"])
    filas = []
    for s in TABLA_DISPAROS:
        for a in TABLA_ALEATORIZACIONES:
            t = {e: a * s * v for e, v in por_disparo.items()}
            # Atajo oficial de IBM (guía «Workload usage»): 2 + 0,00035 · ejecuciones por trabajo,
            # con ejecuciones = circuitos × disparos. Dos trabajos: aprendizaje y Executor.
            ibm = (2 + 0.00035 * pa["disparos"]) + (2 + 0.00035 * n_elementos * a * s)
            filas.append({"disparos": s, "aleatorizaciones": a, "segundos_por_estrategia": t,
                          "segundos_total": pa["segundos_qpu"] + sum(t.values()),
                          "segundos_atajo_ibm": ibm})
    return {"aprendizaje_segundos": pa["segundos_qpu"],
            "elementos_por_estrategia": {e: sum(1 for it in pe["items"] if it["estrategia"] == e)
                                         for e in por_disparo},
            "circuitos": sorted({it["circuito"] for it in pe["items"]}), "filas": filas}


def imprimir_tabla(tabla):
    print("TABLA de tiempo de QPU estimado (cota inferior, misma fórmula) para elegir disparos y "
          "aleatorizaciones")
    if tabla is None:
        print("  (no disponible: el plan del Executor no tiene detalle por elemento)")
        return
    est = list(tabla["elementos_por_estrategia"])
    print(f"  circuitos: {tabla['circuitos']}; elementos por estrategia: "
          f"{tabla['elementos_por_estrategia']}; aprendizaje de ruido: "
          f"{tabla['aprendizaje_segundos']:.0f} s (fijo)")
    cab = "  disparos/aleat. | aleat./elemento | " + " | ".join(f"{e:>9s}" for e in est) + \
          " | total con aprendizaje | atajo IBM"
    print(cab)
    print("  " + "-" * (len(cab) - 2))
    # Caben en el presupuesto: con la columna MAYOR (atajo IBM), para ir del lado seguro.
    caben = [f for f in tabla["filas"]
             if max(f["segundos_atajo_ibm"], f["segundos_total"]) <= PRESUPUESTO_QPU_S]
    # Recomendada: entre las que caben, la de más ejecuciones (más estadística); a igualdad, la de más
    # aleatorizaciones (la barra de error se estima entre aleatorizaciones, y A recomienda muchas
    # aleatorizaciones con pocos disparos cada una: agentes/A/PROGRESO.md).
    reco = max(caben, key=lambda f: (f["disparos"] * f["aleatorizaciones"], f["aleatorizaciones"]),
               default=None)
    for f in tabla["filas"]:
        cols = " | ".join(f"{f['segundos_por_estrategia'][e]:7.0f} s" for e in est)
        marca = " ← RECOMENDADA" if f is reco else (" ✓ cabe" if f in caben else "")
        print(f"  {f['disparos']:>15d} | {f['aleatorizaciones']:>15d} | {cols} | "
              f"{f['segundos_total']:6.0f} s ({f['segundos_total'] / 60:5.1f} min) | "
              f"{f['segundos_atajo_ibm']:6.0f} s ({f['segundos_atajo_ibm'] / 60:5.1f} min){marca}")
    print(f"  ✓ = cabe en {PRESUPUESTO_QPU_S} s en total (aprendizaje incluido), con la columna mayor.")
    if reco is not None:
        print(f"  RECOMENDADA: {reco['disparos']} disparos × {reco['aleatorizaciones']} aleatorizaciones "
              f"({reco['segundos_atajo_ibm']:.0f} s con el atajo IBM; margen "
              f"{PRESUPUESTO_QPU_S - reco['segundos_atajo_ibm']:.0f} s). Es la que más ejecuciones da dentro "
              "del presupuesto,\n  y a igualdad de ejecuciones la de más aleatorizaciones: la barra de error "
              "se estima entre aleatorizaciones\n  y el muestreo de PEC/SLC mejora con más aleatorizaciones "
              "(A: «muchas aleatorizaciones con pocos disparos»).\n  El margen cubre posibles sub-trabajos "
              "extra (+2 s cada uno) y la diferencia entre las duraciones de FakeTorino y del backend real.")
    else:
        print(f"  AVISO: ninguna combinación cabe en {PRESUPUESTO_QPU_S} s.")
    tabla["presupuesto_s"] = PRESUPUESTO_QPU_S
    tabla["caben"] = [(f["disparos"], f["aleatorizaciones"]) for f in caben]
    tabla["recomendada"] = (reco["disparos"], reco["aleatorizaciones"]) if reco else None
    print("  Para mezclar: aprendizaje + SLC de una fila + PNA de otra.")
    print("  «total»: Σ disparos·(rep_delay + T_circuito), sin tiempos fijos. «atajo IBM»: la fórmula de\n"
          "  la guía oficial «Workload usage», 2 s por (sub)trabajo + 0,00035 s por ejecución, para\n"
          "  los dos trabajos. Un trabajo grande puede partirse en varios sub-trabajos (+2 s cada uno; la\n"
          "  guía no da el umbral). La guía NO documenta un tiempo fijo por circuito ni por aleatorización.\n"
          "  El uso se cobra ahora en RU: 1 RU = 1 min de QPU (changelog, nov. 2026).")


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
    if pe.get("aviso"):
        print(f"  AVISO: {pe['aviso']}")
    for it in pe["items"]:
        g = f", γ = {it['gamma']:.3f} (γ² = {it['gamma'] ** 2:.2f})" if it["gamma"] else ""
        print(f"  [{it['indice']}] {it['estrategia']:4s} {it['circuito']:12s} {it['elemento']:12s} "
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
    modelo = sus.modelo_sustituto(problema_["unicos"], problema_["encajonados"]["circuit"], backend)
    program, metadatos = construir_programa(problema_, modelo, backend, pipelines)
    pa = plan_aprendizaje(problema_, backend)
    pe = plan_executor(program, metadatos, problema_, backend)
    imprimir_plan(backend, layout, usados, pa, pe, instancia)
    pe["tabla"] = tabla_tiempos(pa, pe)
    imprimir_tabla(pe["tabla"])  # añade a la tabla las filas que caben y la recomendada
    print(f"Plan guardado en {guardar_plan(backend, layout, usados, pa, pe, metadatos).relative_to(RAIZ)}")


def modo_qpu():
    if os.environ.get("QPU_PERMITIDO", "").lower() != "si":
        sys.exit("Falta $env:QPU_PERMITIDO=\"si\" (solo la persona lo pone). No se envía nada.")
    instancia = os.environ.get("IBM_INSTANCE")
    if not instancia:
        sys.exit("Falta $env:IBM_INSTANCE con la instancia de IBM Quantum. No se envía nada.")

    from qiskit_ibm_runtime import Executor, QiskitRuntimeService
    from qiskit_ibm_runtime.noise_learner_v3 import NoiseLearnerV3

    # IBM_CUENTA: nombre de una cuenta guardada con save_account(name=...); sin ella, la cuenta por defecto.
    service = QiskitRuntimeService(instance=instancia, name=os.environ.get("IBM_CUENTA") or None)
    flujo_qpu(service, instancia, NoiseLearnerV3, Executor)


def comprobar_modelo_aprendido(modelo, problema_, backend):
    """Comprueba el convenio de índices del modelo aprendido ANTES de enviar el Executor.

    samplomatic inyecta el mapa de cada ref en el orden de los qubits del circuito exterior
    (samplomatic/builders/get_builder.py:149-151), igual que el «physical qubit order» que documenta
    NoiseLearnerV3Result.to_pauli_lindblad_map. Si el resultado real no siguiera ese convenio, la
    mitigación se aplicaría a qubits equivocados sin avisar. Se comprueba: (1) cada ref del problema
    está en el modelo; (2) el mapa tiene tantos qubits como la caja; (3) todo generador de peso 2,
    leído con los qubits de la caja ordenados, cae en un par acoplado del backend."""
    acoplados = {tuple(sorted(e)) for e in backend.coupling_map.get_edges()}
    boxed = problema_["encajonados"]["circuit"]
    for ins in problema_["unicos"]:
        ref = ref_de(ins)
        if ref is None:
            continue
        if ref not in modelo:
            sys.exit(f"El modelo aprendido no tiene la ref {ref}. No se envía el Executor.")
        fisicos = sorted(boxed.find_bit(q).index for q in ins.qubits)
        if modelo[ref].num_qubits != len(fisicos):
            sys.exit(f"Ref {ref}: el mapa aprendido tiene {modelo[ref].num_qubits} qubits y la caja "
                     f"{len(fisicos)}. No se envía el Executor.")
        malos = [(e, i) for e, i, _ in modelo[ref].to_sparse_list()
                 if len(i) == 2 and tuple(sorted(fisicos[k] for k in i)) not in acoplados]
        if malos:
            sys.exit(f"Ref {ref}: {len(malos)} generadores de peso 2 caen en pares no acoplados con el "
                     f"orden físico ordenado (p. ej. {malos[:3]}): el convenio de índices no es el "
                     "esperado. No se envía el Executor.")
    print("Modelo aprendido: refs, número de qubits y convenio de índices comprobados.")


def segundos_estimados(plan_segundos, ejecuciones):
    """La mayor de las dos estimaciones de la tabla: fórmula propia y atajo IBM (2 + 0,00035·ejec.)."""
    return max(plan_segundos, 2 + 0.00035 * ejecuciones)


def uso_real(trabajo, intentos=6, espera_s=10):
    """`job.usage()` en segundos. La documentación avisa de que vale 0 hasta que el cálculo es
    definitivo, así que se reintenta unos segundos. Devuelve None si no llega."""
    import time

    for _ in range(intentos):
        try:
            u = float(trabajo.usage())
        except Exception as exc:  # noqa: BLE001
            print(f"No se pudo leer el uso del aprendizaje: {exc}")
            return None
        if u > 0:
            return u
        time.sleep(espera_s)
    return None


def comprobar_presupuesto(trabajo_nl, pa, pe, construir):
    """Decisión del integrador (~16:12): con el uso REAL del aprendizaje, recalcula si el Executor cabe
    en lo que queda de PRESUPUESTO_QPU_S. Si no cabe, para y pide confirmación proponiendo menos
    aleatorizaciones. `construir(n)` reconstruye (program, metadatos, pe) con n aleatorizaciones por
    elemento. Devuelve (program, metadatos, pe) a enviar, o sale sin enviar."""
    global NUM_RANDOMIZATIONS_SLC, NUM_RANDOMIZATIONS_PNA
    estimado_nl = segundos_estimados(pa["segundos_qpu"], pa["disparos"])
    real_nl = uso_real(trabajo_nl)
    if real_nl is None:
        print(f"AVISO: no hay uso real del aprendizaje todavía; se usa la estimación ({estimado_nl:.0f} s).")
        real_nl = estimado_nl
    else:
        print(f"Uso real del aprendizaje: {real_nl:.0f} s (estimado {estimado_nl:.0f} s).")
    restante = PRESUPUESTO_QPU_S - real_nl
    estimado_ex = segundos_estimados(pe["segundos_qpu"], pe["disparos"])
    if real_nl <= estimado_nl and estimado_ex <= restante:
        return None  # todo como se planificó
    print(f"Quedan {restante:.0f} s de los {PRESUPUESTO_QPU_S} s; el Executor necesita ≈ {estimado_ex:.0f} s "
          f"con {NUM_RANDOMIZATIONS_SLC}/{NUM_RANDOMIZATIONS_PNA} aleatorizaciones (SLC/PNA).")
    if estimado_ex <= restante:
        print("Aun así cabe: se sigue con lo planificado.")
        return None
    # Proponer el mayor número de aleatorizaciones que quepa (el tiempo es lineal en ellas).
    por_aleat = estimado_ex / max(NUM_RANDOMIZATIONS_SLC, NUM_RANDOMIZATIONS_PNA)
    propuesta = next((n for n in ALEATORIZACIONES_PROPUESTAS if n * por_aleat <= restante), None)
    print("!" * 78)
    print("El Executor YA NO CABE en el presupuesto.")
    if propuesta is None:
        print("Ni siquiera con la propuesta más pequeña. Decide el integrador antes de seguir.")
        print("!" * 78)
        sys.exit("No se ha enviado el Executor. El aprendizaje queda en jobs.json para reutilizarlo.")
    print(f"Propuesta: {propuesta} aleatorizaciones por elemento (≈ {propuesta * por_aleat:.0f} s).")
    print("!" * 78)
    respuesta = input(f"Escribe 'si' para usar {propuesta}, otro número para usar ese, o 'no' para "
                      "parar sin enviar: ").strip().lower()
    if respuesta in ("si", "sí"):
        n = propuesta
    elif respuesta.isdigit() and int(respuesta) > 0:
        n = int(respuesta)
    else:
        sys.exit("Parado por la persona. No se ha enviado el Executor; el aprendizaje queda guardado.")
    NUM_RANDOMIZATIONS_SLC = NUM_RANDOMIZATIONS_PNA = n
    return construir(n)


def comprobar_estado(trabajo, clave):
    """Un trabajo reutilizado de jobs.json que falló o se canceló no se puede reutilizar
    (hallazgo 2 de la revisión): se para con instrucciones claras, sin enviar nada."""
    estado = trabajo.status()
    print(f"Trabajo reutilizado '{clave}' {trabajo.job_id()}: estado {estado}")
    if estado in ("ERROR", "CANCELLED"):
        sys.exit(f"El trabajo '{clave}' ({trabajo.job_id()}) terminó en {estado}. No se reutiliza.\n"
                 f"Para volver a enviarlo, borra la entrada \"{clave}\" de {RUTA_JOBS}"
                 + (" (y también \"executor\", que depende de él)" if clave == "aprendizaje" else "")
                 + " y ejecuta de nuevo este script. No se ha enviado nada.")



# Umbrales fijados ANTES de las ejecuciones del lote v2 (integrador, 28/11 17:45). Solo avisan.
UMBRALES_CALIBRACION = {"cz": 0.01, "lectura": 0.05, "t1_us": 30.0, "t2_us": 30.0}


def foto_calibracion(backend, layout):
    """Foto de la calibración publicada por IBM para la cadena (se guarda en jobs.json) y lista de
    casos extremos según UMBRALES_CALIBRACION. No envía nada."""
    t = backend.target
    pares = list(zip(layout, layout[1:]))

    def err(op, qs):
        for clave in (tuple(qs), tuple(reversed(qs))):
            try:
                p = t[op][clave]
                if p is not None and p.error is not None:
                    return float(p.error)
            except KeyError:
                pass
        return None

    cz = {f"{a}-{b}": err("cz", (a, b)) for a, b in pares}
    lect = {str(q): err("measure", (q,)) for q in layout}
    t1, t2 = {}, {}
    for q in layout:
        pq = backend.qubit_properties(q)
        t1[str(q)] = pq.t1 * 1e6 if pq and pq.t1 else None
        t2[str(q)] = pq.t2 * 1e6 if pq and pq.t2 else None
    u = UMBRALES_CALIBRACION
    extremos = ([f"CZ {k}: {v:.4f}" for k, v in cz.items() if v is not None and v > u["cz"]]
                + [f"lectura q{k}: {v:.4f}" for k, v in lect.items() if v is not None and v > u["lectura"]]
                + [f"T1 q{k}: {v:.0f} µs" for k, v in t1.items() if v is not None and v < u["t1_us"]]
                + [f"T2 q{k}: {v:.0f} µs" for k, v in t2.items() if v is not None and v < u["t2_us"]])
    try:
        actualizada = str(backend.properties().last_update_date)
    except Exception:  # noqa: BLE001
        actualizada = None
    media = lambda d: (sum(v for v in d.values() if v is not None)
                       / max(1, sum(v is not None for v in d.values())))
    foto = {"backend": backend.name, "fecha": ahora().isoformat(), "actualizada": actualizada,
            "cz": cz, "lectura": lect, "t1_us": t1, "t2_us": t2,
            "resumen": {"cz_media": media(cz), "lectura_media": media(lect),
                        "t1_media_us": media(t1), "t2_media_us": media(t2)},
            "umbrales": u, "casos_extremos": extremos}
    r = foto["resumen"]
    print(f"Calibración de la cadena en {backend.name} (actualizada {actualizada}): CZ media "
          f"{r['cz_media']:.4f}, lectura media {r['lectura_media']:.4f}, T1 media {r['t1_media_us']:.0f} µs, "
          f"T2 media {r['t2_media_us']:.0f} µs" + (f"\n  CASOS EXTREMOS: {extremos}" if extremos else
                                                   " · sin casos extremos"))
    return foto


def flujo_qpu(service, instancia, NoiseLearnerV3, Executor):
    """La rama real, con el servicio y las clases recibidos como argumentos (así se puede probar
    con dobles locales en qpu/prueba_flujo_qpu.py sin tocar la guardia)."""
    from elegir_qubits import elegir_cadena

    jobs = cargar_jobs()
    comun, pipelines, usados = cargar_modulos()

    # Backend: el del aprendizaje ya hecho (mismo backend para los dos trabajos) o least_busy entre
    # los que admiten puertas fraccionarias (hacen falta para rx nativa: hallazgo 4 de la revisión).
    if "aprendizaje" in jobs:
        nombre = jobs["aprendizaje"]["backend"]
        print(f"Reutilizo el aprendizaje {jobs['aprendizaje']['job_id']} en {nombre} "
              f"(enviado {jobs['aprendizaje'].get('fecha', '¿?')}; ahora {ahora().isoformat()})")
    elif BACKEND_ELEGIDO:
        nombre = BACKEND_ELEGIDO
        print(f"Backend fijado con QPU_BACKEND: {nombre}")
    else:
        nombre = service.least_busy(
            operational=True, simulator=False, use_fractional_gates=True,
            filters=lambda b: b.processor_type.get("family") == FAMILIA_PROCESADOR).name
    backend = service.backend(nombre, use_fractional_gates=True)  # se vuelve a pedir con rx nativa
    # La cadena se fija con el primer trabajo y se reutiliza, para que coincida con el modelo.
    # QPU_CADENA="[57, 67, ...]" fija la cadena (prueba de deriva, 29/11 ~09:50: aprendizaje nuevo en la misma cadena).
    cadena_fija = json.loads(os.environ["QPU_CADENA"]) if os.environ.get("QPU_CADENA") else None
    layout = jobs.get("aprendizaje", {}).get("layout") or cadena_fija or elegir_cadena(backend)["cadena"]
    if "aprendizaje" not in jobs:
        jobs["calibracion"] = foto_calibracion(backend, layout)
        if jobs["calibracion"]["casos_extremos"] and not confirmar(
                "AVISO: la calibración actual de la cadena tiene casos extremos (ver arriba). "
                "Lo normal es NO enviar y probar más tarde u otro backend. ¿Enviar igualmente?"):
            sys.exit("No se ha enviado nada (casos extremos en la calibración de la cadena).")
    problema_ = preparar_problema(backend, layout, comun)
    pa = plan_aprendizaje(problema_, backend)

    # --- Trabajo 1: aprendizaje de ruido
    if "aprendizaje" in jobs:
        trabajo_nl = service.job(jobs["aprendizaje"]["job_id"])
        comprobar_estado(trabajo_nl, "aprendizaje")
    else:
        avisos = "".join(f"\n  AVISO estimación: {a}" for a in pa["tiempos_backend"]["avisos"])
        if not confirmar(f"Trabajo 1 · NoiseLearnerV3 en {backend.name}, cadena {layout}\n"
                         f"  {pa['circuitos']} circuitos, {pa['disparos']} disparos, "
                         f"≥ {pa['segundos_qpu']:.0f} s de QPU estimados\n"
                         f"  opciones: {json.dumps(OPCIONES_APRENDIZAJE)}\n"
                         f"  circuitos del Executor (después): {list(problema_['encajonados'])}\n"
                         "  módulos: " + "; ".join(f"{k} = {v}" for k, v in usados.items())
                         + avisos):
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
    comprobar_modelo_aprendido(modelo, problema_, backend)

    # --- Trabajo 2: un solo Executor con SLC y PNA
    if "executor" in jobs:
        trabajo_ex = service.job(jobs["executor"]["job_id"])
        comprobar_estado(trabajo_ex, "executor")
        print(f"El Executor ya está enviado: {jobs['executor']['job_id']} "
              f"(estado {trabajo_ex.status()}). Cuando esté DONE, posprocesa con qpu/posprocesar.py")
        return
    program, metadatos = construir_programa(problema_, modelo, backend, pipelines)
    pe = plan_executor(program, metadatos, problema_, backend)

    def construir(n):
        global NUM_RANDOMIZATIONS_SLC, NUM_RANDOMIZATIONS_PNA
        NUM_RANDOMIZATIONS_SLC = NUM_RANDOMIZATIONS_PNA = n
        prog, meta = construir_programa(problema_, modelo, backend, pipelines)
        return prog, meta, plan_executor(prog, meta, problema_, backend)

    nuevo = comprobar_presupuesto(trabajo_nl, pa, pe, construir)
    if nuevo is not None:
        program, metadatos, pe = nuevo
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
          f"Cuando termine: posprocesar.py {RUTA_JOBS.relative_to(RAIZ)}")


if __name__ == "__main__":
    modo_dry_run() if DRY_RUN else modo_qpu()
