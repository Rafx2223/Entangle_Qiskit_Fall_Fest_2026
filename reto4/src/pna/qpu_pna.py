"""Ejecución ÚNICA de PNA en ibm_kingston: curva sesgo–varianza (B6). La lanza la PERSONA.

Pasos (detalle en agentes/B/INFORME.md, «Ejecución única»):
  1) plan       (sin QPU)  .venv\\Scripts\\python.exe src\\pna\\qpu_pna.py plan
       FakeKingston + modelo de Kingston guardado: imprime elementos, disparos y segundos de QPU.
  2) enviar     (QPU)      $env:QPU_PERMITIDO="si"; $env:IBM_INSTANCE="<instancia>"
                           .venv\\Scripts\\python.exe src\\pna\\qpu_pna.py enviar
       Trabajo 1: NoiseLearnerV3 (pide 'si'). Espera su resultado, comprueba el modelo, construye Õ
       (10 000 términos, K = 300) y los elementos, y Trabajo 2: Executor (pide 'si'). Si se corta, al
       volver a lanzarlo reutiliza los trabajos ya enviados (resultados/pna/qpu/jobs_pna.json).
  3) posprocesar (QPU, solo lectura de resultados)   mismas variables · ... qpu_pna.py posprocesar
       Descarga los dos resultados, guarda los datos en bruto y la curva (K' = 1, 10, 30, 100, 300;
       node/edge; con y sin TREX) en resultados/pna/qpu/.

Configuración (vigilante, 28/11 ~19:15–19:30): backend ibm_kingston (puertas fraccionarias, como C),
layout = el del modelo de Kingston (aprendido 17:18), circuitos `circuit` y espejo corto, aprendizaje
con las opciones de C (qpu/ejecutar_qpu.py: OPCIONES_APRENDIZAJE), shots = 16 por aleatorización,
base principal 4096 aleatorizaciones, cada base extra 39, sin mitigar 32.
"""

import datetime
import json
import os
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
RAIZ = _SRC.parent
for p in (str(_SRC), str(RAIZ / "qpu")):
    if p not in sys.path:
        sys.path.insert(0, p)

import guardia_qpu  # noqa: F401,E402  (sin QPU_PERMITIDO=si bloquea el servicio de IBM)

import numpy as np  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo, guardar_modelo  # noqa: E402
from comun.preparacion import encajonar, observable_isa, qubits_por_ref, transpilar  # noqa: E402
from pna.pipeline import posprocesar, preparar_items  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

BACKEND = "ibm_kingston"
SHOTS = 16
MODELO_GUARDADO = RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json"
CARPETA = RAIZ / "resultados" / "pna" / "qpu"
# Versión: $env:PNA_VERSION="v2" para la segunda ejecución (28/11 ~20:50). v1 = la ya lanzada.
VERSION = os.environ.get("PNA_VERSION", "v1").strip().lower()
if VERSION == "v2":
    # Decisión del vigilante (20:50): v2 con todo lo del tutorial de PNA de IBM, adaptado a nuestro circuito.
    #  - Tutorial: 64 aleatorizaciones × 128 disparos en el aprendizaje; cadena de menor error; search_step 8,
    #    num_processes 8; 64 disparos por aleatorización al ejecutar; PNA + post-selección + TREX (aquí se
    #    calculan todas las variantes y decide el espejo corto).
    #  - Adaptación: nuestro ángulo es R_X(π/4) (el suyo π/8): circuito más lejos de Clifford → Õ más ancho y
    #    más sesgo por truncar (en simulación ⟨Õ⟩ no convergía con 10 000) → max_obs_terms = 50 000 (solo CPU).
    #    Términos medidos: K = 30 (la curva de v1 converge ahí; el tutorial mide tantos como qubits).
    SHOTS = 64
    OPCIONES = dict(max_err_terms=10_000, max_obs_terms=50_000, search_step=8, num_processes=8, K=30,
                    num_randomizations=2048, num_randomizations_base_extra=32,
                    num_randomizations_sin_mitigar=64, variantes_K=(1, 10, 30))
    RUTA_JOBS = CARPETA / "jobs_pna_v2.json"
    ALEAT_APRENDIZAJE = 64
    CADENA_NUEVA = True  # elegir_cadena de C (qpu/elegir_qubits.py) con la calibración del momento
