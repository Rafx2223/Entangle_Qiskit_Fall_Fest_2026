"""Preparación común: layout, transpilado, encajonado y observable ISA (INTERFAZ.md, sección 2).

Receta del laboratorio SLC (material/SLC_magnetization_partner_lab.ipynb, celdas 11 y 13):
- el nivel 3 del transpilador solo elige la cadena de qubits físicos;
- el transpilado de verdad usa ese layout fijo con nivel 0, para no romper las capas (sdg, cz);
- el encajonado usa siempre los mismos ajustes, para que todos los agentes tengan las mismas cajas.

Uso como módulo (desde un script en src/):  from comun.preparacion import ...
Prueba directa:  .venv\\Scripts\\python.exe src\\comun\\preparacion.py
"""

import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import SparsePauliOp  # noqa: E402
from qiskit.transpiler import generate_preset_pass_manager  # noqa: E402
from samplomatic.transpiler import generate_boxing_pass_manager  # noqa: E402
from samplomatic.utils import find_unique_box_instructions  # noqa: E402

# Ajustes de encajonado fijados en INTERFAZ.md (no cambiar sin que lo decida una persona).
AJUSTES_ENCAJONADO = dict(
    twirling_strategy="active",
    inject_noise_strategy="individual_modification",
    inject_noise_site="after",
    inject_noise_targets="gates",
    measure_annotations="all",
)


def _con_medidas(circuito: QuantumCircuit) -> QuantumCircuit:
    """Copia del circuito con `measure_active()` (el original no se toca)."""
    copia = circuito.copy()
    copia.measure_active()
    return copia


def elegir_layout(backend, circuito: QuantumCircuit) -> list[int]:
    """Cadena de qubits físicos elegida por el transpilador con optimization_level=3.

    Como en el laboratorio SLC, se transpila la copia con medidas y se lee
    `layout.final_index_layout()`. Devuelve un qubit físico por qubit virtual.
    """
    pm = generate_preset_pass_manager(backend=backend, optimization_level=3)
    layout = pm.run(_con_medidas(circuito)).layout.final_index_layout()
    return [int(q) for q in layout]


def transpilar(circuito: QuantumCircuit, backend, layout: list[int]) -> QuantumCircuit:
    """`measure_active()` sobre una copia y transpilado con layout fijo y optimization_level=0."""
    pm = generate_preset_pass_manager(
        backend=backend, initial_layout=list(layout), optimization_level=0
    )
    isa = pm.run(_con_medidas(circuito))
    final = [int(q) for q in isa.layout.final_index_layout()]
    if final != list(layout):
        raise RuntimeError(f"El transpilado cambió el layout: {list(layout)} -> {final}")
    return isa


def encajonar(circuito_isa: QuantumCircuit):
    """Encajona con AJUSTES_ENCAJONADO. Devuelve (boxed_circuit, unique_2q)."""
    boxed = generate_boxing_pass_manager(**AJUSTES_ENCAJONADO).run(circuito_isa)
    unique_2q = find_unique_box_instructions(boxed, normalize_annotations=None, undress_boxes=True)
    return boxed, unique_2q


def qubits_por_ref(boxed_circuit: QuantumCircuit, unique_2q) -> dict[str, list[int]]:
    """Para cada capa única con anotación InjectNoise: ref -> qubits físicos ORDENADOS.

    Comprobado (28/11, FakeTorino): los índices locales de los modelos de SLC
    (`generate_noise_model_paulis`) son la posición en esta lista ordenada (117/117 términos de
    peso 2 caen en aristas reales; con el orden interno de la caja, solo 18/117). Las cajas sin
    InjectNoise (la de medidas) no aparecen.
    """
    salida = {}
    for inst in unique_2q:
        refs = [a.ref for a in inst.operation.annotations if type(a).__name__ == "InjectNoise"]
        if refs:
            salida[refs[0]] = sorted(boxed_circuit.find_bit(q).index for q in inst.qubits)
    return salida


def observable_isa(observable: SparsePauliOp, layout: list[int], num_qubits_backend: int) -> SparsePauliOp:
    """Lleva el observable virtual a los qubits físicos del layout."""
    return observable.apply_layout(list(layout), num_qubits=num_qubits_backend)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    from qiskit_ibm_runtime.fake_provider import FakeTorino

    from problema import build_problem

    circuit, circuit_mirror, observable = build_problem()
    backend = FakeTorino()
    layout = elegir_layout(backend, circuit)
    print("layout:", layout)
    for nombre, qc in (("circuit", circuit), ("circuit_mirror", circuit_mirror)):
        isa = transpilar(qc, backend, layout)
        boxed, unique_2q = encajonar(isa)
        n_cajas = sum(1 for inst in boxed.data if inst.operation.name == "box")
        print(f"{nombre}: cajas {n_cajas}, capas únicas {len(unique_2q)}, "
              f"qubits por capa {[len(u.qubits) for u in unique_2q]}")
    print("obs ISA:", observable_isa(observable, layout, backend.num_qubits))
