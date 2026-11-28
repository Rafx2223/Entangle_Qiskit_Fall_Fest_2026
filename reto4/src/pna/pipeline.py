"""Pipeline PNA según INTERFAZ.md, sección 4 (contrato v2).

    preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict
    posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict

`**opciones` OBLIGATORIAS: `layout` (list[int]) y `observable` (Z6Z7 virtual). Si faltan, ValueError.
`**opciones` OPCIONALES de circuitos: `boxed_espejo`, `boxed_espejo_corto` (None -> no se añade y su
clave vale None en `posprocesar`).
`**opciones` OPCIONALES de PNA:
    K (None): nº de términos mayores (|c|) de Õ que se miden (B6, integrador 28/11 ~17:35). Con None,
        comportamiento de B3: solo los términos diagonales en Z, en una base.
    max_err_terms (1000), max_obs_terms (1000), num_processes (4),
    num_randomizations (2048): aleatorizaciones de la base PRINCIPAL (la que mide el término mayor),
    num_randomizations_base_extra (512): las de cada base extra (vigilante, REVISAR.md 28/11 15:18),
    num_randomizations_sin_mitigar (512): las del elemento sin mitigar (Z6Z7, base Z),
    umbral_sin_medir (0.05): si la fracción de ‖Õ‖₁ que NO se mide lo supera, AVISO (warnings) y se
        apunta en los metadatos (vigilante, 28/11 17:45: «umbral como aviso»); umbral_como_error
        (False) lo convierte en ValueError,
    x_pulse_type ("rx"), elementos (solo para pruebas).
Los disparos por aleatorización son los del `program` (QuantumProgram(shots=...)).

Qué hace PNA aquí:
- Õ = generate_noise_mitigating_observable(boxed, observable_isa, modelo, inject_noise_before=False)
  (`encajonar` usa inject_noise_site="after" y el ruido real va después de cada CZ).
- Con K: los K términos mayores se agrupan con get_measurement_bases; además se aprovechan los términos
  de Õ que se miden gratis con esas bases (vigilante, 17:45). Cada término va a UNA base (la primera
  que lo cubre). Un elemento del programa por base; `posprocesar` suma las bases (barras en
  cuadratura: elementos independientes).
- Sin mitigar: un elemento (Z6Z7, base Z). Todos con noise_scales = 0 en TODAS las refs.
- Metadatos: "indice_mitigado" (el de la base principal, por compatibilidad con qpu/) e
  "indices_mitigado" (todos).

`posprocesar` reutiliza `slc.nucleo.valor_item` (barra por aleatorización) con γ = 1; variantes con y
sin post-selección y TREX como en SLC. Valor principal: "node" + TREX si hay mapa de medida.
Los scripts que lo usen necesitan `if __name__ == "__main__":` (PNA usa multiprocessing).
"""

import pathlib
import sys
import time
import warnings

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
    _spo_de_json,
)

NOMBRES = ("circuit", "espejo", "espejo_corto")
OPCIONES_PNA = dict(K=None, max_err_terms=1000, max_obs_terms=1000, num_processes=4,
                    num_randomizations=2048, num_randomizations_base_extra=512,
                    num_randomizations_sin_mitigar=512, umbral_sin_medir=0.05, umbral_como_error=False,
                    x_pulse_type="rx", inject_noise_before=False,  # True solo como control (B6)
                    variantes_K=(1, 10, 30, 100, 300),  # curva sesgo-varianza en posprocesar (B6, 19:20)
                    search_step=4)  # 8 en el tutorial de IBM (v2)
# 28/11 16:50, QPU real (ibm_fez, aprendizaje dc5fdluq4uuc73aa7ae0): los términos con X/Y del top 10
# pesan 7,0 % en circuit y 10,9 % en el espejo corto. Con solo la base Z, PNA quedaría sesgado y el
# espejo corto no serviría para validarlo: el integrador decide lanzar solo SLC (PNA fuera del trabajo 2).
# B6 (17:45): la regla UMBRAL_XY_TOP10 se sustituye por la de la fracción de ‖Õ‖₁ sin medir (aviso).


def _codigos(op: SparsePauliOp) -> np.ndarray:
    """Pauli por qubit con el código de get_measurement_bases: I=0, Z=1, X=2, Y=3."""
    z, x = op.paulis.z, op.paulis.x
    return (np.where(z & ~x, 1, 0) + np.where(x & ~z, 2, 0) + np.where(x & z, 3, 0)).astype(np.uint8)


