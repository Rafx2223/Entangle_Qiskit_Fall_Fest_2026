"""A3 (T4, vía c): modelo de Pauli-Lindblad conocido por capa única de CZ, inyectado de forma controlada.

Receta (decidida por el vigilante, ver agentes/A/REVISAR.md, 28/11 ~12:30):
- Generadores: los de `generate_noise_model_paulis` (pesos 1 y 2 sobre las aristas entre los
  qubits de la caja), locales a la caja (índice k = k-ésimo qubit físico en orden creciente).
- Cada CZ (a,b) de la capa, con error e = backend.target['cz'][(a,b)].error, es un despolarizante
  de 2 qubits: r = 5e/4 y λ = −ln(1 − 16r/15)/16 en los 15 Paulis sobre {a,b} (9 de peso 2 y los
  6 de peso 1 de a y de b). Aristas sin CZ en la capa: λ = 0. Sin término de sx.
- El mismo modelo en cada repetición de la capa única. Sin ruido de lectura ni de otro tipo.

Inyección: se aplana el circuito encajonado (cuerpos de las cajas, sin twirling) en un circuito
compacto de 15 qubits (qubit compacto i = qubit físico layout[i]) y se añade un
`PauliLindbladError` de Aer justo después de cada caja con InjectNoise.

Uso:  .venv\\Scripts\\python.exe src\\comun\\modelo_ruido.py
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
from qiskit.quantum_info import Pauli, PauliLindbladMap  # noqa: E402
from qiskit_addon_slc.utils import generate_noise_model_paulis  # noqa: E402

from comun.preparacion import qubits_por_ref  # noqa: E402

RECETA = (
    "Vía (c) de T4, opción 1 decidida por el vigilante (agentes/A/REVISAR.md, 28/11/2026). "
    "Generadores: los de qiskit_addon_slc.utils.generate_noise_model_paulis (pesos 1 y 2 sobre las "
    "aristas del mapa de acoplamiento entre los qubits de la caja). Tasas: cada CZ (a,b) de la capa "
    "con error medio de puerta e = backend.target['cz'][(a,b)].error se modela como canal "
    "despolarizante de 2 qubits (d = 4). Infidelidad de proceso r = (d+1)e/d = 5e/4. Un "
    "despolarizante tiene la misma fidelidad de Pauli f = 1 - d^2 r/(d^2-1) = 1 - 16r/15 para los 15 "
    "Paulis no triviales. En un modelo de Pauli-Lindblad con tasa uniforme λ en los 15 generadores "
    "sobre {a,b}, f_Q = exp(-2 Σ_{P anticonmuta con Q} λ_P) = exp(-16λ), porque cada Q no trivial "
    "anticonmuta con 8 de los 15. Igualando: λ = -ln(1 - 16r/15)/16 (≈ r/15). Esa λ va a los 9 "
    "términos de peso 2 sobre (a,b) y a los 6 de peso 1 sobre a y b. Aristas sin CZ en la capa: "
    "λ = 0. Sin término de sx. El mismo modelo en cada repetición de la capa única. Inyección "
    "controlada en simulación: PauliLindbladError de Aer justo después de cada caja de CZ, sin "
    "ningún otro ruido (ni lectura, ni relajación)."
)


def lambda_despolarizante_cz(e: float) -> float:
    r = 5.0 * e / 4.0
    return float(-np.log(1.0 - 16.0 * r / 15.0) / 16.0)


def _pares_cz(boxed: QuantumCircuit, inst) -> list[tuple[int, int]]:
    body = inst.operation.body
    pares = []
    for x in body.data:
        if x.operation.name == "cz":
            fis = [boxed.find_bit(inst.qubits[body.find_bit(q).index]).index for q in x.qubits]
            pares.append(tuple(sorted(fis)))
    return pares


def construir_modelo(backend, boxed: QuantumCircuit, unique_2q):
    """Devuelve (modelo, qubits_ref, detalle). modelo: ref -> PauliLindbladMap local a la caja."""
    candidatos = generate_noise_model_paulis(unique_2q, backend.coupling_map, boxed)
    qubits_ref = qubits_por_ref(boxed, unique_2q)
    modelo, detalle = {}, {}
    for inst in unique_2q:
        refs = [a.ref for a in inst.operation.annotations if type(a).__name__ == "InjectNoise"]
        if not refs:
            continue  # caja de medidas: fuera del modelo (decisión del vigilante)
        ref = refs[0]
        qubits = qubits_ref[ref]
        pares = _pares_cz(boxed, inst)
        lam_qubit, lam_par = {}, {}
        for a, b in pares:
            clave = (a, b) if (a, b) in backend.target["cz"] else (b, a)
            e = backend.target["cz"][clave].error
            lam = lambda_despolarizante_cz(e)
            lam_par[(a, b)] = lam
            for q in (a, b):
                if q in lam_qubit:
                    raise RuntimeError(f"{ref}: el qubit {q} está en dos CZ de la misma capa")
                lam_qubit[q] = lam
        terminos = []
        for etiqueta, indices in candidatos[ref].to_sparse_list():
            fis = tuple(sorted(qubits[i] for i in indices))
            if len(fis) == 1:
                lam = lam_qubit.get(fis[0], 0.0)
            else:
                lam = lam_par.get(fis, 0.0)
            terminos.append((etiqueta, list(indices), lam))
        plm = PauliLindbladMap.from_sparse_list(terminos, num_qubits=len(qubits))
        # Comprobación: todo término con λ > 0 cae dentro de un CZ de esta capa.
        for etiqueta, indices, lam in plm.to_sparse_list():
            if lam > 0:
                fis = sorted(qubits[i] for i in indices)
                assert any(set(fis) <= set(p) for p in pares), (ref, etiqueta, fis)
        modelo[ref] = plm
        detalle[ref] = {
            "pares_cz": [list(p) for p in pares],
            "lambda_por_par": {f"{a}-{b}": lam for (a, b), lam in lam_par.items()},
            "num_generadores": plm.num_terms,
            "num_tasas_no_nulas": int(np.count_nonzero(plm.rates)),
            "gamma_capa": float(plm.inverse().gamma()),
        }
    return modelo, qubits_ref, detalle


def _error_aer(plm: PauliLindbladMap):
    from qiskit_aer.noise import PauliLindbladError

    n = plm.num_qubits
    gens, tasas = [], []
    for etiqueta, indices, lam in plm.to_sparse_list():
        letras = ["I"] * n
        for c, i in zip(etiqueta, indices):
            letras[n - 1 - int(i)] = c  # Pauli de Qiskit: el carácter de la derecha es el qubit 0
        gens.append(Pauli("".join(letras)))
        tasas.append(float(lam))
    return PauliLindbladError(gens, tasas)


def circuito_compacto(boxed: QuantumCircuit, layout: list[int], modelo=None, qubits_ref=None,
                      paulis_muestreados=None) -> QuantumCircuit:
    """Aplana `boxed` en un circuito de len(layout) qubits, sin medidas ni barreras.

    - modelo + qubits_ref: añade un PauliLindbladError de Aer tras cada caja con InjectNoise.
    - paulis_muestreados: iterador que da, para cada caja con InjectNoise y en orden, un
      QubitSparsePauli local (de PauliLindbladMap.sample); se añaden como puertas de Pauli.
    """
    compacto = {q: i for i, q in enumerate(layout)}
    qc = QuantumCircuit(len(layout))
    errores = {ref: _error_aer(plm) for ref, plm in (modelo or {}).items()}
    n_cajas_ruido = 0
    for inst in boxed.data:
        op = inst.operation
        if op.name == "box":
            body = op.body
            for x in body.data:
                if x.operation.name in ("measure", "barrier"):
                    continue
                qs = [compacto[boxed.find_bit(inst.qubits[body.find_bit(q).index]).index]
                      for q in x.qubits]
                qc.append(x.operation, qs)
            refs = [a.ref for a in op.annotations if type(a).__name__ == "InjectNoise"]
            if refs:
                n_cajas_ruido += 1
                ref = refs[0]
                if modelo is not None:
                    qs = [compacto[q] for q in qubits_ref[ref]]
                    qc.append(errores[ref], qs)
                if paulis_muestreados is not None:
                    p = next(paulis_muestreados[ref])
                    for c, i in zip(*_etiqueta_indices(p)):
                        q = compacto[qubits_ref[ref][i]]
                        getattr(qc, c.lower())(q)
        elif op.name in ("measure", "barrier"):
            continue
        else:
            qs = [compacto[boxed.find_bit(q).index] for q in inst.qubits]
            qc.append(op, qs)
    qc.metadata = {"cajas_con_ruido": n_cajas_ruido}
    return qc


def _etiqueta_indices(qsp):
    """(etiqueta, índices) de los factores no triviales de un QubitSparsePauli."""
    etiqueta = qsp.to_pauli().to_label()  # el carácter de la derecha es el qubit 0
    n = len(etiqueta)
    pares = [(etiqueta[n - 1 - i], i) for i in range(n) if etiqueta[n - 1 - i] != "I"]
    return [c for c, _ in pares], [i for _, i in pares]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    from qiskit.quantum_info import SparsePauliOp, Statevector
    from qiskit_aer import AerSimulator
    from qiskit_ibm_runtime.fake_provider import FakeTorino

    from comun.modelo_ruido_io import cargar_modelo, guardar_modelo
    from comun.preparacion import elegir_layout, encajonar, transpilar
    from comun.referencia import cargar_referencia
    from problema import build_problem

    PRECISION = 0.01  # precisión objetivo, la de referencia de CLAUDE.md §3
    SHOTS_AER = int(np.ceil(1 / PRECISION**2))  # |valor por disparo| <= 1 -> error típico <= 0,01
    SEMILLA = 1234

    t0 = time.time()
    circuit, circuit_mirror, observable = build_problem()
    backend = FakeTorino()
    layout = elegir_layout(backend, circuit)
    cajas = {}
    for nombre, qc in (("circuit", circuit), ("circuit_mirror", circuit_mirror)):
        cajas[nombre] = encajonar(transpilar(qc, backend, layout))

    modelo, qubits_ref, detalle = construir_modelo(backend, *cajas["circuit"])
    modelo_m, _, _ = construir_modelo(backend, *cajas["circuit_mirror"])
    assert modelo.keys() == modelo_m.keys(), "el espejo tiene otras refs"
    for ref in modelo:
        assert modelo[ref].to_sparse_list() == modelo_m[ref].to_sparse_list(), ref
    print("refs:", list(modelo), "| mismo modelo para circuit y espejo")
    for ref, d in detalle.items():
        print(f"  {ref}: {d['num_generadores']} generadores, {d['num_tasas_no_nulas']} no nulos, "
              f"γ capa = {d['gamma_capa']:.4f}")

    RUTA = _SRC.parent / "resultados" / "comun" / "modelo_ruido_FakeTorino.json"
    guardar_modelo(RUTA, modelo, {"backend": "FakeTorino", "receta": RECETA, "layout": layout,
                                  "qubits_por_ref": qubits_ref})
    modelo_c, meta = cargar_modelo(RUTA)  # a partir de aquí, SOLO el modelo cargado del JSON
    for ref in modelo:
        a = sorted((l, tuple(i), round(float(r), 15)) for l, i, r in modelo[ref].to_sparse_list())
        b = sorted((l, tuple(i), round(float(r), 15)) for l, i, r in modelo_c[ref].to_sparse_list())
        assert a == b, ref
    print("JSON guardado y cargado:", RUTA.relative_to(_SRC.parent))

    ref_exacta = cargar_referencia()
    obs_c = SparsePauliOp.from_sparse_list([("ZZ", [6, 7], 1.0)], num_qubits=len(layout))
    sim = AerSimulator(method="statevector")
    filas = {}
    for nombre in ("circuit", "circuit_mirror"):
        boxed, _ = cajas[nombre]
        # (i) aplanado sin ruido == referencia exacta
        limpio = circuito_compacto(boxed, layout)
        v0 = float(Statevector(limpio).expectation_value(obs_c).real)
        assert abs(v0 - ref_exacta[nombre]) < 1e-9, (nombre, v0, ref_exacta[nombre])
        # (ii) Aer con PauliLindbladError tras cada caja de CZ
        ruidoso = circuito_compacto(boxed, layout, modelo_c, meta["qubits_por_ref"])
        ruidoso.save_expectation_value(obs_c, list(range(len(layout))), pershot=True)
        t = time.time()
        res = sim.run(ruidoso, shots=SHOTS_AER, seed_simulator=SEMILLA).result()
        vals = np.asarray(res.data()["expectation_value"], dtype=float)
        v_aer, e_aer, t_aer = float(vals.mean()), float(vals.std(ddof=1) / np.sqrt(vals.size)), time.time() - t
        filas[nombre] = {"exacto_sin_ruido": v0, "cajas_con_ruido": ruidoso.metadata["cajas_con_ruido"],
                         "aer_valor": v_aer, "aer_error": e_aer, "aer_disparos": SHOTS_AER,
                         "aer_segundos": t_aer}
        print(f"{nombre}: sin ruido {v0:.6f} | Aer inyectado {v_aer:.4f} ± {e_aer:.4f} "
              f"({filas[nombre]['cajas_con_ruido']} cajas con ruido, {t_aer:.1f} s)")

    # (iii) comprobación independiente: muestreo con PauliLindbladMap.sample + Statevector exacto
    # (solo espejo; nº de muestras hasta error típico <= PRECISION o 600 s)
    boxed, _ = cajas["circuit_mirror"]
    n_por_ref = {ref: sum(1 for i in boxed.data if i.operation.name == "box" and any(
        getattr(a, "ref", None) == ref and type(a).__name__ == "InjectNoise"
        for a in i.operation.annotations)) for ref in modelo_c}
    rng_semilla = SEMILLA
    muestras, t = [], time.time()
    while True:
        lote = 50
        iters = {}
        for ref, plm in modelo_c.items():
            s = plm.sample(lote * n_por_ref[ref], seed=rng_semilla)
            rng_semilla += 1
            iters[ref] = iter([s[k] for k in range(len(s))])
        for _ in range(lote):
            qc = circuito_compacto(boxed, layout, qubits_ref=meta["qubits_por_ref"], paulis_muestreados=iters)
            muestras.append(float(Statevector(qc).expectation_value(obs_c).real))
        err = np.std(muestras, ddof=1) / np.sqrt(len(muestras))
        if err <= PRECISION or time.time() - t > 600:
            break
    v_mc, e_mc = float(np.mean(muestras)), float(err)
    diff = abs(v_mc - filas["circuit_mirror"]["aer_valor"])
    sigma = float(np.hypot(e_mc, filas["circuit_mirror"]["aer_error"]))
    print(f"espejo, muestreo independiente: {v_mc:.4f} ± {e_mc:.4f} ({len(muestras)} muestras, "
          f"{time.time() - t:.0f} s) | diferencia con Aer {diff:.4f} = {diff / sigma:.2f} σ")
    filas["circuit_mirror"].update({"mc_valor": v_mc, "mc_error": e_mc, "mc_muestras": len(muestras),
                                    "diferencia_sigmas": diff / sigma})

    salida = {
        "AVISO": "Simulación con el modelo inyectado (A3). Los valores exactos son solo para calibrar.",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": "FakeTorino", "layout": layout, "modelo": str(RUTA.relative_to(_SRC.parent)),
        "semilla": SEMILLA, "precision_objetivo": PRECISION, "detalle_capas": detalle,
        "resultados": filas, "segundos_totales": time.time() - t0,
    }
    ruta_res = _SRC.parent / "resultados" / "comun" / "inyeccion_FakeTorino.json"
    ruta_res.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta_res.relative_to(_SRC.parent), f"({time.time() - t0:.0f} s en total)")
