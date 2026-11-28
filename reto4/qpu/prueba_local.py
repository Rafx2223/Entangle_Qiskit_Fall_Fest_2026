"""Prueba de punta a punta en local (tarea C5 del agente C). Solo simulador.

Hace lo mismo que `ejecutar_qpu.py` (mismas funciones de preparación, mismo QuantumProgram con SLC y
PNA, un solo trabajo del Executor), con estas diferencias, todas decididas por el vigilante
(agentes/C/REVISAR.md):
- El aprendizaje de ruido se sustituye por el modelo sustituto (`NoiseLearnerV3` no admite modo
  local; comprobado).
- Simulador: `AerSimulator` con `NoiseModel.from_backend(FakeTorino)` y `rx` añadida a las puertas
  base (rx ideal), porque FakeTorino no tiene `rx` y las medidas de post-selección la usan
  (decisión 13:05, opción 1).
- 4 aleatorizaciones por elemento (64 disparos por aleatorización).

Guarda todo en `resultados/qpu/prueba_local_<fecha>/` (incluido un `jobs.json` propio; no toca
`qpu/jobs.json`). Después:
    .venv\\Scripts\\python.exe qpu\\posprocesar.py resultados\\qpu\\prueba_local_<fecha>\\jobs.json
"""

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "qpu"))
sys.stdout.reconfigure(encoding="utf-8")

import guardia_qpu  # noqa: F401,E402

import json  # noqa: E402

NUM_RANDOMIZATIONS_PRUEBA = 4  # decisión del vigilante (REVISAR.md, 13:05)
SHOTS_PRUEBA = 64              # disparos por aleatorización de la prueba (los de la decisión de 13:05)
BACKEND_FALSO = "FakeTorino"
METODO_SIM = "matrix_product_state"


def simulador(backend, depuracion=False):
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel

    ruido = NoiseModel.from_backend(backend)
    if depuracion:  # solo para depurar el cableado: sin ruido (no es la prueba de C5)
        return AerSimulator(basis_gates=sorted(set(ruido.basis_gates) | {"rx"}),
                            coupling_map=backend.coupling_map, method=METODO_SIM)
    return AerSimulator(noise_model=ruido, basis_gates=sorted(set(ruido.basis_gates) | {"rx"}),
                        coupling_map=backend.coupling_map, method=METODO_SIM)


def main(depuracion=False):
    """`depuracion=True` (opción --depuracion): simulador sin ruido y 1 aleatorización, para cazar
    errores de cableado rápido. Se guarda en `resultados/qpu/depuracion_<fecha>/`. No cuenta como C5."""
    global NUM_RANDOMIZATIONS_PRUEBA
    if depuracion:
        NUM_RANDOMIZATIONS_PRUEBA = 1
    from qiskit_ibm_runtime import Executor, fake_provider

    import _sustitutos as sus
    import ejecutar_qpu as E
    import resultados_locales as rl
    from elegir_qubits import elegir_cadena

    marca = E.ahora()
    prefijo = "depuracion" if depuracion else "prueba_local"
    carpeta = RAIZ / "resultados" / "qpu" / f"{prefijo}_{marca.strftime('%Y%m%d_%H%M%S')}"
    carpeta.mkdir(parents=True, exist_ok=False)
    rel = lambda p: str(Path(p).relative_to(RAIZ)).replace("\\", "/")  # noqa: E731

    backend = getattr(fake_provider, BACKEND_FALSO)()
    comun, pipelines, usados = E.cargar_modulos()
    usados["modelo de ruido"] = "SUSTITUTO (errores de FakeTorino) en lugar de NoiseLearnerV3"
    layout = elegir_cadena(backend)["cadena"]
    problema_ = E.preparar_problema(backend, layout, comun)

    # «Aprendizaje» sustituto, en el orden de las instrucciones únicas (como NoiseLearnerV3Results).
    boxed_ref = problema_["encajonados"]["circuit"]
    modelo = sus.modelo_sustituto(problema_["unicos"], boxed_ref, backend)
    mapas = []
    for ins in problema_["unicos"]:
        ref = E.ref_de(ins)
        mapas.append(modelo[ref] if ref else sus.medida_sustituta(boxed_ref, backend))
    ruta_nl = carpeta / "aprendizaje_sustituto.json"
    rl.guardar_aprendizaje(mapas, ruta_nl)

    # Tamaño de la prueba (decisión del vigilante, 13:05): 4 aleatorizaciones × 64 disparos.
    E.NUM_RANDOMIZATIONS_SLC = E.NUM_RANDOMIZATIONS_PNA = NUM_RANDOMIZATIONS_PRUEBA
    E.SHOTS_POR_ALEATORIZACION = SHOTS_PRUEBA
    program, metadatos = E.construir_programa(problema_, modelo, backend, pipelines)
    ruta_meta = carpeta / "metadatos_executor.json"
    ruta_meta.write_text(json.dumps(metadatos, indent=2, ensure_ascii=False), encoding="utf-8")
    disparos = sum(int(it.shape[0]) for it in program.items) * program.shots
    print(f"Programa: {len(program.items)} elementos, {disparos} disparos. Módulos: {usados}",
          flush=True)

    sim = simulador(backend, depuracion)
    t0 = time.time()
    resultado = Executor(mode=sim).run(program).result()
    segundos = time.time() - t0
    print(f"Executor local terminado en {segundos:.0f} s", flush=True)
    rl.guardar_resultado_programa(resultado, carpeta / "programa")

    jobs = {
        "local": True,
        "aprendizaje": {"job_id": "local-sustituto", "backend": backend.name, "layout": layout,
                        "resultado": rel(ruta_nl), "fecha": marca.isoformat()},
        "executor": {"job_id": f"local-{marca.strftime('%Y%m%d_%H%M%S')}",
                     "backend": (f"AerSimulator({METODO_SIM}, SIN RUIDO, depuración)" if depuracion
                                 else f"AerSimulator({METODO_SIM}, ruido {backend.name} + rx ideal)"),
                     "layout": layout, "metadatos": rel(ruta_meta),
                     "resultado": rel(carpeta / "programa"), "fecha": marca.isoformat(),
                     "modulos": usados, "num_randomizations": NUM_RANDOMIZATIONS_PRUEBA,
                     "shots": program.shots, "disparos": disparos, "segundos": segundos},
    }
    ruta_jobs = carpeta / "jobs.json"
    ruta_jobs.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Guardado en {rel(carpeta)}. Siguiente: .venv\\Scripts\\python.exe qpu\\posprocesar.py "
          f"{rel(ruta_jobs)}", flush=True)


if __name__ == "__main__":
    main(depuracion="--depuracion" in sys.argv[1:])
