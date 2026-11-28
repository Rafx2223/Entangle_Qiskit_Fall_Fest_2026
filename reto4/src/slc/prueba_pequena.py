"""A4, versión pequeña: SLC con 6 qubits y 2 pasos de Trotter, modelo conocido inyectado.

Comprueba que el Executor local acepta programas con samplex y cuánto tarda. Mismo circuito de
Ising que el reto (problema.construct_ising_circuit, rx = π/4), observable Z_{n/2-1} Z_{n/2}.
Ruido del simulador: SOLO el modelo de Pauli-Lindblad de A3 (receta de comun.modelo_ruido).

Uso:  .venv\\Scripts\\python.exe src\\slc\\prueba_pequena.py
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

import numpy as np  # noqa: E402
from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import SparsePauliOp, Statevector  # noqa: E402
from qiskit_addon_utils.noise_management.post_selection import PostSelector  # noqa: E402
from qiskit_ibm_runtime import Executor, QuantumProgram  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido import construir_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, transpilar  # noqa: E402
from problema import RX_ANGLE, construct_ising_circuit  # noqa: E402
from slc.nucleo import (  # noqa: E402
    OPCIONES_LAB, agregar_item, construir_template, preparar_slc, simulador_con_modelo, valor_item,
)

N, PASOS = 6, 2
SEMILLAS = [1234, 1235, 1236]  # 3 semillas para SLC (CLAUDE.md §5)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.time()
    circ = construct_ising_circuit(N, PASOS, RX_ANGLE)
    mirror = QuantumCircuit(N)
    mirror.compose(circ, inplace=True)
    mirror.barrier()
    mirror.compose(circ.inverse(), inplace=True)
    mid = N // 2
    obs = SparsePauliOp.from_sparse_list([("ZZ", [mid - 1, mid], 1.0)], num_qubits=N)
    exacto = {"circuit": float(Statevector(circ).expectation_value(obs).real),
              "circuit_mirror": float(Statevector(mirror).expectation_value(obs).real)}

    backend = FakeTorino()
    layout = elegir_layout(backend, circ)
    cajas = {k: encajonar(transpilar(qc, backend, layout)) for k, qc in
             (("circuit", circ), ("circuit_mirror", mirror))}
    modelo, qubits_ref, detalle = construir_modelo(backend, *cajas["circuit"])
    modelo_m, _, _ = construir_modelo(backend, *cajas["circuit_mirror"])
    assert modelo.keys() == modelo_m.keys()
    print("layout:", layout, "| refs:", list(modelo))

    o = OPCIONES_LAB
    program = QuantumProgram(shots=o["shots_per_randomization"], noise_maps=modelo)
    preps, plantillas, indices = {}, {}, {}
    for nombre, (boxed, unique_2q) in cajas.items():
        t = time.time()
        prep = preparar_slc(boxed, unique_2q, obs, layout, modelo, backend)
        template, samplex = construir_template(boxed, backend, o["x_pulse_type"])
        preps[nombre], plantillas[nombre] = prep, template
        indices[nombre] = {
            "mitigado": agregar_item(program, template, samplex, prep, True, o["num_randomizations"]),
            "sin_mitigar": agregar_item(program, template, samplex, prep, False, o["num_randomizations"]),
        }
        print(f"{nombre}: γ = {prep['gamma']:.4f} (PEC completo {prep['gamma_pec']:.4f}), "
              f"sesgo acotado {prep['sesgo']:.2e}, parte clásica {time.time() - t:.1f} s")

    sim = simulador_con_modelo(modelo, qubits_ref)
    pss = {k: PostSelector.from_circuit(circuit=plantillas[k], coupling_map=backend.coupling_map)
           for k in cajas}
    filas = {k: {"exacto": exacto[k], "gamma": preps[k]["gamma"], "gamma_pec": preps[k]["gamma_pec"],
                 "sesgo_acotado": preps[k]["sesgo"], "por_semilla": {}} for k in cajas}
    t_exec = 0.0
    for semilla in SEMILLAS:
        t = time.time()
        ex = Executor(mode=sim, options={"simulator": {"seed_simulator": semilla}})
        resultado = ex.run(program).result()
        t_exec += time.time() - t
        for nombre in cajas:
            prep, idx, fila = preps[nombre], indices[nombre], {}
            for etiqueta, mitigado in (("mitigado", True), ("sin_mitigar", False)):
                datum = resultado[idx[etiqueta]]
                for est in (None, "node", "edge"):
                    fila[f"{etiqueta}_{est or 'sin_ps'}"] = valor_item(
                        datum, prep, mitigado, pss[nombre] if est else None, est)
            filas[nombre]["por_semilla"][semilla] = fila
            m, s = fila["mitigado_sin_ps"], fila["sin_mitigar_sin_ps"]
            print(f"semilla {semilla} · {nombre}: sin mitigar {s['valor']:.4f} ± {s['error']:.4f} "
                  f"| SLC {m['valor']:.4f} ± {m['error']:.4f} (executor ± {m['error_executor']:.4f}, "
                  f"{m['n_aleatorizaciones_usadas']} aleat.) | node {fila['mitigado_node']['valor']:.4f} "
                  f"| edge {fila['mitigado_edge']['valor']:.4f} | aviso ponderar "
                  f"{any(f['aviso_ponderar'] for f in fila.values())}")
    print(f"Executor local: {len(program.items)} elementos × {len(SEMILLAS)} semillas en {t_exec:.1f} s")
    for nombre, f in filas.items():
        for etiqueta in ("mitigado_sin_ps", "sin_mitigar_sin_ps"):
            vals = np.array([f["por_semilla"][s][etiqueta]["valor"] for s in SEMILLAS])
            errs = np.array([f["por_semilla"][s][etiqueta]["error"] for s in SEMILLAS])
            media, err_media = float(vals.mean()), float(np.sqrt((errs**2).sum()) / len(SEMILLAS))
            f[etiqueta + "_media"] = {"valor": media, "error": err_media,
                                      "desv_tipica_semillas": float(vals.std(ddof=1))}
            print(f"{nombre} {etiqueta}: media {media:.4f} ± {err_media:.4f} "
                  f"(desv. semillas {vals.std(ddof=1):.4f}) | |error| {abs(media - f['exacto']):.4f} "
                  f"= {abs(media - f['exacto']) / err_media:.1f} σ")

    salida = {
        "AVISO": "Simulación con modelo inyectado; los exactos son solo para calibrar.",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": "FakeTorino", "num_qubits": N, "pasos": PASOS, "layout": layout,
        "semillas": SEMILLAS, "opciones": o, "detalle_capas": detalle, "resultados": filas,
        "segundos_executor": t_exec, "segundos_totales": time.time() - t0,
    }
    ruta = _SRC.parent / "resultados" / "slc" / "prueba_pequena.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(_SRC.parent), f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
