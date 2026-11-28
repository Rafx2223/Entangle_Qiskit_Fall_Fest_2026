"""Guardia: impide usar hardware real de IBM y el grader desde los scripts del agente.

Todo script del agente debe empezar con `import guardia_qpu  # noqa: F401`.
Solo la persona del equipo puede desactivarla, poniendo la variable de entorno
QPU_PERMITIDO=si antes de lanzar a mano el script final de QPU.

Bloquea la clase del servicio en su origen (qiskit_ibm_runtime.qiskit_runtime_service), así que
también quedan bloqueados todos sus alias: `QiskitRuntimeService`, `IBMQuantumComputeService`
(nuevo en qiskit-ibm-runtime 0.49) y cualquier import directo del submódulo.

Ojo: esto es una red de seguridad, no un sandbox. La protección de verdad es no tener la cuenta
de IBM guardada en el PC mientras trabaja el agente.
"""

import os

_MENSAJE = (
    "Bloqueado por guardia_qpu: el agente solo puede usar simuladores. "
    "Usa backends falsos (qiskit_ibm_runtime.fake_provider) y AerSimulator."
)

if os.environ.get("QPU_PERMITIDO", "").lower() != "si":
    import qiskit_ibm_runtime
    from qiskit_ibm_runtime import qiskit_runtime_service as _qrs

    def _bloqueado(*args, **kwargs):
        raise RuntimeError(_MENSAJE)

    # 1) La clase original: bloquea cualquier alias o import que apunte a ella.
    _qrs.QiskitRuntimeService.__init__ = _bloqueado

    # 2) Los nombres públicos, por si alguna versión los define como clases distintas.
    class _Bloqueado:
        def __init__(self, *args, **kwargs):
            raise RuntimeError(_MENSAJE)

    for _nombre in ("QiskitRuntimeService", "IBMQuantumComputeService"):
        if hasattr(qiskit_ibm_runtime, _nombre):
            _cls = getattr(qiskit_ibm_runtime, _nombre)
            if _cls is not _qrs.QiskitRuntimeService:
                setattr(qiskit_ibm_runtime, _nombre, _Bloqueado)

    try:
        import qc_grader.challenges.fallfest_2026.noise_buster as _nb

        def _check_result_bloqueado(*args, **kwargs):
            raise RuntimeError("Bloqueado por guardia_qpu: check_result solo lo llama la persona.")

        _nb.check_result = _check_result_bloqueado
    except Exception:  # el módulo del grader puede no importarse sin conexión
        pass
