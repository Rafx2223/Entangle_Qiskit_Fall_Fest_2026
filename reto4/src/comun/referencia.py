"""Valores exactos de <Z6Z7> con Statevector (SOLO PARA CALIBRAR, regla 3 de CLAUDE.md).

Nunca se envían ni se presentan como resultado: sirven para medir el error de las estrategias en
el simulador. Se guardan en resultados/comun/referencia_local.json.

Uso:  .venv\\Scripts\\python.exe src\\comun\\referencia.py
Como módulo:  from comun.referencia import cargar_referencia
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

from qiskit.quantum_info import Statevector  # noqa: E402

from problema import NUM_QUBITS, NUM_TROTTER_STEPS, RX_ANGLE, build_problem  # noqa: E402

RUTA = _SRC.parent / "resultados" / "comun" / "referencia_local.json"


def calcular_referencia() -> dict:
    circuit, circuit_mirror, observable = build_problem()
    return {
        "circuit": float(Statevector(circuit).expectation_value(observable).real),
        "circuit_mirror": float(Statevector(circuit_mirror).expectation_value(observable).real),
    }


def cargar_referencia() -> dict:
    return json.loads(RUTA.read_text(encoding="utf-8"))["exacto"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = time.time()
    exacto = calcular_referencia()
    datos = {
        "AVISO": "SOLO PARA CALIBRAR EN SIMULADOR (regla 3 de CLAUDE.md). NO ES UN RESULTADO "
                 "NI SE ENVÍA.",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "metodo": "qiskit.quantum_info.Statevector, sin ruido",
        "parametros": {"num_qubits": NUM_QUBITS, "num_trotter_steps": NUM_TROTTER_STEPS,
                       "rx_angle": RX_ANGLE, "observable": "Z6Z7"},
        "exacto": exacto,
    }
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    RUTA.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"espejo exacto = {exacto['circuit_mirror']:.6f} (debe ser 1)")
    print(f"guardado en {RUTA.relative_to(_SRC.parent)} ({time.time() - t:.1f} s)")
    assert abs(exacto["circuit_mirror"] - 1.0) < 1e-9
