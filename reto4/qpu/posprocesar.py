"""Posprocesado de los trabajos de QPU (tarea C4 del agente C). NO llama a check_result.

Uso (desde la raíz de reto4):
    .venv\\Scripts\\python.exe qpu\\posprocesar.py                         # qpu/jobs.json (QPU real)
    .venv\\Scripts\\python.exe qpu\\posprocesar.py qpu\\jobs_prueba_local.json   # prueba local (C5)

Con la QPU real necesita `$env:QPU_PERMITIDO="si"` e `$env:IBM_INSTANCE` (solo para descargar los
resultados de los trabajos ya hechos; no envía nada nuevo).

Muestra primero los espejos (ideal 1): el corto, con el que se elige entre SLC y PNA (INTERFAZ
v2), y después el completo, si se lanzaron, con post-selección "node" y "edge". Luego muestra el
valor de ⟨Z6Z7⟩ en `circuit`. Barra de error: desviación típica entre aleatorizaciones /
√(aleatorizaciones), con la del Executor entre paréntesis. Guarda todo en
`resultados/qpu/posprocesado_<fecha>.json`. La elección de estrategia se hace con el espejo de la QPU.
"""

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "qpu"))
sys.stdout.reconfigure(encoding="utf-8")

import guardia_qpu  # noqa: F401,E402

import json  # noqa: E402
from datetime import datetime  # noqa: E402

DIR_RESULTADOS = RAIZ / "resultados" / "qpu"
ESTRATEGIAS = ("SLC", "PNA")


def pipeline_para(nombre, meta):
    """El mismo pipeline que construyó los elementos: sustituto si así lo dicen los metadatos."""
    import _sustitutos as sus

    if meta.get("sustituto"):
        return {"SLC": sus.SLCSustituto, "PNA": sus.PNASustituto}[nombre]
    modulo = {"SLC": "slc.pipeline", "PNA": "pna.pipeline"}[nombre]
    return __import__(modulo, fromlist=["posprocesar"])


def cargar_resultados(jobs):
    if jobs.get("local"):
        import resultados_locales as rl

        return (rl.cargar_resultado_programa(RAIZ / jobs["executor"]["resultado"]),
                rl.cargar_aprendizaje(RAIZ / jobs["aprendizaje"]["resultado"]))
    if os.environ.get("QPU_PERMITIDO", "").lower() != "si" or not os.environ.get("IBM_INSTANCE"):
        sys.exit("Para descargar resultados de la QPU hacen falta $env:QPU_PERMITIDO=\"si\" e "
                 "$env:IBM_INSTANCE.")
    from qiskit_ibm_runtime import QiskitRuntimeService

    service = QiskitRuntimeService(instance=os.environ["IBM_INSTANCE"], name=os.environ.get("IBM_CUENTA") or None)
    trabajo_ex = service.job(jobs["executor"]["job_id"])
    trabajo_nl = service.job(jobs["aprendizaje"]["job_id"])
    print(f"Executor {trabajo_ex.job_id()}: {trabajo_ex.status()} · "
          f"Aprendizaje {trabajo_nl.job_id()}: {trabajo_nl.status()}")
    return trabajo_ex.result(), trabajo_nl.result()


def variantes_de(r, circ):
    """Variantes de un circuito en los dos formatos que hay: planas "circ/etiqueta/..." (sustitutos)
    o anidadas r["variantes"][circ][clave] (src/slc/pipeline.py de A)."""
    var = r.get("variantes", {}) or {}
    if isinstance(var.get(circ), dict) and all(isinstance(v, dict) for v in var[circ].values()):
        return sorted(var[circ].items())
    return sorted((k[len(circ) + 1:], v) for k, v in var.items() if k.startswith(f"{circ}/"))


def valor_variante(r, circ, ps):
    """Valor del elemento MITIGADO de `circ` con post-selección `ps` ("node" o "edge"), con TREX si lo
    hay. Formatos: anidado de A y B (variantes[circ]["node_trex"]) o plano de los sustitutos."""
    var = r.get("variantes", {}) or {}
    if isinstance(var.get(circ), dict):
        return var[circ].get(f"{ps}_trex") or var[circ].get(f"{ps}_sin_trex")
    return var.get(f"{circ}/mitigado/{ps}/trex") or var.get(f"{circ}/mitigado/{ps}/sin_trex")


def fraccion_aceptada(resultado_programa, meta, circ, ps):
    """Fracción de disparos que acepta la post-selección `ps` en el elemento mitigado de `circ`."""
    import numpy as np
    from qiskit_addon_utils.noise_management.post_selection import PostSelector

    try:
        if "items" in meta:  # sustitutos de C (también tienen "circuitos", pero como lista)
            import _sustitutos as sus

            selector = PostSelector.from_circuit(circuit=sus.texto_a_circuito(meta["plantillas"][circ]),
                                                 coupling_map=meta["aristas"])
            indice = meta["items"][circ]["mitigado"]
        else:  # formato de A y B: meta["circuitos"][c]["post_selector"]
            from slc.pipeline import _resumen_ps_de_json  # se usa tal cual, sin editarlo

            m = meta["circuitos"][circ]
            selector, indice = _resumen_ps_de_json(m["post_selector"]), m["indice_mitigado"]
        return float(np.mean(selector.compute_mask(resultado_programa[indice], strategy=ps)))
    except Exception:  # noqa: BLE001 (dato informativo: si no se puede, «n/d»)
        return None


