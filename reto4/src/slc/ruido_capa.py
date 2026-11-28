"""Ejecución local de un QuantumProgram con ruido de Pauli-Lindblad de CAPA COMPLETA (A7, opción b).

Por qué: el modelo aprendido en la QPU (NoiseLearnerV3) tiene términos de 2 qubits en aristas que no
llevan CZ en esa capa (diafonía). `slc.nucleo.simulador_con_modelo` pone el error sobre cada CZ y no
puede representarlos (decisión del vigilante, REVISAR.md 28/11 18:23: opción b).

Cómo: es una copia de la rama `SamplexItem` de
`qiskit_ibm_runtime.fake_provider.executor.run_quantum_program.run_quantum_program` (lo que hace el
Executor local), con una sola diferencia: el `InsertNoisePass` de qiskit-ibm-runtime busca barreras
`<pos><idx>@tag=<ref>`, pero nuestras cajas (anotación `InjectNoise`, sin `Tag`) dejan barreras
`<pos><idx>@inject_noise=<ref>`. Aquí se usa ese mismo pase con el patrón cambiado. La posición es la
del Executor local para cajas con dressing "left": la barrera "R", es decir, justo después de las CZ.
El error se aplica sobre los 14 qubits de la caja, con la convención de índices locales del pase
(qubit local k = k-ésimo qubit físico de la caja en orden creciente), la misma que usa
`comun.modelo_ruido_io`.
"""

import pathlib
import re
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit.primitives.containers.bindings_array import BindingsArray  # noqa: E402
from qiskit.primitives.containers.sampler_pub import SamplerPub  # noqa: E402
from qiskit.transpiler import PassManager  # noqa: E402
from qiskit_aer import AerSimulator  # noqa: E402
from qiskit_aer.primitives import SamplerV2 as AerSamplerV2  # noqa: E402
from qiskit_ibm_runtime.fake_provider.executor.broadcast_sample import broadcast_sample  # noqa: E402
from qiskit_ibm_runtime.fake_provider.executor.insert_noise_pass import InsertNoisePass  # noqa: E402
from qiskit_ibm_runtime.fake_provider.executor.run_quantum_program import _round_to_clifford  # noqa: E402
from qiskit_ibm_runtime.results import QuantumProgramItemResult, QuantumProgramResult  # noqa: E402
from samplomatic.quantum_program import SamplexItem  # noqa: E402


class InsertarRuidoInjectNoise(InsertNoisePass):
    """InsertNoisePass con barreras `<pos><idx>@inject_noise=<ref>`."""

    def __init__(self, noise_dict, noise_pos=None):
        super().__init__(noise_dict=noise_dict, noise_pos=noise_pos, warn_absent=True)
        self._pattern = re.compile(r"^(?P<pos>[A-Za-z])(?P<idx>\d+)@inject_noise=(?P<tag>[^@]+)$")


def circuito_con_ruido(circuito, modelo):
    """Plantilla con un PauliLindbladError tras la barrera R de cada caja con InjectNoise."""
    return PassManager([InsertarRuidoInjectNoise(dict(modelo), {ref: "R" for ref in modelo})]).run(circuito)


def ejecutar(program, modelo, semilla, angle_decimals=5):
    """Como Executor(mode=sim).run(program).result(), pero con el ruido de capa completa `modelo`
    (dict ref -> PauliLindbladMap local) y AerSimulator MPS sin truncamiento ni otro ruido."""
    sim = AerSimulator(method="matrix_product_state", seed_simulator=semilla,
                       matrix_product_state_max_bond_dimension=None,
                       matrix_product_state_truncation_threshold=1e-16)
    sim.set_max_qubits(10000)
    aer_sampler = AerSamplerV2.from_backend(sim, seed=semilla)
    rng = np.random.default_rng(semilla)
    resultados, n_errores = [], []
    for item in program.items:
        if not isinstance(item, SamplexItem):
            raise TypeError("Solo se admiten elementos samplex")
        circuito = circuito_con_ruido(item.circuit, modelo)
        n_errores.append(sum(1 for x in circuito.data if x.operation.name == "quantum_channel"))
        datos = broadcast_sample(item.samplex, item.samplex_arguments, item.shape, rng)
        ba = BindingsArray({tuple(item.circuit.parameters): datos.pop("parameter_values")})
        for k, v in ba._data.items():
            ba._data[k] = _round_to_clifford(v, angle_decimals)
        res = aer_sampler.run([SamplerPub(circuit=circuito, parameter_values=ba, shots=program.shots)]).result()
        bits = {k: b.to_bool_array(order="little") for k, b in dict(res[0].data).items()}
        resultados.append(QuantumProgramItemResult(result={**datos, **bits}, metadata=res[0].metadata))
    salida = QuantumProgramResult(data=resultados, metadata=None, passthrough_data=program.passthrough_data)
    salida._semantic_role = program._semantic_role
    return salida, n_errores
