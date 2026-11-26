"""Save your IBM Quantum API key on this Mac (run once).

Run in the VS Code terminal:   python setup_ibm.py
Paste the key when asked; nothing is shown while you paste (that's normal).
The key is stored in ~/.qiskit/qiskit-ibm.json, never in this project.
"""
from getpass import getpass

from qiskit_ibm_runtime import QiskitRuntimeService

token = getpass("Paste your IBM Quantum API key and press Enter: ").strip()
QiskitRuntimeService.save_account(
    channel="ibm_quantum_platform",
    token=token,
    set_as_default=True,
    overwrite=True,
)
service = QiskitRuntimeService()
print("Saved. Instances visible:", [i["name"] for i in service.instances()])
print("Backends available:", [b.name for b in service.backends(simulator=False)])