elif VERSION in ("v3", "v4"):
    # v3 (integrador, 28/11 ~23:50): configuración de PNA de la v2 + HERMANOS rx = 3π/16 y 5π/16
    # (qpu/REGLA_HERMANOS.md), en la misma cuenta, cadena y aprendizaje que el lote SLC hermanos_1
    # (se reutiliza su NoiseLearnerV3: resultados/pna/qpu/jobs_pna_v3.json lo lleva ya apuntado).
    SHOTS = 64
    OPCIONES = dict(max_err_terms=10_000, max_obs_terms=50_000, search_step=8, num_processes=8, K=30,
                    num_randomizations=2048, num_randomizations_base_extra=32,
                    num_randomizations_sin_mitigar=64, variantes_K=(1, 10, 30))
    RUTA_JOBS = CARPETA / f"jobs_pna_{VERSION}.json"  # v4: confirmación (cuenta3), aprendizaje del lote SLC confirmacion_1
    ALEAT_APRENDIZAJE = None
    CADENA_NUEVA = False
else:
    OPCIONES = dict(max_err_terms=10_000, max_obs_terms=10_000, K=300, num_randomizations=4096,
                    num_randomizations_base_extra=39, num_randomizations_sin_mitigar=32)
    RUTA_JOBS = CARPETA / "jobs_pna.json"
    ALEAT_APRENDIZAJE = None  # las de C
    CADENA_NUEVA = False


HERMANOS = {"hermano_3pi16": (3 / 16, 0.837844), "hermano_5pi16": (5 / 16, 0.541565)} if VERSION in ("v3", "v4") else {}
MARGEN_S, FACTOR_REAL = 30, 1.3  # uso real ≈ 1,26 × la estimación en hermanos_1 (169 s frente a 134 s)


def ahora():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def cargar_jobs():
    return json.loads(RUTA_JOBS.read_text(encoding="utf-8")) if RUTA_JOBS.exists() else {}


def guardar_jobs(jobs):
    CARPETA.mkdir(parents=True, exist_ok=True)
    RUTA_JOBS.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")


def confirmar(texto):
    print(texto)
    return input("¿Enviar este trabajo a la QPU? Escribe 'si' para continuar: ").strip().lower() in ("si", "sí")


def problema(backend, layout):
    """Transpila y encajona circuit y espejo corto en la cadena; capas únicas de circuit (la caja de
    medida, la última, es la de TREX). Mismo formato que usa qpu/ejecutar_qpu.py."""
    from ejecutar_qpu import ref_de

    circuit, _, obs = build_problem()
    enc, unicos = {}, {}
    circuitos = [("circuit", circuit), ("espejo_corto", espejo_corto())]
    if HERMANOS:
        from problema import NUM_QUBITS, NUM_TROTTER_STEPS, construct_ising_circuit

        circuitos += [(h, construct_ising_circuit(NUM_QUBITS, NUM_TROTTER_STEPS, f * np.pi))
                      for h, (f, _) in HERMANOS.items()]
    for nombre, qc in circuitos:
        enc[nombre], unicos[nombre] = encajonar(transpilar(qc, backend, layout))
    refs = {n: sorted(r for r in (ref_de(i) for i in u) if r) for n, u in unicos.items()}
    if any(r != refs["circuit"] for r in refs.values()):
        raise RuntimeError(f"Los circuitos no comparten capas únicas: {refs}")
    u = unicos["circuit"]
    if ref_de(u[-1]) is not None or "measure" not in u[-1].operation.body.count_ops():
        raise RuntimeError("La última instrucción única no es la caja de medida (TREX)")
    return {"encajonados": enc, "unicos": u, "refs": refs["circuit"], "observable": obs,
            "observable_isa": observable_isa(obs, layout, backend.num_qubits), "layout": list(layout)}


def construir(prob, modelo, backend):
    from qiskit_ibm_runtime import QuantumProgram

    program = QuantumProgram(shots=SHOTS, noise_maps=modelo)
    enc = prob["encajonados"]
    meta = preparar_items(program, enc["circuit"], prob["observable_isa"], modelo, backend,
                          boxed_espejo_corto=enc["espejo_corto"], layout=prob["layout"],
                          observable=prob["observable"], **OPCIONES)
    meta["hermanos"] = {}
    for h, (f, exacto) in HERMANOS.items():
        mh = preparar_items(program, enc[h], prob["observable_isa"], modelo, backend, layout=prob["layout"],
                            observable=prob["observable"], elementos=("circuit",), **OPCIONES)
        meta["hermanos"][h] = {"rx_en_pi": f, "exacto": exacto, "meta": mh}
    return program, json.loads(json.dumps(meta))