def elegir_estrategia(salida, resultado_programa, metadatos):
    """Criterio del integrador (REVISAR.md, ~15:52), con el espejo corto M ± σ de cada método y
    variante de post-selección: válido si |M − 1| ≤ 2σ; puntuación = sqrt((M − 1)² + σ²); se elige el
    válido de menor puntuación y se envía SU valor de circuit; si ninguno es válido, el de menor
    puntuación con un AVISO (decide el integrador; plan B: línea base del Estimator)."""
    import math

    filas = []
    for metodo in ESTRATEGIAS:
        r = salida[metodo]
        for ps in ("node", "edge"):
            m, c = valor_variante(r, "espejo_corto", ps), valor_variante(r, "circuit", ps)
            if m is None or c is None:
                filas.append({"metodo": metodo, "variante": ps, "falta": True})
                continue
            M, s = m["valor"], m["error"]
            # Regla literal; solo un σ no finito (p. ej. 1 aleatorización) impide evaluarla.
            ok_s = s is not None and math.isfinite(s) and s >= 0
            if not ok_s:
                z = float("nan")
            elif s > 0:
                z = abs(M - 1) / s
            else:
                z = 0.0 if M == 1 else float("inf")
            punt = math.sqrt((M - 1) ** 2 + s ** 2) if ok_s else float("inf")
            filas.append({"metodo": metodo, "variante": ps, "M": M, "sigma": s, "z": z,
                          "puntuacion": punt, "valido": ok_s and abs(M - 1) <= 2 * s,
                          "fraccion_aceptada": fraccion_aceptada(resultado_programa, metadatos[metodo],
                                                                 "espejo_corto", ps),
                          "circuit": c["valor"], "circuit_error": c["error"]})
    candidatas = [f for f in filas if not f.get("falta")]
    validas = [f for f in candidatas if f["valido"]]
    elegida = min(validas or candidatas, key=lambda f: f["puntuacion"]) if candidatas else None
    return {"filas": filas, "elegida": elegida, "hay_validas": bool(validas)}


def imprimir_eleccion(eleccion):
    print("3) ELECCIÓN DE ESTRATEGIA (criterio del integrador, con el espejo corto)")
    print("   válido si |M−1| ≤ 2σ; puntuación = sqrt((M−1)² + σ²); se envía el circuit del válido con "
          "menor puntuación")
    print(f"   {'método':6s} {'var.':5s} {'M':>8s} {'σ':>7s} {'z':>6s} {'punt.':>7s} {'válido':>6s} "
          f"{'acept.':>7s}   circuit ± error")
    for f in eleccion["filas"]:
        if f.get("falta"):
            print(f"   {f['metodo']:6s} {f['variante']:5s}   (falta el espejo corto o la variante)")
            continue
        acept = f"{f['fraccion_aceptada']:.3f}" if f["fraccion_aceptada"] is not None else "n/d"
        print(f"   {f['metodo']:6s} {f['variante']:5s} {f['M']:+8.4f} {f['sigma']:7.4f} {f['z']:6.2f} "
              f"{f['puntuacion']:7.4f} {'sí' if f['valido'] else 'no':>6s} {acept:>7s}   "
              f"{f['circuit']:+.4f} ± {f['circuit_error']:.4f}")
    e = eleccion["elegida"]
    if e is None:
        print("   " + "!" * 74)
        print("   AVISO: no hay ningún método con espejo corto: no se puede aplicar el criterio.")
        print("   " + "!" * 74)
        return
    if not eleccion["hay_validas"]:
        print("   " + "!" * 74)
        print("   AVISO: NINGÚN método cumple |M−1| ≤ 2σ. Se muestra el de menor puntuación, pero")
        print("   DEBE DECIDIR EL INTEGRADOR (por ejemplo, plan B con la línea base del Estimator).")
        print("   " + "!" * 74)
    print(f"   ELEGIDO: {e['metodo']} con post-selección {e['variante']} → valor a enviar (circuit): "
          f"{e['circuit']:+.4f} ± {e['circuit_error']:.4f}"
          + ("" if eleccion["hay_validas"] else "   (PROVISIONAL: decide el integrador)"))


def fmt(v):
    """valor ± error entre aleatorizaciones (INTERFAZ v2) [± error del Executor, si viene]."""
    texto = f"{v['valor']:+.4f} ± {v['error']:.4f}"
    if v.get("error_executor") is not None:
        texto += f"  (Executor ± {v['error_executor']:.4f})"
    return texto