def grupos_por_base(virt: SparsePauliOp, K: int | None):
    """Reparte en bases los términos que se miden. Devuelve (lista de SparsePauliOp, una por base, con la
    base principal primero; máscara de términos medidos)."""
    coef = np.abs(virt.coeffs)
    orden = np.argsort(coef)[::-1]
    cod = _codigos(virt)
    if K is None:
        bases = [np.where(np.any(cod == 1, axis=0), 1, 0).astype(np.uint8)]  # base Z (B3)
        medido = ~np.any(virt.paulis.x, axis=1)
        return [virt[medido]], medido, bases
    bases, _ = get_measurement_bases(virt[orden[:K]])
    asignado = np.full(len(virt), -1)
    for ib, b in enumerate(bases):
        ok = (asignado < 0) & np.all((cod == 0) | (cod == np.asarray(b)[None, :]), axis=1)
        asignado[ok] = ib
    assert np.all(asignado[orden[:K]] >= 0), "un término del top K sin base"
    principal = int(asignado[orden[0]])
    orden_bases = [principal] + [i for i in range(len(bases)) if i != principal]
    grupos = [virt[asignado == ib] for ib in orden_bases]
    return grupos, asignado >= 0, [bases[i] for i in orden_bases]


def rangos_por_base(virt: SparsePauliOp, K: int | None):
    """Para cada grupo de grupos_por_base, el rango global (0 = mayor |c|) de cada término, en su orden."""
    orden = np.argsort(np.abs(virt.coeffs))[::-1]
    rango = np.empty(len(virt), dtype=int)
    rango[orden] = np.arange(len(virt))
    if K is None:
        return [rango[~np.any(virt.paulis.x, axis=1)].tolist()]
    grupos, _, _ = grupos_por_base(virt, K)
    etiquetas = {p.to_label(): i for i, p in enumerate(virt.paulis)}
    return [[int(rango[etiquetas[p.to_label()]]) for p in g.paulis] for g in grupos]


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
        num_processes=o["num_processes"], inject_noise_before=o.get("inject_noise_before", False),
        search_step=o.get("search_step", 4))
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
        virt, _, stats = observable_pna(boxed, observable_isa, modelo, layout, o)
        grupos, medido, _ = grupos_por_base(virt, o["K"])
        rangos = rangos_por_base(virt, o["K"])
        coef = np.abs(virt.coeffs)
        frac_sin = float(1 - coef[medido].sum() / coef.sum())
        stats |= {"K": o["K"], "bases": len(grupos), "terminos_medidos": int(medido.sum()),
                  "fraccion_norma1_sin_medir": frac_sin, "norma1_medida": float(coef[medido].sum()),
                  "norma1_por_base": [float(np.abs(g.coeffs).sum()) for g in grupos]}
        if frac_sin > o["umbral_sin_medir"]:
            texto = (f"{nombre}: queda sin medir el {frac_sin:.1%} de ‖Õ‖₁ "
                     f"(> {o['umbral_sin_medir']:.0%}) con K = {o['K']}")
            stats["aviso_umbral"] = texto
            if o["umbral_como_error"]:
                raise ValueError(texto + ". PREGUNTAR antes de seguir.")
            warnings.warn(texto)
        meas_box = boxed.data[-1]
        canonical_qubits = [i for i, q in enumerate(boxed.qubits) if q in meas_box.qubits]
        template, samplex = construir_template(boxed, backend, o["x_pulse_type"])
        elementos_m = []
        for ib, g in enumerate(grupos):
            base_c, rev_canon, rev_meas = _bases_y_reversers(g, layout, canonical_qubits)
            n_al = o["num_randomizations"] if ib == 0 else o["num_randomizations_base_extra"]
            idx = _agregar(program, template, samplex, base_c, n_al)
            elementos_m.append({"indice": idx, "aleatorizaciones": int(n_al), "observable": _spo_a_json(g),
                                "rangos": rangos[ib],
                                "reverser_meas": _reverser_a_json(rev_meas),
                                "reverser_canon": _reverser_a_json(rev_canon)})
        base_s, rev_canon_s, rev_meas_s = _bases_y_reversers(observable, layout, canonical_qubits)
        i_sin = _agregar(program, template, samplex, base_s, o["num_randomizations_sin_mitigar"])
        ps = PostSelector.from_circuit(circuit=template, coupling_map=backend.coupling_map)
        meta["circuitos"][nombre] = {
            "indice_mitigado": elementos_m[0]["indice"],
            "indices_mitigado": [e["indice"] for e in elementos_m],
            "indice_sin_mitigar": i_sin, "pna": stats, "elementos_mitigado": elementos_m,
            "reverser_meas_sin": _reverser_a_json(rev_meas_s),
            "reverser_canon_sin": _reverser_a_json(rev_canon_s),
            "post_selector": _resumen_ps_a_json(ps), "num_capas_unicas_cz": len(refs),
            "canonical_qubits": [int(q) for q in canonical_qubits],
            "variantes_K": [k for k in o["variantes_K"] if o["K"] is not None and k <= o["K"]],
        }
    return meta


