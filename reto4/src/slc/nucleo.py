"""Núcleo de SLC portado del laboratorio (material/SLC_magnetization_partner_lab.ipynb, celdas 13-46).

Funciones pequeñas que reutilizan `pipeline.py` y las pruebas:
- `preparar_slc`: cotas backward/forward, merge, local scales, γ, bases e inversores.
- `construir_template`: samplomatic.build + medidas espectadoras y de post-selección.
- `agregar_item`: un elemento samplex del QuantumProgram (mitigado: noise_scales = −1; sin
  mitigar: 0), ligando SIEMPRE todas las refs de noise_scales.
- `valor_item`: posprocesado de un elemento (post-selección, TREX opcional, γ).
- `simulador_con_modelo`: AerSimulator cuyo único ruido es el modelo de Pauli-Lindblad conocido
  (un PauliLindbladError tras cada CZ con los términos de su par).
"""

import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
import samplomatic  # noqa: E402
from qiskit.quantum_info import Pauli  # noqa: E402
from qiskit.transpiler import PassManager  # noqa: E402
from qiskit_addon_slc.bounds import (  # noqa: E402
    compute_backward_bounds,
    compute_forward_bounds,
    compute_local_scales,
    merge_bounds,
    tighten_with_speed_limit,
)
from qiskit_addon_slc.utils import generate_noise_model_paulis, map_modifier_ref_to_ref  # noqa: E402
from qiskit_addon_utils.exp_vals.expectation_values import executor_expectation_values  # noqa: E402
from qiskit_addon_utils.exp_vals.measurement_bases import get_measurement_bases  # noqa: E402
from qiskit_addon_utils.exp_vals.observable_mappings import map_observable_virtual_to_canonical  # noqa: E402
from qiskit_addon_utils.noise_management import gamma_from_noisy_boxes, trex_factors  # noqa: E402
from qiskit_addon_utils.noise_management.post_selection import PostSelector  # noqa: E402
from qiskit_addon_utils.noise_management.post_selection.transpiler.passes import (  # noqa: E402
    AddPostSelectionMeasures,
    AddSpectatorMeasures,
)

# Valores del laboratorio SLC (celdas 13, 27 y 38). A5 los barre.
OPCIONES_LAB = dict(
    evolution_max_terms=1000,
    timeout=60,
    eigval_max_qubits=18,
    atol=1e-8,
    bias_tolerance=1e-6,
    num_randomizations=128,
    shots_per_randomization=64,
    x_pulse_type="rx",
)


def preparar_slc(boxed, unique_2q, observable_virtual, layout, modelo, backend, opciones=None):
    """Parte clásica de SLC para un circuito encajonado y un observable."""
    o = {**OPCIONES_LAB, **(opciones or {})}
    nq_backend = boxed.num_qubits
    obs_isa = observable_virtual.apply_layout(list(layout), num_qubits=nq_backend)
    paulis = generate_noise_model_paulis(unique_2q, backend.coupling_map, boxed)
    # Solo las refs con modelo (las capas de CZ); la caja de medidas no lleva InjectNoise.
    paulis = {ref: p for ref, p in paulis.items() if ref in modelo}
    bwd = compute_backward_bounds(boxed, paulis, evolution_max_terms=o["evolution_max_terms"],
                                  timeout=o["timeout"])
    fwd = compute_forward_bounds(boxed, paulis, obs_isa, evolution_max_terms=o["evolution_max_terms"],
                                 eigval_max_qubits=o["eigval_max_qubits"], atol=o["atol"],
                                 timeout=o["timeout"])
    fwd = tighten_with_speed_limit(fwd, boxed, paulis, obs_isa)
    merged = merge_bounds(boxed, fwd, bwd, modelo)
    ls, coste, sesgo = compute_local_scales(boxed, merged, modelo, sampling_cost_budget=np.inf,
                                            bias_tolerance=o["bias_tolerance"])
    id_map = map_modifier_ref_to_ref(boxed)
    gamma = float(gamma_from_noisy_boxes(modelo, id_map, ls))
    gamma_pec = float(gamma_from_noisy_boxes(modelo, id_map))

    meas_box = boxed.data[-1]
    canonical_qubits = [i for i, q in enumerate(boxed.qubits) if q in meas_box.qubits]
    obs_canon = map_observable_virtual_to_canonical(observable_virtual, list(layout), canonical_qubits)
    bases, reverser_canon = get_measurement_bases(obs_canon)
    _, reverser_meas = get_measurement_bases(observable_virtual)
    return dict(local_scales=ls, gamma=gamma, gamma_pec=gamma_pec, coste=float(coste),
                sesgo=float(sesgo), bases=bases, reverser_canon=reverser_canon,
                reverser_meas=reverser_meas, opciones=o)


