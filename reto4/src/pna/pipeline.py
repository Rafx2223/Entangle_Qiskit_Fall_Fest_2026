"""Pipeline PNA según INTERFAZ.md, sección 4 (contrato v2).

    preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict
    posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict

`**opciones` OBLIGATORIAS: `layout` (list[int]) y `observable` (Z6Z7 virtual). Si faltan, ValueError.
`**opciones` OPCIONALES de circuitos: `boxed_espejo`, `boxed_espejo_corto` (None -> no se añade y su
clave vale None en `posprocesar`).
`**opciones` OPCIONALES de PNA (valores decididos por el vigilante, REVISAR.md 28/11 15:18):
    max_err_terms (1000), max_obs_terms (1000), num_processes (4),
    num_randomizations (2048): aleatorizaciones del elemento mitigado (base Z),
    num_randomizations_sin_mitigar (512): las del elemento sin mitigar (Z),
    x_pulse_type ("rx"), elementos (solo para pruebas).
Los disparos por aleatorización son los del `program` (QuantumProgram(shots=...)).

Qué hace PNA aquí:
- Õ = generate_noise_mitigating_observable(boxed, observable_isa, modelo, inject_noise_before=False)
  (`encajonar` usa inject_noise_site="after" y el ruido real va después de cada CZ).
- Se miden en la base Z TODOS los términos de Õ diagonales en Z (salen de los mismos disparos). Los
  términos con X/Y no se miden (decisión del vigilante: solo si los del top 10 pesan > 5 % de ‖Õ‖₁;
  si pasa, `preparar_items` lanza un error para preguntar, no lo resuelve solo).
- Cada circuito lleva DOS elementos (contrato v2): mitigado (Õ_Z, base Z) y sin mitigar (Z6Z7, base
  Z). Ambos con noise_scales = 0 en TODAS las refs (PNA no inyecta ni quita ruido en el hardware).

`posprocesar` reutiliza `slc.nucleo.valor_item` (barra por aleatorización) con γ = 1; variantes con y
sin post-selección y TREX como en SLC. Valor principal: "node" + TREX si hay mapa de medida.
Los scripts que lo usen necesitan `if __name__ == "__main__":` (PNA usa multiprocessing).
"""

import pathlib
import sys
import time

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit.quantum_info import Pauli, SparsePauliOp  # noqa: E402
from qiskit_addon_pna import generate_noise_mitigating_observable  # noqa: E402
from qiskit_addon_utils.exp_vals.measurement_bases import get_measurement_bases  # noqa: E402
from qiskit_addon_utils.exp_vals.observable_mappings import map_observable_virtual_to_canonical  # noqa: E402
from qiskit_addon_utils.noise_management.post_selection import PostSelector  # noqa: E402
from samplomatic.utils import find_unique_box_instructions  # noqa: E402

from slc.nucleo import _claves, construir_template, valor_item  # noqa: E402
from slc.pipeline import (  # noqa: E402
    _comprobar_layout,
    _mapa_medida,
    _resumen_ps_a_json,
    _resumen_ps_de_json,
    _reverser_a_json,
    _reverser_de_json,
    _spo_a_json,
)

NOMBRES = ("circuit", "espejo", "espejo_corto")
OPCIONES_PNA = dict(max_err_terms=1000, max_obs_terms=1000, num_processes=4,
                    num_randomizations=2048, num_randomizations_sin_mitigar=512, x_pulse_type="rx")
UMBRAL_XY_TOP10 = 0.05  # decisión del vigilante (REVISAR.md 28/11 15:18)
# 28/11 16:50, QPU real (ibm_fez, aprendizaje dc5fdluq4uuc73aa7ae0): los términos con X/Y del top 10
# pesan 7,0 % en circuit y 10,9 % en el espejo corto. Con solo la base Z, PNA quedaría sesgado y el
# espejo corto no serviría para validarlo: el integrador decide lanzar solo SLC (PNA fuera del trabajo 2).