def plan_executor(program, meta, prob, backend):
    """Misma fórmula que C (qpu/ejecutar_qpu.py, _plan_executor) y la cota de IBM (2 + 0,00035·ejec.)."""
    from ejecutar_qpu import segundos_estimados, tiempos_backend

    tb = tiempos_backend(backend)
    n2q = {n: sum(1 for i in b.data if i.operation.name == "box" and "cz" in i.operation.body.count_ops())
           for n, b in prob["encajonados"].items()}
    filas, aleat_tot, seg = [], 0, 0.0
    todos = list(meta["circuitos"].items()) + [(h, d["meta"]["circuitos"]["circuit"])
                                               for h, d in meta.get("hermanos", {}).items()]
    for circ, m in todos:
        dur = n2q[circ] * (tb["t_cz"] + 2 * tb["t_1q"]) + 2 * tb["t_medida"]
        al = sum(int(np.prod(program.items[i].shape)) for i in m["indices_mitigado"] + [m["indice_sin_mitigar"]])
        s = m["pna"]
        filas.append(f"  {circ}: {s['bases']} bases ({len(m['indices_mitigado'])} elementos mitigados + 1 sin "
                     f"mitigar), {al} aleatorizaciones × {SHOTS} = {al * SHOTS} disparos; sin medir "
                     f"{s['fraccion_norma1_sin_medir']:.1%} de ‖Õ‖₁ = {s['norma1']:.3f}")
        aleat_tot += al
        seg += al * SHOTS * (tb["rep_delay"] + dur)
    est = segundos_estimados(seg, aleat_tot * SHOTS)
    return {"filas": filas, "elementos": len(program.items), "aleatorizaciones": aleat_tot,
            "disparos": aleat_tot * SHOTS, "segundos_formula": seg, "segundos_estimados": est,
            "avisos": tb["avisos"]}


def imprimir_plan(pe, pa=None):
    print(f"Backend {BACKEND}; shots por aleatorización {SHOTS}; opciones PNA {json.dumps(OPCIONES)}")
    print("Mitigación: PNA (noise_scales = 0, sin circuitos extra) + TREX y post-selección node/edge en posprocesado")
    if pa is not None:
        print(f"Trabajo 1 · NoiseLearnerV3: {pa['circuitos']} circuitos, {pa['disparos']} disparos, "
              f"≥ {pa['segundos_qpu']:.0f} s de QPU estimados")
    print(f"Trabajo 2 · Executor: {pe['elementos']} elementos, {pe['disparos']} disparos, "
          f"≈ {pe['segundos_estimados']:.0f} s de QPU estimados (cota inferior: sin compilación ni tiempo fijo)")
    for f in pe["filas"]:
        print(f)
    for a in pe["avisos"]:
        print("  AVISO estimación:", a)


def modo_plan():
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    import ejecutar_qpu
    from ejecutar_qpu import plan_aprendizaje

    if ALEAT_APRENDIZAJE:
        ejecutar_qpu.OPCIONES_APRENDIZAJE = {**ejecutar_qpu.OPCIONES_APRENDIZAJE,
                                             "num_randomizations": ALEAT_APRENDIZAJE}
    print(f"Versión {VERSION}. (En el plan, cadena y modelo del archivo guardado; en 'enviar' v2 la cadena "
          "se elige con la calibración del momento.)")
    backend = FakeKingston()
    modelo, meta_m = cargar_modelo(MODELO_GUARDADO)
    layout = [int(q) for q in meta_m["layout"]]
    prob = problema(backend, layout)
    program, meta = construir(prob, modelo, backend)
    print(f"PLAN (sin QPU): FakeKingston, layout {layout}, modelo guardado {MODELO_GUARDADO.name}")
    imprimir_plan(plan_executor(program, meta, prob, backend), plan_aprendizaje(prob, backend))


