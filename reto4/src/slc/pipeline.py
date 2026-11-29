"""Pipeline SLC según INTERFAZ.md, sección 4 (contrato aprobado por el integrador, 28/11 ~13:45).

    preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict
    posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict

`**opciones` OBLIGATORIAS (el encajonado no conserva el layout y SLC necesita el observable virtual):
    layout              list[int], el de comun.preparacion.elegir_layout
    observable          SparsePauliOp VIRTUAL de 15 qubits (Z6Z7)
`**opciones` OPCIONALES de circuitos (si son None o no se pasan, no se añade ese elemento y su clave
vale None en `posprocesar`; info del integrador, 28/11):
    boxed_espejo        circuito encajonado de `circuit_mirror` (comun.preparacion.encajonar)
    boxed_espejo_corto  circuito encajonado del espejo corto (4 pasos + 4 inversos; `espejo_corto()`)
`boxed_circuit` es el encajonado de `circuit` y `observable_isa` = observable.apply_layout(layout, n).
Los tres circuitos usan el mismo `observable_isa` y el mismo `layout`: se comprueba en la caja de
medidas de cada uno (el bit clásico i mide el qubit físico layout[i]) y, si no coincide, ValueError.

`**opciones` OPCIONALES (por defecto, las del laboratorio SLC; ver slc.nucleo.OPCIONES_LAB):
    num_randomizations (128), bias_tolerance (1e-6), evolution_max_terms (1000), timeout (60),
    eigval_max_qubits (18), atol (1e-8), x_pulse_type ("rx"),
    elementos: subconjunto de ("circuit", "espejo", "espejo_corto"); por defecto, todos los que
               tengan circuito (solo para pruebas).
Los disparos por aleatorización son los del `program` (QuantumProgram(shots=...)), que debe crearse
con `noise_maps=modelo`.

Se añaden, por cada circuito, un elemento mitigado (noise_scales = −1 en TODAS las refs, con
local_scales de SLC) y otro sin mitigar (noise_scales = 0 en todas las refs).

`posprocesar`:
- `resultado_aprendizaje`: None (sin TREX), un `PauliLindbladMap` del ruido de medida, o el resultado
  de NoiseLearnerV3 (se usa `resultado[-1].to_pauli_lindblad_map()`, como el laboratorio, que asume
  que la caja de medidas es el último elemento de `unique_2q`).
- Valor principal de cada circuito: post-selección "node" + TREX (si hay mapa de medida) + γ, como la
  celda 46 del laboratorio. En "variantes" van todas las combinaciones (sin_ps/node/edge × con/sin
  TREX) y el elemento sin mitigar.
- Barras de error: ver slc.nucleo.valor_item ("error" por aleatorización y "error_executor").

Los scripts que lo usen necesitan `if __name__ == "__main__":` (SLC usa multiprocessing en Windows).
"""

import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import Pauli, SparsePauliOp  # noqa: E402
from qiskit_addon_utils.noise_management.post_selection import (  # noqa: E402
    PostSelectionSummary,
    PostSelector,
)
from samplomatic.utils import find_unique_box_instructions  # noqa: E402

from problema import NUM_QUBITS, RX_ANGLE, construct_ising_circuit  # noqa: E402
from slc.nucleo import OPCIONES_LAB, agregar_item, construir_template, preparar_slc, valor_item  # noqa: E402

NOMBRES = ("circuit", "espejo", "espejo_corto")
PASOS_ESPEJO_CORTO = 4  # decisión del vigilante (REVISAR.md, 28/11 ~13:45)


def espejo_corto(pasos: int = PASOS_ESPEJO_CORTO) -> QuantumCircuit:
    """`pasos` pasos de Trotter hacia delante + su inverso (misma construcción que circuit_mirror)."""
    adelante = construct_ising_circuit(NUM_QUBITS, pasos, RX_ANGLE)
    qc = QuantumCircuit(NUM_QUBITS)
    qc.compose(adelante, inplace=True)
    qc.barrier()
    qc.compose(adelante.inverse(), inplace=True)
    return qc


