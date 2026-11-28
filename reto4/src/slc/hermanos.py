"""A9 · circuitos hermanos: el objetivo con OTRO ángulo de rx (encargo del integrador, 28/11 ~20:10).

Mismo constructor que el objetivo (`problema.construct_ising_circuit`, que ya acepta el ángulo), mismo
número de qubits y de pasos de Trotter, mismo observable Z6Z7: solo cambia θ. Tras transpilar al mismo
layout y encajonar con los mismos ajustes (comun.preparacion), las capas de 2 qubits deben ser las
MISMAS que las del objetivo (mismas refs de InjectNoise y mismas CZ), así que el modelo de ruido
aprendido vale tal cual. Su exacto (Statevector) es conocido: en hardware sirven para elegir la
variante de mitigación SIN usar el exacto del objetivo.

Contenido:
- circuito_hermano(theta), exacto_hermano(theta)
- capas_2q(boxed), comparar_capas(boxed_objetivo, boxed_hermano)
- preparar_hermanos(backend, layout, angulos=ANGULOS): lo que necesita preparar_items (INTERFAZ.md §4)
  para cada hermano: boxed + observable (virtual e ISA) + exacto. El integrador lo añade a
  qpu/ejecutar_qpu.py (aquí no se toca qpu/ ni src/comun/).

Uso (comprobaciones 1–3 de A9, sin simulación con ruido):
  .venv\\Scripts\\python.exe src\\slc\\hermanos.py
  Salida: resultados/slc/a9/comprobacion_hermanos.json (si existe, _v2, _v3, ...)
"""

import datetime
import json
import math
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

from qiskit.quantum_info import Statevector  # noqa: E402

from comun.preparacion import encajonar, observable_isa, transpilar  # noqa: E402
from problema import NUM_QUBITS, NUM_TROTTER_STEPS, RX_ANGLE, build_problem, construct_ising_circuit  # noqa: E402

RAIZ = _SRC.parent
MODELO_KINGSTON = RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json"
SALIDA = RAIZ / "resultados" / "slc" / "a9"

ANGULOS = {"pi_8": math.pi / 8, "3pi_8": 3 * math.pi / 8}  # encargo del integrador
EXACTO_OBJETIVO_ESPERADO = 0.6953125  # el integrador pide comprobar que θ = π/4 da este valor
UMBRALES_TRIVIAL = (0.2, 0.95)  # |valor| < 0,2 o > 0,95 → trivial: proponer otros ángulos y PREGUNTAR


def observable_z6z7():
    return build_problem()[2]


def circuito_hermano(theta: float):
    """El circuito objetivo con rx(theta) en lugar de rx(π/4): mismo constructor y mismos pasos."""
    return construct_ising_circuit(NUM_QUBITS, NUM_TROTTER_STEPS, theta)


def exacto_hermano(theta: float) -> float:
    """⟨Z6Z7⟩ ideal con Statevector (conocido: se puede usar para validar en hardware)."""
    return float(Statevector(circuito_hermano(theta)).expectation_value(observable_z6z7()).real)


def capas_2q(boxed):
    """Secuencia de cajas en orden: refs de InjectNoise, otras anotaciones, qubits físicos y las
    puertas de 2 qubits (nombre y qubits físicos) de su cuerpo; aparte, las de 1 qubit."""
    capas = []
    for inst in boxed.data:
        if inst.operation.name != "box":
            continue
        body = inst.operation.body
        fis = [boxed.find_bit(inst.qubits[body.find_bit(q).index]).index for q in body.qubits]
        dos, uno = [], []
        for x in body.data:
            qs = [fis[body.find_bit(q).index] for q in x.qubits]
            if len(qs) == 2:
                dos.append([x.operation.name, qs])
            elif len(qs) == 1 and x.operation.name not in ("measure", "barrier"):
                uno.append([x.operation.name, qs, [float(p) for p in x.operation.params]])
        anot = [type(a).__name__ for a in inst.operation.annotations]
        refs = [a.ref for a in inst.operation.annotations if type(a).__name__ == "InjectNoise"]
        capas.append({"refs": refs, "anotaciones": anot, "qubits": sorted(fis),
                      "puertas_2q": dos, "n_puertas_1q": len(uno), "puertas_1q": uno,
                      "medidas": sum(1 for x in body.data if x.operation.name == "measure")})
    return capas


def comparar_capas(boxed_objetivo, boxed_hermano) -> dict:
    """¿Las capas de 2 qubits del hermano son idénticas a las del objetivo (refs, qubits y CZ)?"""
    a, b = capas_2q(boxed_objetivo), capas_2q(boxed_hermano)
    clave = lambda c: (c["refs"], c["anotaciones"], c["qubits"], c["puertas_2q"], c["medidas"])  # noqa: E731
    diferencias = [i for i, (x, y) in enumerate(zip(a, b)) if clave(x) != clave(y)]
    puertas_1q_distintas = sum(1 for x, y in zip(a, b) if x["puertas_1q"] != y["puertas_1q"])
    fuera_de_cajas = lambda bc: [(x.operation.name, [bc.find_bit(q).index for q in x.qubits])  # noqa: E731
                                 for x in bc.data if x.operation.name not in ("box", "barrier")]
    return {
        "n_cajas": [len(a), len(b)],
        "identicas_2q": len(a) == len(b) and not diferencias,
        "cajas_distintas": diferencias,
        "refs_objetivo": sorted({r for c in a for r in c["refs"]}),
        "refs_hermano": sorted({r for c in b for r in c["refs"]}),
        "cajas_con_puertas_1q_distintas": puertas_1q_distintas,  # esperado: cambian los ángulos de 1q
        "instrucciones_fuera_de_cajas": [len(fuera_de_cajas(boxed_objetivo)), len(fuera_de_cajas(boxed_hermano))],
    }