def servicio():
    if os.environ.get("QPU_PERMITIDO", "").lower() != "si":
        sys.exit('Falta $env:QPU_PERMITIDO="si" (lo pone la persona). No se envía nada.')
    instancia = os.environ.get("IBM_INSTANCE")
    if not instancia:
        sys.exit("Falta $env:IBM_INSTANCE con la instancia de IBM Quantum. No se envía nada.")
    from qiskit_ibm_runtime import QiskitRuntimeService

    return QiskitRuntimeService(instance=instancia, name=os.environ.get("IBM_CUENTA") or None)


def modo_enviar():
    from qiskit_ibm_runtime import Executor
    from qiskit_ibm_runtime.noise_learner_v3 import NoiseLearnerV3

    import ejecutar_qpu
    from ejecutar_qpu import comprobar_modelo_aprendido, plan_aprendizaje

    OPCIONES_APRENDIZAJE = dict(ejecutar_qpu.OPCIONES_APRENDIZAJE)
    if ALEAT_APRENDIZAJE:
        OPCIONES_APRENDIZAJE["num_randomizations"] = ALEAT_APRENDIZAJE
        ejecutar_qpu.OPCIONES_APRENDIZAJE = OPCIONES_APRENDIZAJE  # para que plan_aprendizaje lo cuente
    service = servicio()
    jobs = cargar_jobs()
    backend = service.backend(BACKEND, use_fractional_gates=True)
    if jobs.get("aprendizaje", {}).get("layout"):
        layout = jobs["aprendizaje"]["layout"]
    elif CADENA_NUEVA:
        from elegir_qubits import elegir_cadena

        eleccion = elegir_cadena(backend)
        layout = [int(q) for q in eleccion["cadena"]]
        print(f"Cadena elegida con la calibración actual: {layout} "
              f"(fidelidad estimada {eleccion['fidelidad_estimada']:.3f})")
    else:
        layout = [int(q) for q in cargar_modelo(MODELO_GUARDADO)[1]["layout"]]
    prob = problema(backend, layout)
    pa = plan_aprendizaje(prob, backend)

    if "aprendizaje" in jobs:
        trabajo_nl = service.job(jobs["aprendizaje"]["job_id"])
        print(f"Reutilizo el aprendizaje {jobs['aprendizaje']['job_id']} (estado {trabajo_nl.status()})")
    else:
        if not confirmar(f"Trabajo 1 · NoiseLearnerV3 en {backend.name}, cadena {layout}\n"
                         f"  {pa['circuitos']} circuitos, {pa['disparos']} disparos, ≥ {pa['segundos_qpu']:.0f} s de "
                         f"QPU estimados\n  opciones: {json.dumps(OPCIONES_APRENDIZAJE)}"):
            sys.exit("Cancelado. No se ha enviado nada.")
        trabajo_nl = NoiseLearnerV3(mode=backend, options=OPCIONES_APRENDIZAJE).run(prob["unicos"])
        jobs["aprendizaje"] = {"job_id": trabajo_nl.job_id(), "backend": backend.name, "layout": layout,
                               "fecha": ahora(), "opciones": OPCIONES_APRENDIZAJE}
        guardar_jobs(jobs)
        print(f"Enviado aprendizaje {trabajo_nl.job_id()} (apuntado en {RUTA_JOBS.relative_to(RAIZ)})")
    print("Esperando el resultado del aprendizaje...")
    res_nl = trabajo_nl.result()
    modelo = res_nl.to_dict(prob["unicos"], require_refs=False)
    comprobar_modelo_aprendido(modelo, prob, backend)
    ruta_modelo = CARPETA / f"modelo_kingston_{jobs['aprendizaje']['job_id']}.json"
    guardar_modelo(ruta_modelo, modelo, {"backend": backend.name, "layout": layout, "fecha": ahora(),
                                         "receta": f"NoiseLearnerV3 {jobs['aprendizaje']['job_id']}",
                                         "qubits_por_ref": qubits_por_ref(prob["encajonados"]["circuit"],
                                                                          prob["unicos"])})

    if "executor" in jobs:
        print(f"El Executor ya está enviado: {jobs['executor']['job_id']}. Usa el modo posprocesar.")
        return
    program, meta = construir(prob, modelo, backend)
    pe = plan_executor(program, meta, prob, backend)
    imprimir_plan(pe)
    try:
        restante = service.usage().get("usage_remaining_seconds")
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"No se pudo leer el saldo de la cuenta ({exc}). No se envía nada.")
    necesario = FACTOR_REAL * pe["segundos_estimados"] + MARGEN_S
    print(f"Saldo de la cuenta: {restante} s; necesario ≈ {necesario:.0f} s "
          f"({FACTOR_REAL} × estimación + {MARGEN_S} s de margen)")
    if restante is not None and necesario > restante:
        sys.exit("NO CABE en el saldo de la cuenta. No se envía el Executor.")
    if not confirmar(f"Trabajo 2 · Executor en {backend.name}: {pe['elementos']} elementos, {pe['disparos']} "
                     f"disparos, ≈ {pe['segundos_estimados']:.0f} s de QPU estimados"):
        sys.exit("Cancelado. El aprendizaje queda guardado para reutilizarlo.")
    ruta_meta = CARPETA / f"metadatos_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
    ruta_meta.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    trabajo_ex = Executor(mode=backend).run(program)
    jobs["executor"] = {"job_id": trabajo_ex.job_id(), "backend": backend.name, "layout": layout,
                        "fecha": ahora(), "shots": SHOTS, "opciones": OPCIONES,
                        "disparos": pe["disparos"], "elementos": pe["elementos"],
                        "metadatos": str(ruta_meta.relative_to(RAIZ)).replace("\\", "/")}
    guardar_jobs(jobs)
    print(f"Enviado Executor {trabajo_ex.job_id()} (apuntado en {RUTA_JOBS.relative_to(RAIZ)}). "
          "Cuando termine: modo posprocesar.")