def construir_template(boxed, backend, x_pulse_type="rx"):
    template, samplex = samplomatic.build(boxed)
    pm = PassManager([AddSpectatorMeasures(backend.coupling_map),
                      AddPostSelectionMeasures(x_pulse_type=x_pulse_type)])
    return pm.run(template), samplex


def _claves(samplex):
    basis_key = next(s.name.split(".", 1)[1] for s in samplex.inputs().get_specs("basis_changes"))
    refs = [s.name.split(".", 1)[1] for s in samplex.inputs().get_specs("noise_scales")]
    return basis_key, refs


def agregar_item(program, template, samplex, prep, mitigado, num_randomizations, escala_modelo=1.0):
    """Añade un elemento y devuelve su índice en el programa.

    escala_modelo (integrador, 29/11 ~08:35; prueba de inyección de REGLA_HERMANOS.md): el elemento mitigado
    inyecta la inversa del modelo con las tasas multiplicadas por `escala_modelo` (noise_scales = −s). Con
    s = 1 (por defecto) es exactamente lo de siempre. El γ de ese elemento es γ(1)^s (ver pipeline)."""
    basis_key, refs = _claves(samplex)
    if len(prep["bases"]) != 1:  # Z6Z7 necesita una sola base; si no, habría que añadir un elemento por base
        raise ValueError(f"El observable necesita {len(prep['bases'])} bases de medida; solo se admite 1")
    escala = -float(escala_modelo) if mitigado else 0.0
    inp = {f"noise_scales.{ref}": escala for ref in refs}  # TODAS las refs
    inp |= {"basis_changes": {basis_key: prep["bases"][0]}}
    if mitigado:
        inp |= {"local_scales": prep["local_scales"]}
    program.append_samplex_item(
        circuit=template, samplex=samplex,
        samplex_arguments=samplex.inputs().make_broadcastable().bind(**inp),
        shape=(num_randomizations,),
    )
    return len(program.items) - 1


