"""Smoke test: one Bell circuit, 200 shots, on the least busy real IBM backend.
Uses a few seconds of Open Plan QPU time."""
from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

service = QiskitRuntimeService()
backend = service.least_busy(operational=True, simulator=False)
print("Backend:", backend.name)

qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()

isa = generate_preset_pass_manager(optimization_level=1, backend=backend).run(qc)
job = SamplerV2(mode=backend).run([isa], shots=200)
print("Job ID:", job.job_id(), "- waiting for the queue...")
print("Counts:", job.result()[0].data.meas.get_counts())