def _a_virtual(op_fisico: SparsePauliOp, layout) -> SparsePauliOp:
    """Restringe un operador físico (n del backend) a los qubits del layout, en orden virtual."""
    layout = list(layout)
    fuera = np.ones(op_fisico.num_qubits, dtype=bool)
    fuera[layout] = False
    if np.any((op_fisico.paulis.x | op_fisico.paulis.z)[:, fuera]):
        raise ValueError("Õ tiene términos fuera de los qubits del layout")
    z = op_fisico.paulis.z[:, layout]
    x = op_fisico.paulis.x[:, layout]
    return SparsePauliOp([Pauli((zi, xi)) for zi, xi in zip(z, x)], op_fisico.coeffs).simplify()


def observable_pna(boxed, obs_isa, modelo, layout, o):
    """Õ (virtual, 15 qubits), su parte diagonal en Z y estadísticas para decidir las bases."""
    t = time.time()
    mit = generate_noise_mitigating_observable(
        boxed, obs_isa, modelo, max_err_terms=o["max_err_terms"], max_obs_terms=o["max_obs_terms"],
        num_processes=o["num_processes"], inject_noise_before=False)
    t_pna = time.time() - t
    if np.any(np.abs(mit.coeffs.imag) > 1e-12):
        raise ValueError("Õ con coeficientes complejos")
    virt = _a_virtual(mit, layout)
    coef = np.abs(virt.coeffs)
    norma = float(coef.sum())
    diag = ~np.any(virt.paulis.x, axis=1)
    top10 = np.argsort(coef)[::-1][:10]
    xy_top10 = float(coef[top10][~diag[top10]].sum())
    stats = {"terminos": len(virt), "norma1": norma, "segundos_pna": t_pna,
             "terminos_diagonales_z": int(diag.sum()),
             "fraccion_norma1_diagonal_z": float(coef[diag].sum() / norma),
             "peso_xy_top10": xy_top10, "fraccion_xy_top10": xy_top10 / norma,
             "top10": [[virt.paulis[i].to_label(), float(virt.coeffs[i].real)] for i in top10]}
    return virt, virt[diag], stats


def _agregar(program, template, samplex, base_canon, num_randomizations):
    """Elemento con noise_scales = 0 en TODAS las refs y una base de medida."""
    basis_key, refs = _claves(samplex)
    inp = {f"noise_scales.{ref}": 0.0 for ref in refs}
    inp |= {"basis_changes": {basis_key: base_canon}}
    program.append_samplex_item(circuit=template, samplex=samplex,
                                samplex_arguments=samplex.inputs().make_broadcastable().bind(**inp),
                                shape=(num_randomizations,))
    return len(program.items) - 1


def _bases_y_reversers(obs_virtual, layout, canonical_qubits):
    obs_canon = map_observable_virtual_to_canonical(obs_virtual, list(layout), canonical_qubits)
    bases, rev_canon = get_measurement_bases(obs_canon)
    _, rev_meas = get_measurement_bases(obs_virtual)
    if len(bases) != 1:
        raise ValueError(f"se esperaba una sola base (Z) y salen {len(bases)}")
    return bases[0], rev_canon, rev_meas


def preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict:
    """Añade los elementos PNA (mitigado y sin mitigar) de cada circuito; devuelve metadatos JSON."""
    faltan = [k for k in ("layout", "observable") if opciones.get(k) is None]
    if faltan:
        raise ValueError(f"preparar_items: faltan opciones obligatorias {faltan} (INTERFAZ.md §4)")
    layout = [int(q) for q in opciones["layout"]]
    observable = opciones["observable"]
    if not observable.apply_layout(layout, num_qubits=boxed_circuit.num_qubits).equiv(observable_isa):
        raise ValueError("observable_isa no coincide con observable.apply_layout(layout)")
    o = {**OPCIONES_PNA, **{k: v for k, v in opciones.items() if k in OPCIONES_PNA}}
    cajas = {"circuit": boxed_circuit, "espejo": opciones.get("boxed_espejo"),
             "espejo_corto": opciones.get("boxed_espejo_corto")}
    elementos = tuple(n for n in opciones.get("elementos", NOMBRES) if cajas[n] is not None)

    meta = {"estrategia": "PNA", "layout": layout, "opciones": o, "shots": int(program.shots),
            "circuitos": {}}
    for nombre in elementos:
        boxed = cajas[nombre]
        _comprobar_layout(nombre, boxed, layout)
        unique_2q = find_unique_box_instructions(boxed, normalize_annotations=None, undress_boxes=True)
        refs = {a.ref for u in unique_2q for a in u.operation.annotations if type(a).__name__ == "InjectNoise"}
        if refs != set(modelo):
            raise ValueError(f"{nombre}: refs de las capas {sorted(refs)} ≠ refs del modelo {sorted(modelo)}")
        virt, diag, stats = observable_pna(boxed, observable_isa, modelo, layout, o)
        if stats["fraccion_xy_top10"] > UMBRAL_XY_TOP10:
            raise ValueError(f"{nombre}: los términos con X/Y del top 10 pesan "
                             f"{stats['fraccion_xy_top10']:.1%} de ‖Õ‖₁ (> 5 %): hay que añadir bases "
                             "extra (K = 10). PREGUNTAR antes de seguir.")
        meas_box = boxed.data[-1]
        canonical_qubits = [i for i, q in enumerate(boxed.qubits) if q in meas_box.qubits]
        base_m, rev_canon_m, rev_meas_m = _bases_y_reversers(diag, layout, canonical_qubits)
        base_s, rev_canon_s, rev_meas_s = _bases_y_reversers(observable, layout, canonical_qubits)
        template, samplex = construir_template(boxed, backend, o["x_pulse_type"])
        i_mit = _agregar(program, template, samplex, base_m, o["num_randomizations"])
        i_sin = _agregar(program, template, samplex, base_s, o["num_randomizations_sin_mitigar"])
        ps = PostSelector.from_circuit(circuit=template, coupling_map=backend.coupling_map)
        meta["circuitos"][nombre] = {
            "indice_mitigado": i_mit, "indice_sin_mitigar": i_sin, "pna": stats,
            "observable_medido": _spo_a_json(diag),
            "reverser_meas": _reverser_a_json(rev_meas_m), "reverser_canon": _reverser_a_json(rev_canon_m),
            "reverser_meas_sin": _reverser_a_json(rev_meas_s),
            "reverser_canon_sin": _reverser_a_json(rev_canon_s),
            "post_selector": _resumen_ps_a_json(ps), "num_capas_unicas_cz": len(refs),
        }
    return meta


def posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict:
    mapa = _mapa_medida(resultado_aprendizaje)
    salida = {n: None for n in NOMBRES}
    salida |= {"variantes": {}, "con_trex": mapa is not None}
    for nombre, m in metadatos["circuitos"].items():
        prep_m = {"gamma": 1.0, "reverser_meas": _reverser_de_json(m["reverser_meas"]),
                  "reverser_canon": _reverser_de_json(m["reverser_canon"])}
        prep_s = {"gamma": 1.0, "reverser_meas": _reverser_de_json(m["reverser_meas_sin"]),
                  "reverser_canon": _reverser_de_json(m["reverser_canon_sin"])}
        ps = _resumen_ps_de_json(m["post_selector"])
        dm, ds = resultado_programa[m["indice_mitigado"]], resultado_programa[m["indice_sin_mitigar"]]
        var = {}
        for est in (None, "node", "edge"):
            for trex in ((False, True) if mapa is not None else (False,)):
                clave = f"{est or 'sin_ps'}_{'trex' if trex else 'sin_trex'}"
                var[clave] = valor_item(dm, prep_m, False, ps if est else None, est, mapa if trex else None)
        var["sin_mitigar"] = valor_item(ds, prep_s, False)
        principal = var["node_trex"] if mapa is not None else var["node_sin_trex"]
        salida[nombre] = {**principal, "variante": "node_trex" if mapa is not None else "node_sin_trex",
                          "norma1_medida": float(np.abs(_spo_de_json_local(m["observable_medido"]).coeffs).sum())}
        salida["variantes"][nombre] = var
    return salida


def _spo_de_json_local(d):
    from slc.pipeline import _spo_de_json
    return _spo_de_json(d)