def preparar_hermanos(backend, layout, angulos=None) -> dict:
    """Hermanos listos para preparar_items (INTERFAZ.md §4), uno por ángulo:
    {nombre: {"theta", "boxed", "observable" (virtual), "observable_isa", "exacto", "layout"}}.
    Uso (integrador): por cada hermano, preparar_items(program, h["boxed"], h["observable_isa"], modelo,
    backend, layout=h["layout"], observable=h["observable"], ...). Lanza ValueError si las capas de 2
    qubits de algún hermano no son idénticas a las del objetivo (el modelo aprendido no valdría)."""
    angulos = ANGULOS if angulos is None else angulos
    obs = observable_z6z7()
    circuit = build_problem()[0]
    boxed_obj, _ = encajonar(transpilar(circuit, backend, layout))
    salida = {}
    for nombre, theta in angulos.items():
        boxed, _ = encajonar(transpilar(circuito_hermano(theta), backend, layout))
        comp = comparar_capas(boxed_obj, boxed)
        if not comp["identicas_2q"]:
            raise ValueError(f"Hermano {nombre}: capas de 2 qubits distintas del objetivo: {comp}")
        salida[nombre] = {"theta": float(theta), "boxed": boxed, "observable": obs,
                          "observable_isa": observable_isa(obs, layout, backend.num_qubits),
                          "exacto": exacto_hermano(theta), "layout": list(layout)}
    return salida


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    from comun.modelo_ruido_io import cargar_modelo

    datos = {"AVISO": "Exactos de los HERMANOS (se pueden usar para validar). El del objetivo solo se "
                      "comprueba contra el valor dado por el integrador (regla 3).",
             "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}

    # 1–2. Exactos
    ex_obj = exacto_hermano(RX_ANGLE)
    ok_obj = abs(ex_obj - EXACTO_OBJETIVO_ESPERADO) < 1e-9
    print(f"θ = π/4 (objetivo, mismo constructor): {ex_obj:.10f} → coincide con 0,6953125: {ok_obj}")
    datos["comprobacion_objetivo"] = {"theta": RX_ANGLE, "exacto": ex_obj, "esperado": EXACTO_OBJETIVO_ESPERADO,
                                      "coincide_1e-9": ok_obj}
    datos["hermanos"] = {}
    for nombre, theta in ANGULOS.items():
        v = exacto_hermano(theta)
        trivial = abs(v) < UMBRALES_TRIVIAL[0] or abs(v) > UMBRALES_TRIVIAL[1]
        print(f"θ = {nombre} ({theta:.6f}): ⟨Z6Z7⟩ exacto = {v:.6f}" + ("  ¡TRIVIAL! (PREGUNTAR)" if trivial else ""))
        datos["hermanos"][nombre] = {"theta": theta, "exacto": v, "trivial": trivial}

    # 3. Capas de 2 qubits con el layout de Kingston (el del modelo aprendido)
    modelo, meta = cargar_modelo(MODELO_KINGSTON)
    layout = list(meta["layout"])
    backend = FakeKingston()
    circuit = build_problem()[0]
    boxed_obj, _ = encajonar(transpilar(circuit, backend, layout))
    refs_modelo = sorted(modelo)
    datos["layout"] = layout
    datos["refs_modelo_kingston"] = refs_modelo
    for nombre, theta in ANGULOS.items():
        boxed, _ = encajonar(transpilar(circuito_hermano(theta), backend, layout))
        comp = comparar_capas(boxed_obj, boxed)
        comp["refs_hermano_igual_modelo"] = sorted(set(comp["refs_hermano"]) & set(refs_modelo)) == refs_modelo \
            and set(comp["refs_hermano"]) <= set(refs_modelo)
        datos["hermanos"][nombre]["capas"] = comp
        print(f"{nombre}: cajas {comp['n_cajas']}; capas de 2q idénticas al objetivo: {comp['identicas_2q']}; "
              f"cajas distintas {comp['cajas_distintas']}; refs = modelo: {comp['refs_hermano_igual_modelo']}; "
              f"cajas con 1q distintas {comp['cajas_con_puertas_1q_distintas']}; "
              f"fuera de cajas {comp['instrucciones_fuera_de_cajas']}")

    # 4. La función para el integrador funciona
    h = preparar_hermanos(backend, layout)
    datos["preparar_hermanos"] = {n: {"theta": v["theta"], "exacto": v["exacto"],
                                      "observable_isa": [[lab, [int(i) for i in idx], float(c.real)] for lab, idx, c
                                                         in v["observable_isa"].to_sparse_list()]}
                                  for n, v in h.items()}
    print("preparar_hermanos:", {n: round(v["exacto"], 6) for n, v in h.items()})

    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / "comprobacion_hermanos.json"
    k = 2
    while ruta.exists():
        ruta = SALIDA / f"comprobacion_hermanos_v{k}.json"
        k += 1
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ))


if __name__ == "__main__":
    main()