def _prep_alineado(obs_virtual, layout, canonical_qubits):
    """prep de valor_item con el reverser canónico ALINEADO término a término con el virtual.

    Corrección del 28/11 (~20:45): `executor_expectation_values` aplica los factores de TREX por POSICIÓN
    a los términos del reverser virtual («matching rescale factor»), pero `trex_factors` los calculaba
    sobre `get_measurement_bases(map_observable_virtual_to_canonical(...))`, que ordena los términos de
    otra forma (comprobado: solo 5 de 38 y 1 de 42 en la misma posición). Con observables de un solo
    término (SLC) no pasa nada; con Õ el factor de un término iba a otro. Aquí el canónico se obtiene
    de cada observable virtual con `apply_layout`, que conserva el orden."""
    perm = [list(canonical_qubits).index(q) for q in layout]  # virtual i → índice canónico
    _, rev_meas = get_measurement_bases(obs_virtual)
    rev_canon = {b: [None if o is None else o.apply_layout(perm, num_qubits=len(canonical_qubits)) for o in obs]
                 for b, obs in rev_meas.items()}
    return {"gamma": 1.0, "reverser_meas": rev_meas, "reverser_canon": rev_canon}


def _prep_sub(obs_json, rangos, Kp, layout, canonical_qubits):
    """prep de valor_item para los términos de una base con rango < Kp (None si no queda ninguno)."""
    op = _spo_de_json(obs_json)
    sel = [i for i, r in enumerate(rangos) if r < Kp]
    if not sel:
        return None
    return _prep_alineado(op[sel], layout, canonical_qubits)


def _combinar(partes):
    """Suma de valores de bases independientes; barras en cuadratura."""
    return {"valor": float(sum(p["valor"] for p in partes)),
            "error": float(np.sqrt(sum(p["error"] ** 2 for p in partes))),
            "error_executor": float(np.sqrt(sum(p["error_executor"] ** 2 for p in partes))),
            "aviso_ponderar": bool(any(p["aviso_ponderar"] for p in partes)),
            "n_aleatorizaciones_excluidas": int(sum(p["n_aleatorizaciones_excluidas"] for p in partes)),
            "por_base": [{"valor": p["valor"], "error": p["error"]} for p in partes]}


def posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict:
    mapa = _mapa_medida(resultado_aprendizaje)
    salida = {n: None for n in NOMBRES}
    salida |= {"variantes": {}, "con_trex": mapa is not None}
    for nombre, m in metadatos["circuitos"].items():
        if "elementos_mitigado" in m:
            elem = m["elementos_mitigado"]
        else:  # metadatos de la versión B3 (una sola base)
            elem = [{"indice": m["indice_mitigado"], "reverser_meas": m["reverser_meas"],
                     "reverser_canon": m["reverser_canon"]}]
        if "elementos_mitigado" in m:  # reverser canónico alineado (ver _prep_alineado)
            preps = [(_prep_alineado(_spo_de_json(e["observable"]), metadatos["layout"], m["canonical_qubits"]),
                      resultado_programa[e["indice"]]) for e in elem]
        else:
            preps = [({"gamma": 1.0, "reverser_meas": _reverser_de_json(e["reverser_meas"]),
                       "reverser_canon": _reverser_de_json(e["reverser_canon"])}, resultado_programa[e["indice"]])
                     for e in elem]
        prep_s = {"gamma": 1.0, "reverser_meas": _reverser_de_json(m["reverser_meas_sin"]),
                  "reverser_canon": _reverser_de_json(m["reverser_canon_sin"])}
        ps = _resumen_ps_de_json(m["post_selector"])
        ds = resultado_programa[m["indice_sin_mitigar"]]
        var = {}
        for est in (None, "node", "edge"):
            for trex in ((False, True) if mapa is not None else (False,)):
                clave = f"{est or 'sin_ps'}_{'trex' if trex else 'sin_trex'}"
                var[clave] = _combinar([valor_item(d, p, False, ps if est else None, est, mapa if trex else None)
                                        for p, d in preps])
        var["sin_mitigar"] = valor_item(ds, prep_s, False)
        # Curva sesgo-varianza: PNA con solo los K' términos mayores de Õ, con los MISMOS datos.
        por_K = {}
        for Kp in m.get("variantes_K", []):
            subs = [(_prep_sub(e["observable"], e["rangos"], Kp, metadatos["layout"], m["canonical_qubits"]),
                     resultado_programa[e["indice"]]) for e in elem]
            subs = [(p, d) for p, d in subs if p is not None]
            por_K[str(Kp)] = {}
            for est in ("node", "edge"):
                for trex in ((False, True) if mapa is not None else (False,)):
                    clave = f"{est}_{'trex' if trex else 'sin_trex'}"
                    por_K[str(Kp)][clave] = _combinar(
                        [valor_item(d, p, False, ps, est, mapa if trex else None) for p, d in subs])
        var["por_K"] = por_K
        principal = var["node_trex"] if mapa is not None else var["node_sin_trex"]
        salida[nombre] = {**principal, "variante": "node_trex" if mapa is not None else "node_sin_trex",
                          "bases": len(elem)}
        salida["variantes"][nombre] = var
    return salida