def modo_posprocesar():
    service = servicio()
    jobs = cargar_jobs()
    if "executor" not in jobs:
        sys.exit("No hay Executor en jobs_pna.json.")
    meta = json.loads((RAIZ / jobs["executor"]["metadatos"]).read_text(encoding="utf-8"))
    res_nl = service.job(jobs["aprendizaje"]["job_id"]).result()
    _guardar_medida(res_nl, jobs["aprendizaje"]["job_id"])  # para poder reposprocesar sin conexión
    trabajo_ex = service.job(jobs["executor"]["job_id"])
    print(f"Executor {trabajo_ex.job_id()}: estado {trabajo_ex.status()}; descargando...")
    res = trabajo_ex.result()
    crudo = CARPETA / f"crudo_{jobs['executor']['job_id']}.npz"
    try:  # no comprobado con resultados reales: si falla, se guarda con pickle
        np.savez_compressed(crudo, **{f"item{i}__{k}": np.asarray(d[k]) for i, d in enumerate(res)
                                      for k in d.keys()})
    except Exception as exc:  # noqa: BLE001
        import pickle

        crudo = crudo.with_suffix(".pkl")
        crudo.write_bytes(pickle.dumps(res))
        print(f"(npz falló: {exc}; guardado con pickle)")
    print("Datos en bruto guardados en", crudo.relative_to(RAIZ))
    salida = {}
    for nombre, mapa in (("con_trex", res_nl), ("sin_trex", None)):
        salida[nombre] = posprocesar(res, meta, mapa)
    if meta.get("hermanos"):
        salida_h = {}
        for h, d in meta["hermanos"].items():
            r = {nombre: posprocesar(res, d["meta"], mapa) for nombre, mapa in (("con_trex", res_nl), ("sin_trex", None))}
            var = {**{k: v for k, v in r["sin_trex"]["variantes"]["circuit"].items() if k not in ("por_K",)},
                   **{k: v for k, v in r["con_trex"]["variantes"]["circuit"].items() if k not in ("por_K",)}}
            salida_h[h] = {"rx_en_pi": d["rx_en_pi"], "exacto": d["exacto"], "variantes": var,
                           "por_K": r["con_trex"]["variantes"]["circuit"].get("por_K")}
            print(f"HERMANO {h} (exacto {d['exacto']:.4f}): " + "; ".join(
                f"{k} {v['valor']:.4f} ± {v['error']:.4f} (sesgo {v['valor'] - d['exacto']:+.4f})"
                for k, v in sorted(var.items()) if isinstance(v, dict) and "valor" in v))
        salida["HERMANOS"] = salida_h
    datos = {"fecha": ahora(), "jobs": jobs, "resultado": salida,
             "AVISO": "Valores de hardware. El exacto local NO se usa para elegir nada (regla 3)."}
    ruta = CARPETA / f"posprocesado_{jobs['executor']['job_id']}.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    for circ in ("espejo_corto", "circuit"):
        p = salida["con_trex"][circ]
        print(f"{circ}: PNA ({p['variante']}) {p['valor']:.4f} ± {p['error']:.4f}")
        for Kp, d in salida["con_trex"]["variantes"][circ]["por_K"].items():
            print(f"   K'={Kp}: node+TREX {d['node_trex']['valor']:.4f} ± {d['node_trex']['error']:.4f}; "
                  f"edge+TREX {d['edge_trex']['valor']:.4f} ± {d['edge_trex']['error']:.4f}")
    print("Guardado:", ruta.relative_to(RAIZ))


