"""B2 · PNA en pequeño, sin depender de A (agente B).

1) Reproduce el quickstart oficial de qiskit-addon-pna (docs/guides/quickstart.ipynb del repo
   Qiskit/qiskit-pna): Ising 10 qubits, 3 pasos, rzz, ruido PauliLindbladError aleatorio
   (noise_scale=2e-3, semilla 1234+j) antes de cada puerta de 2 qubits. Valores publicados:
   ideal 0.8073, ruidoso 0.6431, PNA 0.8071.
2) Lo mismo con NUESTRO circuito (construct_ising_circuit de problema.py: rx(pi/4), sdg+cz),
   reducido a 6 qubits y 2 pasos, con un modelo sintético propio (misma receta del quickstart),
   guardado en resultados/pna/. Observable Z_{mid-1} Z_mid con mid = n//2 (misma regla que
   problema.py). También el espejo (ideal 1).

Exacto con Statevector (solo calibración). Ruidoso y mitigado con EstimatorV2 de Aer en
density_matrix y precisión 0 (sin ruido de disparo), como el quickstart.
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import Operator, SparsePauliOp, Statevector, pauli_basis  # noqa: E402
from qiskit_aer.noise import PauliLindbladError  # noqa: E402
from qiskit_aer.primitives import EstimatorV2  # noqa: E402

from problema import RX_ANGLE, construct_ising_circuit  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
DIR_RES = RAIZ / "resultados" / "pna"

# Parámetros del quickstart oficial (copiados tal cual).
NOISE_SCALE = 2e-3
SEMILLA_BASE = 1234
PNA_KW = dict(max_err_terms=100_000, max_obs_terms=100_000, atol=1e-5, num_processes=4)

TWO_QUBIT_PAULIS = SparsePauliOp([p for p in pauli_basis(2) if np.sum(p.x + p.z)]).paulis


def random_pauli_lindblad_noise(generators, seed, noise_scale=NOISE_SCALE):
    """Igual que el quickstart."""
    rates = np.random.default_rng(seed).random(len(generators)) * noise_scale
    return PauliLindbladError(generators, rates)


# ---------------------------------------------------------------- 1) quickstart
def ising_quickstart(num_qubits, layers, edge_noise=None, *, num_steps=3,
                     rx_angle=np.pi / 8, rzz_angle=-np.pi / 2):
    qc = QuantumCircuit(num_qubits)
    for _ in range(num_steps):
        qc.rx(rx_angle, range(num_qubits))
        for layer in layers:
            for edge in layer:
                if edge_noise is not None:
                    qc.append(edge_noise[edge], edge)
                qc.rzz(rzz_angle, *edge)
    return qc


# ---------------------------------------------------------------- 2) nuestro circuito
def aristas_nuestras(num_qubits):
    """Aristas en el orden de construct_ising_circuit (first_qubit = 1, luego 2)."""
    return [(idx - 1, idx) for fq in (1, 2) for idx in range(fq, num_qubits, 2)]


def ising_nuestro(num_qubits, num_steps, rx_angle, edge_noise=None):
    """Copia de construct_ising_circuit con ruido opcional justo antes de cada CZ."""
    qc = QuantumCircuit(num_qubits)
    for _ in range(num_steps):
        qc.rx(rx_angle, range(num_qubits))
        for first_qubit in (1, 2):
            for idx in range(first_qubit, num_qubits, 2):
                qc.sdg([idx - 1, idx])
                if edge_noise is not None:
                    qc.append(edge_noise[(idx - 1, idx)], [idx - 1, idx])
                qc.cz(idx - 1, idx)
    return qc


def espejo_ruidoso(num_qubits, num_steps, rx_angle, edge_noise):
    """U·U^† con ruido antes de cada CZ en ambas mitades (el inverso de cz es cz)."""
    adelante = ising_nuestro(num_qubits, num_steps, rx_angle, edge_noise)
    sin_ruido = ising_nuestro(num_qubits, num_steps, rx_angle)
    inv = sin_ruido.inverse()
    qc = adelante.copy()
    for inst in inv.data:
        if inst.operation.name == "cz":
            e = tuple(inv.find_bit(q).index for q in inst.qubits)
            qc.append(edge_noise[e], list(e))
        qc.append(inst.operation, [qc.qubits[inv.find_bit(q).index] for q in inst.qubits])
    return qc


def evaluar(estimator, pubs):
    return [float(r.data.evs) for r in estimator.run(pubs).result()]


def main():
    from qiskit_addon_pna import generate_noise_mitigating_observable

    DIR_RES.mkdir(parents=True, exist_ok=True)
    estimator = EstimatorV2(
        options={"backend_options": {"method": "density_matrix"}, "default_precision": 0.0}
    )
    salida = {"fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
              "cpu_count": os.cpu_count(), "pna_kw": PNA_KW, "noise_scale": NOISE_SCALE}

    # ---- 1) quickstart
    n = 10
    layers = [[(i, i + 1) for i in range(0, n - 1, 2)], [(i, i + 1) for i in range(1, n - 1, 2)]]
    edges = [e for layer in layers for e in layer]
    edge_noise = {e: random_pauli_lindblad_noise(TWO_QUBIT_PAULIS, seed=SEMILLA_BASE + j)
                  for j, e in enumerate(edges)}
    noisy = ising_quickstart(n, layers, edge_noise)
    obs = SparsePauliOp.from_sparse_list([("ZZZZ", [3, 4, 5, 6], 1.0)], num_qubits=n)
    t0 = time.perf_counter()
    mit = generate_noise_mitigating_observable(noisy, obs, **PNA_KW)
    t_pna = time.perf_counter() - t0
    ideal, ruid, mitig = evaluar(estimator, [(ising_quickstart(n, layers), obs), (noisy, obs),
                                             (noisy, mit)])
    print(f"\n[quickstart] términos={len(mit)} ideal={ideal:.4f} ruidoso={ruid:.4f} "
          f"PNA={mitig:.4f} t_PNA={t_pna:.1f}s (publicado: 207, 0.8073, 0.6431, 0.8071)")
    salida["quickstart"] = dict(terminos=len(mit), ideal=ideal, ruidoso=ruid, pna=mitig,
                                t_pna_s=t_pna, publicado=dict(terminos=207, ideal=0.8073,
                                                              ruidoso=0.6431, pna=0.8071))

    # ---- 2) nuestro circuito, 6 qubits, 2 pasos
    n, pasos = 6, 2
    mid = n // 2
    obs = SparsePauliOp.from_sparse_list([("ZZ", [mid - 1, mid], 1.0)], num_qubits=n)

    # Comprobación: sin ruido, mi copia es exactamente construct_ising_circuit.
    assert Operator(ising_nuestro(n, pasos, RX_ANGLE)).equiv(
        Operator(construct_ising_circuit(n, pasos, RX_ANGLE)))

    edges = aristas_nuestras(n)
    edge_noise = {e: random_pauli_lindblad_noise(TWO_QUBIT_PAULIS, seed=SEMILLA_BASE + j)
                  for j, e in enumerate(edges)}
    modelo = {"receta": "quickstart PNA: tasas = U[0,1)*2e-3 por generador, semilla 1234+j "
                        "por arista j; los 15 Paulis de 2 qubits; ruido justo antes de cada CZ",
              "num_qubits": n, "pasos": pasos, "rx_angle": RX_ANGLE,
              "capas": [{"arista": list(e), "generadores": TWO_QUBIT_PAULIS.to_labels(),
                         "tasas": [float(x) for x in edge_noise[e].rates]} for e in edges]}
    (DIR_RES / "modelo_sintetico_b2.json").write_text(json.dumps(modelo, indent=2),
                                                       encoding="utf-8")

    res_nuestro = {}
    for nombre, noisy, ideal_circ in (
        ("circuit", ising_nuestro(n, pasos, RX_ANGLE, edge_noise),
         construct_ising_circuit(n, pasos, RX_ANGLE)),
        ("espejo", espejo_ruidoso(n, pasos, RX_ANGLE, edge_noise), None),
    ):
        exacto = (1.0 if ideal_circ is None
                  else float(Statevector(ideal_circ).expectation_value(obs).real))
        t0 = time.perf_counter()
        mit = generate_noise_mitigating_observable(noisy, obs, **PNA_KW)
        t_pna = time.perf_counter() - t0
        ruid, mitig = evaluar(estimator, [(noisy, obs), (noisy, mit)])
        print(f"\n[{nombre} n={n} pasos={pasos}] términos={len(mit)} exacto={exacto:.5f} "
              f"ruidoso={ruid:.5f} PNA={mitig:.5f} |err| sin={abs(ruid - exacto):.5f} "
              f"PNA={abs(mitig - exacto):.5f} t_PNA={t_pna:.1f}s "
              f"norma1(obs_mit)={np.abs(mit.coeffs).sum():.4f}")
        res_nuestro[nombre] = dict(terminos=len(mit), exacto=exacto, ruidoso=ruid, pna=mitig,
                                   err_sin=abs(ruid - exacto), err_pna=abs(mitig - exacto),
                                   t_pna_s=t_pna, norma1=float(np.abs(mit.coeffs).sum()))
    salida["nuestro_6q_2pasos"] = res_nuestro

    ruta = DIR_RES / "b2_pna_pequeno.json"
    ruta.write_text(json.dumps(salida, indent=2), encoding="utf-8")
    print(f"\nGuardado en {ruta}")


if __name__ == "__main__":
    main()
