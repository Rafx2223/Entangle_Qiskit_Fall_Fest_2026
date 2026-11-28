"""A7 · validación de slc.ruido_capa contra slc.nucleo.simulador_con_modelo.

Con el modelo de ibm_kingston RECORTADO a los términos que caben en las CZ de cada capa (1q y 2q de
los pares con CZ), los dos métodos deben dar lo mismo (dentro del error estadístico) para el
elemento SIN mitigar del espejo corto. Además se cuenta que haya un PauliLindbladError por caja.

Uso: .venv\\Scripts\\python.exe src\\slc\\comprobacion3_validar.py [aleat] [disparos]
Salida: resultados/slc/comprobacion3/validacion_ruido_capa.json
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

from qiskit.quantum_info import PauliLindbladMap  # noqa: E402
from qiskit_ibm_runtime import Executor, QuantumProgram  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeKingston  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import encajonar, observable_isa, transpilar  # noqa: E402
from problema import build_problem  # noqa: E402
from slc import ruido_capa  # noqa: E402
from slc.nucleo import simulador_con_modelo  # noqa: E402
from slc.pipeline import espejo_corto, posprocesar, preparar_items  # noqa: E402

RAIZ = _SRC.parent
MODELO = RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json"


def recortar(modelo, qubits_por_ref, layout):
    """Pone a 0 las tasas de los términos cuyos qubits no caben en un par con CZ de esa capa."""
    pares = [{tuple(sorted(layout[i:i + 2])) for i in range(p, len(layout) - 1, 2)} for p in (0, 1)]
    salida = {}
    for ref, plm in modelo.items():
        qs = qubits_por_ref[ref]
        lista = plm.to_sparse_list()
        dospq = {tuple(sorted(qs[i] for i in idx)) for _, idx, r in lista if len(idx) == 2 and r > 0}
        cz = max(pares, key=lambda p: len(p & dospq))
        en_cz = {q for p in cz for q in p}
        # Se conservan TODOS los generadores (merge_bounds de SLC los necesita); fuera de las CZ, tasa 0.
        terminos = [(e, idx, r if (len(idx) == 1 and qs[idx[0]] in en_cz)
                     or tuple(sorted(qs[i] for i in idx)) in cz else 0.0) for e, idx, r in lista]
        salida[ref] = PauliLindbladMap.from_sparse_list(terminos, num_qubits=plm.num_qubits)
    return salida


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    aleat = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    disparos = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    backend = FakeKingston()
    _, _, obs = build_problem()
    completo, meta_modelo = cargar_modelo(MODELO)
    layout = list(meta_modelo["layout"])
    recortado = recortar(completo, meta_modelo["qubits_por_ref"], layout)
    for ref in completo:
        print(f"{ref}: tasa total {sum(completo[ref].rates):.5f} → recortado {sum(recortado[ref].rates):.5f}")

    boxed, _ = encajonar(transpilar(espejo_corto(), backend, layout))
    program = QuantumProgram(shots=disparos, noise_maps=recortado)
    meta = preparar_items(program, boxed, observable_isa(obs, layout, backend.num_qubits), recortado, backend,
                          layout=layout, observable=obs, boxed_espejo_corto=boxed, num_randomizations=aleat,
                          elementos=("espejo_corto",))
    meta = json.loads(json.dumps(meta))
    m = meta["circuitos"]["espejo_corto"]
    program = QuantumProgram(shots=disparos, items=[program.items[m["indice_sin_mitigar"]]], noise_maps=recortado)
    m["indice_mitigado"] = m["indice_sin_mitigar"] = 0

    t = time.time()
    sim = simulador_con_modelo(recortado, meta_modelo["qubits_por_ref"], method="matrix_product_state")
    r_cz = Executor(mode=sim, options={"simulator": {"seed_simulator": 11}}).run(program).result()
    v_cz = posprocesar(r_cz, meta, None)["variantes"]["espejo_corto"]["sin_mitigar"]
    t_cz = time.time() - t
    t = time.time()
    r_capa, n_err = ruido_capa.ejecutar(program, recortado, semilla=12)
    v_capa = posprocesar(r_capa, meta, None)["variantes"]["espejo_corto"]["sin_mitigar"]
    t_capa = time.time() - t
    dif = v_capa["valor"] - v_cz["valor"]
    sig = (v_capa["error"] ** 2 + v_cz["error"] ** 2) ** 0.5
    print(f"errores de capa insertados por circuito: {n_err} (cajas con CZ esperadas: 16)")
    print(f"sin mitigar, ruido por CZ   : {v_cz['valor']:.4f} ± {v_cz['error']:.4f} ({t_cz:.0f} s)")
    print(f"sin mitigar, ruido por capa : {v_capa['valor']:.4f} ± {v_capa['error']:.4f} ({t_capa:.0f} s)")
    print(f"diferencia {dif:+.4f} = {dif / sig:+.2f} σ")

    (RAIZ / "resultados" / "slc" / "comprobacion3").mkdir(parents=True, exist_ok=True)
    carpeta = RAIZ / "resultados" / "slc" / "comprobacion3"
    ruta = carpeta / "validacion_ruido_capa.json"
    k = 2
    while ruta.exists():  # regla 8: no se sobrescribe (la 1.ª versión contaba mal los errores: 0)
        ruta = carpeta / f"validacion_ruido_capa_v{k}.json"
        k += 1
    ruta.write_text(json.dumps({
        "AVISO": "Validación del inyector de ruido de capa (simulación).",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "modelo": "ibm_kingston recortado a los términos de las CZ", "elemento": "espejo_corto sin mitigar",
        "aleatorizaciones": aleat, "disparos_por_aleatorizacion": disparos,
        "errores_insertados_por_circuito": n_err,
        "ruido_por_cz": v_cz, "ruido_por_capa": v_capa, "diferencia": dif, "diferencia_sigmas": dif / sig,
        "segundos": {"por_cz": t_cz, "por_capa": t_capa},
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ))


if __name__ == "__main__":
    main()