def modo_exportar_medida():
    """(Persona; lee de IBM, no gasta QPU.) Guarda el mapa de ruido de MEDIDA aprendido (el de TREX) en
    resultados/pna/qpu/medida_<job_aprendizaje>.json, para reposprocesar sin conexión."""
    service = servicio()
    jobs = cargar_jobs()
    _guardar_medida(service.job(jobs["aprendizaje"]["job_id"]).result(), jobs["aprendizaje"]["job_id"])


def _guardar_medida(res_nl, job_id):
    mapa = res_nl[-1].to_pauli_lindblad_map()
    ruta = CARPETA / f"medida_{job_id}.json"
    ruta.write_text(json.dumps({"job_id": job_id, "num_qubits": mapa.num_qubits,
                                "terminos": [[e, [int(i) for i in q], float(r)] for e, q, r in mapa.to_sparse_list()]},
                               indent=1), encoding="utf-8")
    print("Mapa de medida guardado en", ruta.relative_to(RAIZ))


def _datos_desde_npz(ruta):
    z = np.load(ruta)
    items = {}
    for clave in z.files:
        i, k = clave.split("__", 1)
        items.setdefault(int(i[4:]), {})[k] = z[clave]
    return [items[i] for i in sorted(items)]


def modo_reposprocesar():
    """(Sin conexión.) Repite el posprocesado con los datos en bruto guardados y el pipeline actual
    (corrección del alineamiento de TREX, 28/11 ~20:45). Con el mapa de medida exportado, también TREX."""
    from qiskit.quantum_info import PauliLindbladMap

    jobs = cargar_jobs()
    jid = jobs["executor"]["job_id"]
    meta = json.loads((RAIZ / jobs["executor"]["metadatos"]).read_text(encoding="utf-8"))
    res = _datos_desde_npz(CARPETA / f"crudo_{jid}.npz")
    ruta_m = CARPETA / f"medida_{jobs['aprendizaje']['job_id']}.json"
    mapa = None
    if ruta_m.exists():
        d = json.loads(ruta_m.read_text(encoding="utf-8"))
        mapa = PauliLindbladMap.from_sparse_list([(e, q, r) for e, q, r in d["terminos"]], num_qubits=d["num_qubits"])
    salida = {"sin_trex": posprocesar(res, meta, None)}
    if mapa is not None:
        salida["con_trex"] = posprocesar(res, meta, mapa)
    ruta = CARPETA / f"posprocesado_{jid}_v2.json"
    ruta.write_text(json.dumps({"fecha": ahora(), "jobs": jobs, "resultado": salida,
                                "nota": "v2: TREX alineado término a término (ver pna/pipeline._prep_alineado)",
                                "AVISO": "Valores de hardware. El exacto local NO se usa para elegir nada (regla 3)."},
                               indent=1, ensure_ascii=False), encoding="utf-8")
    for modo, r in salida.items():
        for circ in ("espejo_corto", "circuit"):
            v = r["variantes"][circ]
            txt = "; ".join(f"{k} {v[k]['valor']:.4f} ± {v[k]['error']:.4f}" for k in v
                            if k not in ("por_K", "sin_mitigar"))
            print(f"[{modo}] {circ}: {txt}")
            for Kp, dd in v["por_K"].items():
                print(f"    K'={Kp}: " + "; ".join(f"{k} {x['valor']:.4f} ± {x['error']:.4f}" for k, x in dd.items()))
    print("Guardado:", ruta.relative_to(RAIZ))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"plan": modo_plan, "enviar": modo_enviar, "posprocesar": modo_posprocesar,
     "exportar_medida": modo_exportar_medida, "reposprocesar": modo_reposprocesar}[sys.argv[1]]()
