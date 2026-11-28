"""Definición fija del problema Noise Busters (copiada de material/noise_busters.ipynb).

NO MODIFICAR: el grader espera exactamente estos circuitos y este observable.
"""

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp

NUM_QUBITS = 15
NUM_TROTTER_STEPS = 8
RX_ANGLE = np.pi / 4


def construct_ising_circuit(num_qubits, num_trotter_steps, rx_angle, barrier=False):
    """Evolución Trotterizada del Ising 1D con campo transversal en una línea."""
    qc = QuantumCircuit(num_qubits)
    for _ in range(num_trotter_steps):
        qc.rx(rx_angle, range(num_qubits))
        if barrier:
            qc.barrier()
        for first_qubit in (1, 2):
            for idx in range(first_qubit, num_qubits, 2):
                qc.sdg([idx - 1, idx])
                qc.cz(idx - 1, idx)
        if barrier:
            qc.barrier()
    return qc


def build_problem():
    """Devuelve (circuit, circuit_mirror, observable) tal como los define el reto."""
    circuit = construct_ising_circuit(NUM_QUBITS, NUM_TROTTER_STEPS, RX_ANGLE)

    circuit_mirror = QuantumCircuit(NUM_QUBITS)
    circuit_mirror.compose(circuit, inplace=True)
    circuit_mirror.barrier()
    circuit_mirror.compose(circuit.inverse(), inplace=True)

    mid = NUM_QUBITS // 2  # = 7
    observable = SparsePauliOp.from_sparse_list(
        [("ZZ", [mid - 1, mid], 1.0)], num_qubits=NUM_QUBITS
    )
    return circuit, circuit_mirror, observable
