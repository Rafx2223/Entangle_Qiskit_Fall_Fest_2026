"""Exporta a resultados/comun/ los modelos de ruido APRENDIDOS en la QPU real (NoiseLearnerV3),
en el formato común de INTERFAZ.md §3, para usarlos en simulación sin cuenta de IBM.

Solo descarga resultados de trabajos ya hechos: no envía nada ni gasta QPU.
Uso (desde reto4/, con QPU_PERMITIDO=si e IBM_INSTANCE definidos):
    .venv/bin/python qpu/exportar_modelos.py qpu/jobs.json resultados/qpu/lote/rafa_2/jobs.json
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "qpu"))

import ejecutar_qpu as eq  # noqa: E402  (importa la guardia: hace falta QPU_PERMITIDO=si)
from comun.modelo_ruido_io import guardar_modelo, cargar_modelo  # noqa: E402
from comun.preparacion import qubits_por_ref  # noqa: E402


def exportar(ruta_jobs, service, comun):
    jobs = json.loads(Path(ruta_jobs).read_text(encoding="utf-8"))
    ap = jobs["aprendizaje"]
    backend = service.backend(ap["backend"], use_fractional_gates=True)
    problema_ = eq.preparar_problema(backend, ap["layout"], comun)
    resultado = service.job(ap["job_id"]).result()
    modelo = resultado.to_dict(problema_["unicos"], require_refs=False)
    boxed = problema_["encajonados"]["circuit"]
    qref = {str(k): v for k, v in qubits_por_ref(boxed, problema_["unicos"]).items()}
    modelo = {str(k): v for k, v in modelo.items() if str(k) in qref}
    fecha = ap.get("fecha", "")[:10].replace("-", "")
    ruta = RAIZ / "resultados" / "comun" / f"modelo_ruido_{ap['backend']}_{fecha}.json"
    if ruta.exists():
        ruta = ruta.with_name(ruta.stem + f"_{ap['job_id']}.json")
    guardar_modelo(ruta, modelo, {
        "backend": ap["backend"], "fecha": ap.get("fecha"), "layout": ap["layout"],
        "qubits_por_ref": qref,
        "receta": (f"Aprendido en la QPU real con NoiseLearnerV3 (trabajo {ap['job_id']}, "
                   f"{ap['backend']}, {ap.get('fecha')}), opciones {json.dumps(ap.get('opciones'))}. "
                   "Capas únicas de CZ del circuito encajonado con src/comun/preparacion.py sobre "
                   "este layout. Solo capas de puertas; el ruido de medida (TREX) no se incluye."),
    })
    cargar_modelo(ruta)  # comprobación: se vuelve a leer
    print(f"{ap['backend']}: {len(modelo)} capas → {ruta.relative_to(RAIZ)}")


if __name__ == "__main__":
    import os
    from qiskit_ibm_runtime import QiskitRuntimeService

    service = QiskitRuntimeService(instance=os.environ.get("IBM_INSTANCE"), name=os.environ.get("IBM_CUENTA") or None)
    comun, _, _ = eq.cargar_modulos()
    for r in sys.argv[1:]:
        exportar(r, service, comun)