# --- serialización a JSON de lo que necesita posprocesar -------------------------------------

def _spo_a_json(op):
    if op is None:
        return None
    return [[lab, [float(c.real), float(c.imag)]] for lab, c in op.to_list()]


def _spo_de_json(d):
    if d is None:
        return None
    return SparsePauliOp.from_list([(lab, complex(re, im)) for lab, (re, im) in d])


def _reverser_a_json(rev):
    return {str(p): [_spo_a_json(o) for o in obs] for p, obs in rev.items()}


def _reverser_de_json(d):
    return {Pauli(p): [_spo_de_json(o) for o in obs] for p, obs in d.items()}


def _resumen_ps_a_json(ps: PostSelector):
    s = ps.summary
    return {"primary_cregs": sorted(s.primary_cregs),
            "measure_map": {str(k): [v[0], int(v[1])] for k, v in s.measure_map.items()},
            "edges": sorted(sorted(int(q) for q in e) for e in s.edges),
            "post_selection_suffix": s.post_selection_suffix}


def _resumen_ps_de_json(d) -> PostSelector:
    return PostSelector(PostSelectionSummary(
        set(d["primary_cregs"]), {int(k): (v[0], int(v[1])) for k, v in d["measure_map"].items()},
        {frozenset(e) for e in d["edges"]}, post_selection_suffix=d["post_selection_suffix"]))


def _comprobar_layout(nombre, boxed, layout):
    """El bit clásico i debe medir el qubit físico layout[i] (measure_active mide en orden virtual)."""
    caja = boxed.data[-1]
    if caja.operation.name != "box":
        raise ValueError(f"{nombre}: la última instrucción no es la caja de medidas")
    body = caja.operation.body
    medido = {}
    for x in body.data:
        if x.operation.name == "measure":
            fis = boxed.find_bit(caja.qubits[body.find_bit(x.qubits[0]).index]).index
            clbit = boxed.find_bit(caja.clbits[body.find_bit(x.clbits[0]).index]).index
            medido[clbit] = fis
    real = [medido.get(i) for i in range(len(layout))]
    if real != list(layout) or len(medido) != len(layout):
        raise ValueError(f"{nombre}: la disposición final {real} no coincide con layout {list(layout)}. "
                         "Todos los circuitos deben transpilarse con el mismo layout (PREGUNTAR).")


# --- contrato ---------------------------------------------------------------------------------

def preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict:
    """Añade al QuantumProgram los elementos SLC (mitigado y sin mitigar) de circuit, espejo y espejo
    corto, y devuelve metadatos JSON-serializables (ver la docstring del módulo)."""
    faltan = [k for k in ("layout", "observable") if opciones.get(k) is None]
    if faltan:
        raise ValueError(f"preparar_items: faltan opciones obligatorias {faltan} (INTERFAZ.md §4)")
    layout = [int(q) for q in opciones["layout"]]
    observable = opciones["observable"]
    esperado = observable.apply_layout(layout, num_qubits=boxed_circuit.num_qubits)
    if not esperado.equiv(observable_isa):
        raise ValueError("observable_isa no coincide con observable.apply_layout(layout)")
    o = {**OPCIONES_LAB, **{k: v for k, v in opciones.items() if k in OPCIONES_LAB}}
    o["shots_per_randomization"] = program.shots
    cajas = {"circuit": boxed_circuit, "espejo": opciones.get("boxed_espejo"),
             "espejo_corto": opciones.get("boxed_espejo_corto")}
    elementos = tuple(opciones.get("elementos", NOMBRES))
    elementos = tuple(n for n in elementos if cajas[n] is not None)

    meta = {"estrategia": "SLC", "layout": layout, "opciones": o, "circuitos": {}}
    for nombre in elementos:
        boxed = cajas[nombre]
        _comprobar_layout(nombre, boxed, layout)
        unique_2q = find_unique_box_instructions(boxed, normalize_annotations=None, undress_boxes=True)
        refs = {a.ref for u in unique_2q for a in u.operation.annotations if type(a).__name__ == "InjectNoise"}
        if refs != set(modelo):
            raise ValueError(f"{nombre}: refs de las capas {sorted(refs)} ≠ refs del modelo {sorted(modelo)}")
        prep = preparar_slc(boxed, unique_2q, observable, layout, modelo, backend, o)
        # Prueba de inyección (29/11 ~08:35): mitigar con el modelo escalado por s. Las tasas efectivas son
        # s·local_scales·λ, así que γ(s) = Π exp(2 s Σ λ ℓ) = γ(1)^s (gamma_from_noisy_boxes, mismo cálculo).
        escala_modelo = float(opciones.get("escala_modelo", 1.0))
        if escala_modelo != 1.0:
            prep = {**prep, "gamma": prep["gamma"] ** escala_modelo}
        template, samplex = construir_template(boxed, backend, o["x_pulse_type"])
        i_mit = agregar_item(program, template, samplex, prep, True, o["num_randomizations"], escala_modelo)
        # incluir_sin_mitigar=False (modo lote v2, integrador 28/11 17:45): no se añade el elemento
        # sin mitigar, para dedicar todo el presupuesto a los mitigados.
        i_sin = (agregar_item(program, template, samplex, prep, False, o["num_randomizations"])
                 if opciones.get("incluir_sin_mitigar", True) else None)
        ps = PostSelector.from_circuit(circuit=template, coupling_map=backend.coupling_map)
        meta["circuitos"][nombre] = {
            "indice_mitigado": i_mit, "indice_sin_mitigar": i_sin,
            "gamma": prep["gamma"], "gamma_pec_completo": prep["gamma_pec"],
            "sesgo_acotado": prep["sesgo"], "coste_muestreo": prep["coste"],
            "reverser_meas": _reverser_a_json(prep["reverser_meas"]),
            "reverser_canon": _reverser_a_json(prep["reverser_canon"]),
            "post_selector": _resumen_ps_a_json(ps),
            "num_capas_unicas_cz": len(refs),
            "escala_modelo": escala_modelo,
        }
    return meta


def _mapa_medida(resultado_aprendizaje):
    if resultado_aprendizaje is None:
        return None
    if hasattr(resultado_aprendizaje, "rates"):  # ya es un PauliLindbladMap
        return resultado_aprendizaje
    return resultado_aprendizaje[-1].to_pauli_lindblad_map()


def posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict:
    mapa = _mapa_medida(resultado_aprendizaje)
    salida = {n: None for n in NOMBRES}  # los elementos que no se añadieron valen None
    salida |= {"variantes": {}, "con_trex": mapa is not None}
    for nombre, m in metadatos["circuitos"].items():
        prep = {"gamma": m["gamma"], "reverser_meas": _reverser_de_json(m["reverser_meas"]),
                "reverser_canon": _reverser_de_json(m["reverser_canon"])}
        ps = _resumen_ps_de_json(m["post_selector"])
        dm = resultado_programa[m["indice_mitigado"]]
        ds = (resultado_programa[m["indice_sin_mitigar"]]
              if m.get("indice_sin_mitigar") is not None else None)
        var = {}
        for est in (None, "node", "edge"):
            for trex in ((False, True) if mapa is not None else (False,)):
                clave = f"{est or 'sin_ps'}_{'trex' if trex else 'sin_trex'}"
                var[clave] = valor_item(dm, prep, True, ps if est else None, est, mapa if trex else None)
        if ds is not None:
            var["sin_mitigar"] = valor_item(ds, prep, False)
        principal = var["node_trex"] if mapa is not None else var["node_sin_trex"]
        salida[nombre] = {**principal, "variante": "node_trex" if mapa is not None else "node_sin_trex",
                          "gamma": m["gamma"]}
        salida["variantes"][nombre] = var
    return salida
