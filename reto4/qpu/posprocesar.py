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

    service = QiskitRuntimeService(instance=os.environ["IBM_INSTANCE"])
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
    resultado_programa, resultado_aprendizaje = cargar_resultados(jobs)

    salida = {}
    for nombre in ESTRATEGIAS:
        pipe = pipeline_para(nombre, metadatos[nombre])
        salida[nombre] = pipe.posprocesar(resultado_programa, metadatos[nombre], resultado_aprendizaje)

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
    print("=" * 78)
    print("No se llama a check_result: lo hace la persona con el valor elegido.")

    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().astimezone()
    ruta = DIR_RESULTADOS / f"posprocesado_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    ruta.write_text(json.dumps({"fecha": marca.isoformat(), "jobs": jobs, "resultados": salida},
                               indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"Guardado en {ruta.relative_to(RAIZ)}")
    return salida


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "qpu" / "jobs.json")