def main(ruta_jobs):
    jobs = json.loads(Path(ruta_jobs).read_text(encoding="utf-8"))
    if "executor" not in jobs or "aprendizaje" not in jobs:
        sys.exit(f"{ruta_jobs} no tiene los dos trabajos (aprendizaje y executor)")
    metadatos = json.loads((RAIZ / jobs["executor"]["metadatos"]).read_text(encoding="utf-8"))
    # Solo las estrategias que se lanzaron (28/11 16:52: la ejecución en ibm_fez lleva solo SLC).
    global ESTRATEGIAS
    ESTRATEGIAS = tuple(m for m in ESTRATEGIAS if m in metadatos)
    resultado_programa, resultado_aprendizaje = cargar_resultados(jobs)

    salida = {}
    for nombre in ESTRATEGIAS:
        pipe = pipeline_para(nombre, metadatos[nombre])
        salida[nombre] = pipe.posprocesar(resultado_programa, metadatos[nombre], resultado_aprendizaje)

    # Hermanos (qpu/REGLA_HERMANOS.md): mismo pipeline SLC, solo el elemento circuit, exacto conocido.
    hermanos = {}
    for clave, meta in metadatos.items():
        if clave.startswith("SLC_hermano"):
            r = pipeline_para("SLC", meta).posprocesar(resultado_programa, meta, resultado_aprendizaje)
            hermanos[meta["hermano"]["nombre"]] = {**meta["hermano"], "variantes": r["variantes"]["circuit"]}
    if hermanos:
        salida["HERMANOS"] = hermanos
    # Prueba de inyección (REGLA_HERMANOS.md, 29/11 ~08:35): los mismos circuitos mitigados con el modelo escalado.
    escalados = {}
    for clave, meta in metadatos.items():
        if clave.startswith("SLC_esc_"):
            r = pipeline_para("SLC", meta).posprocesar(resultado_programa, meta, resultado_aprendizaje)
            escalados[meta["escalado"]["nombre"]] = {**meta["escalado"], "variantes": r["variantes"]["circuit"]}
    if escalados:
        salida["ESCALADOS"] = escalados

    origen = "PRUEBA LOCAL (simulador)" if jobs.get("local") else f"QPU {jobs['executor']['backend']}"
    print("=" * 78)
    print(f"Resultados · {origen} · Executor {jobs['executor']['job_id']}")
    print("=" * 78)
    print("1) ESPEJOS (ideal = 1). La estrategia (SLC o PNA) se elige con el ESPEJO CORTO "
          "(INTERFAZ v2)")
    for espejo in ("espejo_corto", "espejo"):
        marca = "  ← elección de estrategia" if espejo == "espejo_corto" else ""
        print(f"  · {espejo}{marca}")
        for nombre in ESTRATEGIAS:
            r = salida[nombre]
            if r.get(espejo) is None:
                print(f"    {r.get('estrategia', nombre)}: (no lanzado)")
                continue
            print(f"    {r.get('estrategia', nombre)}")
            print(f"      principal: {fmt(r[espejo])}")
            for clave, v in variantes_de(r, espejo):
                print(f"      {clave:32s} {fmt(v)}")
    print("-" * 78)
    print("2) CIRCUIT ⟨Z6Z7⟩ (el valor que se envía; barra = desv. típica entre aleatorizaciones / "
          "√n)")
    for nombre in ESTRATEGIAS:
        r = salida[nombre]
        print(f"  {r.get('estrategia', nombre)}")
        print(f"    principal: {fmt(r['circuit'])}")
        for clave, v in variantes_de(r, "circuit"):
            print(f"    {clave:32s} {fmt(v)}")
    print("-" * 78)
    for nombre, h in hermanos.items():
        print(f"  HERMANO {nombre} (rx = {h['rx_en_pi']}·π, exacto {h['exacto']:.4f})")
        for clave, v in sorted(h["variantes"].items()):
            print(f"    {clave:32s} {fmt(v)}   sesgo {v['valor'] - h['exacto']:+.4f}")
    print("-" * 78)
    eleccion = elegir_estrategia(salida, resultado_programa, metadatos)
    imprimir_eleccion(eleccion)
    print("=" * 78)
    print("No se llama a check_result: lo hace la persona con el valor elegido.")

    # Modo lote: el posprocesado se guarda junto a su jobs.json (resultados/qpu/lote/<nombre>/).
    dir_salida = Path(ruta_jobs).resolve().parent if "lote" in Path(ruta_jobs).resolve().parts \
        else DIR_RESULTADOS
    dir_salida.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().astimezone()
    ruta = dir_salida / f"posprocesado_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    ruta.write_text(json.dumps({"fecha": marca.isoformat(), "jobs": jobs, "resultados": salida,
                                "eleccion": eleccion},
                               indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"Guardado en {ruta.relative_to(RAIZ)}")
    return salida


if __name__ == "__main__":
    import os
    _nombre = os.environ.get("QPU_NOMBRE", "").strip().lower()
    _defecto = (RAIZ / "resultados" / "qpu" / "lote" / _nombre / "jobs.json") if _nombre \
        else (RAIZ / "qpu" / "jobs.json")
    main(sys.argv[1] if len(sys.argv) > 1 else _defecto)
