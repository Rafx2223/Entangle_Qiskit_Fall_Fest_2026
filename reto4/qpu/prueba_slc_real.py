"""Prueba de punta a punta con el SLC REAL de A (tarea C5). Solo simulador.

Decisión del integrador (vía el vigilante, 15:30; agentes/C/REVISAR.md):
- `src/slc/pipeline.py` de A tal cual (no se edita) y su simulador `slc.nucleo.simulador_con_modelo`
  (MPS sin truncamiento): el ÚNICO ruido es el modelo de Pauli-Lindblad de
  `resultados/comun/modelo_ruido_FakeTorino.json`, el mismo con el que se mitiga (el espejo debería
  volver a ≈ 1).
- 4 aleatorizaciones × 1 disparo; solo `circuit` y el espejo corto (sin espejo completo).
- PNA: el real de B (`src/pna/pipeline.py`) si está en la rama (desde el merge 3e72b0f); si no, el
  sustituto de C, con aviso.
- Elemento a elemento: cada elemento del QuantumProgram se ejecuta como un programa de un solo
  elemento y se guarda en cuanto termina (progreso visible; nada se pierde si se para).

El simulador no tiene error de lectura, así que el «aprendizaje» que se pasa a posprocesar lleva, para
la caja de medida, un mapa con tasas 0 (TREX = factor 1, coherente con el simulador). La simulación con
sustitutos de `prueba_local.py` (ruido de FakeTorino) es otra prueba distinta y sigue igual.

Uso:  .venv\\Scripts\\python.exe qpu\\prueba_slc_real.py
Después: .venv\\Scripts\\python.exe qpu\\posprocesar.py resultados\\qpu\\prueba_slc_real_<fecha>\\jobs.json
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

NUM_RANDOMIZATIONS_PRUEBA = 4   # decisión del integrador (15:30)
SHOTS_PRUEBA = 1                # 4 × 1
SEMILLA_SIMULADOR = 1234        # la que usó A para el espejo corto; se apunta en jobs.json
RUTA_MODELO = RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json"


def main():
    from qiskit.quantum_info import PauliLindbladMap
    from qiskit_ibm_runtime import Executor, QuantumProgram
    from qiskit_ibm_runtime.fake_provider import FakeTorino

    import ejecutar_qpu as E
    import resultados_locales as rl
    from comun.modelo_ruido_io import cargar_modelo
    from elegir_qubits import elegir_cadena
    from slc.nucleo import simulador_con_modelo

    E.INCLUIR_ESPEJO_CORTO, E.INCLUIR_ESPEJO_COMPLETO = True, False
    E.NUM_RANDOMIZATIONS_SLC = E.NUM_RANDOMIZATIONS_PNA = NUM_RANDOMIZATIONS_PRUEBA
    E.SHOTS_POR_ALEATORIZACION = SHOTS_PRUEBA

    marca = E.ahora()
    carpeta = RAIZ / "resultados" / "qpu" / f"prueba_slc_real_{marca.strftime('%Y%m%d_%H%M%S')}"
    carpeta.mkdir(parents=True, exist_ok=False)
    rel = lambda p: str(Path(p).relative_to(RAIZ)).replace("\\", "/")  # noqa: E731

    backend = FakeTorino()
    comun, pipelines, usados = E.cargar_modulos()
    print(f"Módulos: {usados}", flush=True)
    if not usados["SLC"].startswith("src/slc"):
        raise RuntimeError("No se encuentra src/slc/pipeline.py: esta prueba es con el SLC real")
    if not usados["PNA"].startswith("src/pna"):
        print("AVISO: no está src/pna/pipeline.py; PNA va con el SUSTITUTO de C", flush=True)
    layout = elegir_cadena(backend)["cadena"]
    problema_ = E.preparar_problema(backend, layout, comun)

    modelo, meta_modelo = cargar_modelo(RUTA_MODELO)
    if list(meta_modelo.get("layout", [])) != list(layout):
        raise RuntimeError(f"El modelo es para el layout {meta_modelo.get('layout')}, no {layout}")
    if set(modelo) != set(problema_["refs"]):
        raise RuntimeError(f"Refs del modelo {sorted(modelo)} ≠ refs del problema {problema_['refs']}")

    # «Aprendizaje» para posprocesar: capas = el modelo; medida = tasas 0 (el simulador no tiene
    # error de lectura). Mismo orden que las instrucciones únicas (la de medida, la última).
    mapas = []
    for ins in problema_["unicos"]:
        ref = E.ref_de(ins)
        mapas.append(modelo[ref] if ref else PauliLindbladMap.from_sparse_list(
            [("X", [j], 0.0) for j in range(len(layout))], num_qubits=len(layout)))
    ruta_nl = carpeta / "aprendizaje_modelo_A.json"
    rl.guardar_aprendizaje(mapas, ruta_nl)

    t0 = time.time()
    program, metadatos = E.construir_programa(problema_, modelo, backend, pipelines)
    t_prep = time.time() - t0
    ruta_meta = carpeta / "metadatos_executor.json"
    ruta_meta.write_text(json.dumps(metadatos, indent=2, ensure_ascii=False), encoding="utf-8")
    n = len(program.items)
    print(f"Programa: {n} elementos × {NUM_RANDOMIZATIONS_PRUEBA} aleat. × {SHOTS_PRUEBA} disparo; "
          f"preparación (cotas SLC incluidas) {t_prep:.0f} s", flush=True)

    sim = simulador_con_modelo(modelo, comun.qubits_por_ref(problema_["encajonados"]["circuit"],
                                                            problema_["unicos"]),
                               method="matrix_product_state", seed=SEMILLA_SIMULADOR)
    tiempos = []
    for i, item in enumerate(program.items):
        t = time.time()
        sub = QuantumProgram(shots=program.shots, items=[item], noise_maps=modelo)
        datum = Executor(mode=sim).run(sub).result()[0]
        rl.guardar_item(datum, carpeta / "programa", i)
        tiempos.append(time.time() - t)
        print(f"  elemento {i + 1}/{n} terminado en {tiempos[-1]:.1f} s (guardado)", flush=True)
    rl.cerrar_resultado_programa(carpeta / "programa", n)

    jobs = {
        "local": True,
        "aprendizaje": {"job_id": "local-modelo-A", "backend": backend.name, "layout": layout,
                        "resultado": rel(ruta_nl), "modelo": rel(RUTA_MODELO),
                        "fecha": marca.isoformat()},
        "executor": {"job_id": f"local-slc-real-{marca.strftime('%Y%m%d_%H%M%S')}",
                     "backend": "slc.nucleo.simulador_con_modelo (MPS sin truncamiento, solo el modelo de A)",
                     "layout": layout, "metadatos": rel(ruta_meta), "resultado": rel(carpeta / "programa"),
                     "fecha": marca.isoformat(), "modulos": usados,
                     "num_randomizations": NUM_RANDOMIZATIONS_PRUEBA, "shots": SHOTS_PRUEBA,
                     "semilla_simulador": SEMILLA_SIMULADOR, "segundos_preparacion": t_prep,
                     "segundos_por_elemento": tiempos},
    }
    ruta_jobs = carpeta / "jobs.json"
    ruta_jobs.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Terminado: preparación {t_prep:.0f} s + simulación {sum(tiempos):.0f} s. Guardado en "
          f"{rel(carpeta)}. Siguiente: .venv\\Scripts\\python.exe qpu\\posprocesar.py {rel(ruta_jobs)}",
          flush=True)


if __name__ == "__main__":
    main()