def valor_item(datum, prep, mitigado, post_selector=None, estrategia_ps=None, mapa_medida=None):
    """Valor y barras de error de un elemento (decisión del vigilante, REVISAR.md 28/11 ~13:10).

    - "valor": estimador de `executor_expectation_values` con avg_axis=0 (como el laboratorio).
    - "error": desv. típica (ddof=1) de los estimadores POR ALEATORIZACIÓN (signo de PEC, γ, TREX y
      máscara de post-selección aplicados) / √(nº de aleatorizaciones usadas). Las aleatorizaciones
      con 0 disparos aceptados se excluyen y se cuentan.
    - "error_executor": la barra de la librería (trata los disparos como independientes).
    - "aviso_ponderar": True si los disparos aceptados por aleatorización varían más de un factor 2.
    - "fraccion_disparos_aceptados": disparos aceptados / disparos totales (1 sin post-selección).
    mapa_medida=None -> sin TREX.
    """
    kw = {}
    mascara = None
    if post_selector is not None and estrategia_ps is not None:
        mascara = post_selector.compute_mask(datum, strategy=estrategia_ps)
        kw["postselect_mask"] = mascara
    if mapa_medida is not None:
        kw["rescale_factors"] = trex_factors(mapa_medida, prep["reverser_canon"])
    comun = dict(measurement_flips=datum["measurement_flips.meas"],
                 pauli_signs=datum.get("pauli_signs", None),
                 gamma_factor=prep["gamma"] if mitigado else 1.0, **kw)
    val = executor_expectation_values(datum["meas"], prep["reverser_meas"], None, avg_axis=0, **comun)
    por_aleat = executor_expectation_values(datum["meas"], prep["reverser_meas"], None, **comun)
    v = np.real(np.asarray(por_aleat[0][0], dtype=complex)).ravel()

    n_total = datum["meas"].shape[0]
    if mascara is not None:
        aceptados = np.asarray(mascara).reshape(n_total, -1).sum(axis=1)
    else:
        aceptados = np.full(n_total, datum["meas"].shape[-2])
    usar = (aceptados > 0) & np.isfinite(v)
    vu = v[usar]
    acept_u = aceptados[usar]
    return {
        "valor": float(np.real(val[0][0])),
        "error": float(vu.std(ddof=1) / np.sqrt(vu.size)) if vu.size > 1 else float("nan"),
        "error_executor": float(np.sqrt(np.real(val[0][1]))),
        "valor_media_por_aleatorizacion": float(vu.mean()) if vu.size else float("nan"),
        "n_aleatorizaciones_usadas": int(vu.size),
        "n_aleatorizaciones_excluidas": int(n_total - vu.size),
        "fraccion_disparos_aceptados": float(aceptados.sum() / (n_total * datum["meas"].shape[-2])),
        "disparos_aceptados_min": int(acept_u.min()) if vu.size else 0,
        "disparos_aceptados_max": int(acept_u.max()) if vu.size else 0,
        "aviso_ponderar": bool(vu.size and acept_u.max() > 2 * acept_u.min()),
    }


def _pauli_2q(etiqueta_por_qubit, orden):
    """Pauli de 2 qubits para qargs `orden` (Qiskit: el carácter de la derecha es qargs[0])."""
    return Pauli(etiqueta_por_qubit.get(orden[1], "I") + etiqueta_por_qubit.get(orden[0], "I"))


def simulador_con_modelo(modelo, qubits_ref, method="automatic", seed=None):
    """AerSimulator con un PauliLindbladError tras cada CZ (ambos órdenes de qubits)."""
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel, PauliLindbladError

    por_par = {}
    for ref, plm in modelo.items():
        qubits = qubits_ref[ref]
        terminos = [(e, [qubits[i] for i in idx], float(r)) for e, idx, r in plm.to_sparse_list() if r > 0]
        pares = {tuple(sorted(q)) for _, q, _ in terminos if len(q) == 2}
        for par in pares:
            lista = [(e, q, r) for e, q, r in terminos if set(q) <= set(par)]
            if par in por_par and sorted(por_par[par]) != sorted(map(str, lista)):
                raise RuntimeError(f"El par {par} tiene modelos distintos en dos capas")
            por_par[par] = [str(x) for x in lista]
            for orden in (par, par[::-1]):
                gens = [_pauli_2q(dict(zip(q, e)), orden) for e, q, _ in lista]  # qubit -> letra
                assert all(str(g) != "II" for g in gens), (par, lista)
                tasas = [r for _, _, r in lista]
                nm_error = PauliLindbladError(gens, tasas)
                por_par.setdefault(("err",) + orden, nm_error)
    nm = NoiseModel(basis_gates=None)
    for clave, err in por_par.items():
        if clave[0] == "err":
            nm.add_quantum_error(err, "cz", list(clave[1:]))
    qubits_pares = {q for k in por_par if k[0] != "err" for q in k}
    assert qubits_pares and "cz" in nm.noise_instructions and set(nm.noise_qubits) == qubits_pares, \
        "NoiseModel vacío o incompleto"
    kw = {"seed_simulator": seed} if seed is not None else {}
    if method == "matrix_product_state":
        # Sin truncamiento (decisión del vigilante): sin dimensión de enlace máxima y umbral por defecto.
        kw |= {"matrix_product_state_max_bond_dimension": None,
               "matrix_product_state_truncation_threshold": 1e-16}
    return AerSimulator(method=method, noise_model=nm, **kw)
