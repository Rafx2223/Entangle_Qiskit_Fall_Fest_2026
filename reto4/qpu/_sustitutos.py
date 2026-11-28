"""Sustitutos propios del agente C (NO son el código de A ni de B).

Sirven solo para probar el cableado de `qpu/ejecutar_qpu.py` y `qpu/posprocesar.py` mientras no
lleguen `src/comun/`, `src/slc/pipeline.py` y `src/pna/pipeline.py`. Cuando lleguen, los scripts
usan los de verdad automáticamente (ver `cargar_modulos` en `ejecutar_qpu.py`).

Contrato (INTERFAZ.md §4, ampliado por el integrador vía el vigilante, 2026-11-28 ~13:40; sustituye
al dict de la decisión P1 a de las 12:45):
    preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict
        boxed_circuit = `circuit` encajonado; en **opciones: boxed_espejo= y boxed_espejo_corto=
        (opcionales; None → no se añaden), layout= y observable= (virtual), obligatorios.
    posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict
        {"circuit": {"valor", "error"}, "espejo": {...} | None, "espejo_corto": {...} | None,
         "variantes": {...}}
INTERFAZ.md v2 (main, f5273c9) lo confirma y añade: dos elementos (mitigado y sin mitigar) por
circuito incluido, también en PNA; "error" = desv. típica entre aleatorizaciones / √(usadas), con la
del Executor aparte en "error_executor"; la elección SLC/PNA se hace con el espejo corto.

Qué hacen estos sustitutos (no son las estrategias de verdad):
- SLC sustituto  = PEC completo: todas las `noise_scales` a −1, γ de `gamma_from_noisy_boxes`.
- PNA sustituto  = sin mitigar de compuerta: todas las `noise_scales` a 0 y el observable original.
- Los dos aplican TREX y post-selección en el posprocesado.

Aleatorizaciones (`num_randomizations=`) y disparos (`program.shots`) los fija `ejecutar_qpu.py` como
parámetros (decisión del vigilante, 14:20, Q3); el sustituto acepta cualquier valor.
"""

from __future__ import annotations

import base64
import io
import math

import numpy as np
import samplomatic
from qiskit import qpy
from qiskit.quantum_info import PauliLindbladMap, QubitSparsePauliList, SparsePauliOp
from qiskit.transpiler import PassManager, generate_preset_pass_manager
from qiskit_addon_slc.utils import generate_noise_model_paulis, map_modifier_ref_to_ref
from qiskit_addon_utils.exp_vals.expectation_values import executor_expectation_values
from qiskit_addon_utils.exp_vals.measurement_bases import get_measurement_bases
from qiskit_addon_utils.exp_vals.observable_mappings import map_observable_virtual_to_canonical
from qiskit_addon_utils.noise_management import gamma_from_noisy_boxes, trex_factors
from qiskit_addon_utils.noise_management.post_selection import PostSelector
from qiskit_addon_utils.noise_management.post_selection.transpiler.passes import (
    AddPostSelectionMeasures,
    AddSpectatorMeasures,
)
from samplomatic.transpiler import generate_boxing_pass_manager
from samplomatic.utils import find_unique_box_instructions

NUM_RANDOMIZATIONS = 128  # por defecto si no llega num_randomizations= (ejecutar_qpu.py siempre lo pasa)
X_PULSE_TYPE = "rx"
CIRCUITOS = ("circuit", "espejo", "espejo_corto")

# ----------------------------------------------------------------------------------------------
# Sustituto de src/comun/preparacion.py (mismos ajustes que fija INTERFAZ.md §2)
# ----------------------------------------------------------------------------------------------


def transpilar(circuito, backend, layout):
    """`measure_active()` sobre una copia y transpilado con `initial_layout`, nivel 0."""
    copia = circuito.copy()
    copia.measure_active()
    pm = generate_preset_pass_manager(backend=backend, initial_layout=list(layout),
                                      optimization_level=0)
    isa = pm.run(copia)
    if isa.layout.final_index_layout() != list(layout):
        raise RuntimeError("El transpilado ha cambiado el layout pedido")
    return isa


def encajonar(circuito_isa):
    """Devuelve (boxed_circuit, unique_2q) con los ajustes fijos de INTERFAZ.md §2."""
    pm = generate_boxing_pass_manager(
        twirling_strategy="active",
        inject_noise_strategy="individual_modification",
        inject_noise_site="after",
        inject_noise_targets="gates",
        measure_annotations="all",
    )
    boxed = pm.run(circuito_isa)
    unique = find_unique_box_instructions(boxed, normalize_annotations=None, undress_boxes=True)
    return boxed, unique


def observable_isa(observable, layout, num_qubits_backend):
    return observable.apply_layout(list(layout), num_qubits=num_qubits_backend)


# ----------------------------------------------------------------------------------------------
# Utilidades sobre el circuito encajonado
# ----------------------------------------------------------------------------------------------


def caja_medida(boxed):
    """La última instrucción del encajonado es la caja con las 15 medidas."""
    caja = boxed.data[-1]
    if caja.operation.name != "box" or "measure" not in caja.operation.body.count_ops():
        raise RuntimeError("La última instrucción del circuito encajonado no es la caja de medida")
    return caja


def layout_desde_medidas(boxed):
    """Qubit físico medido en cada clbit (clbit i = qubit virtual i, por `measure_active`)."""
    caja = caja_medida(boxed)
    cuerpo = caja.operation.body
    mapa = {}
    for ins in cuerpo.data:
        if ins.operation.name == "measure":
            # Qubits y clbits del cuerpo van por posición con los de la instrucción `caja`.
            k = cuerpo.find_bit(ins.qubits[0]).index
            j = cuerpo.find_bit(ins.clbits[0]).index
            mapa[boxed.find_bit(caja.clbits[j]).index] = boxed.find_bit(caja.qubits[k]).index
    return [mapa[i] for i in range(len(mapa))]


def qubits_canonicos(boxed):
    """Qubits físicos medidos, en orden de índice del circuito (orden «canónico»)."""
    caja = caja_medida(boxed)
    return sorted(boxed.find_bit(q).index for q in caja.qubits)


def qubits_caja(boxed, instruccion):
    return [boxed.find_bit(q).index for q in instruccion.qubits]


def pares_cz(boxed, instruccion):
    """Pares físicos (ordenados) con CZ dentro de una caja."""
    cuerpo = instruccion.operation.body
    fisicos = qubits_caja(boxed, instruccion)
    pares = []
    for ins in cuerpo.data:
        if ins.operation.name == "cz":
            a, b = (fisicos[cuerpo.find_bit(q).index] for q in ins.qubits)
            pares.append((min(a, b), max(a, b)))
    return pares


def ref_inject_noise(instruccion):
    for anotacion in getattr(instruccion.operation, "annotations", []):
        if type(anotacion).__name__ == "InjectNoise":
            return anotacion.ref
    return None


def circuito_a_texto(circuito):
    buf = io.BytesIO()
    qpy.dump(circuito, buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def texto_a_circuito(texto):
    return qpy.load(io.BytesIO(base64.b64decode(texto)))[0]


def aristas(backend):
    return [list(e) for e in backend.coupling_map.get_edges()]


# ----------------------------------------------------------------------------------------------
# Modelo de ruido sustituto (en lugar del de resultados/comun/ de A, o del NoiseLearnerV3)
# ----------------------------------------------------------------------------------------------
# Receta: generadores de `generate_noise_model_paulis` (peso 1 y peso 2 en vecinos). Para cada CZ
# (a, b) de la capa con error e_CZ, cada uno de los 15 Paulis no triviales sobre (a, b) recibe la
# tasa e_CZ/15 (aprox. canal despolarizante de 2 qubits). Los generadores de peso 2 sobre pares
# vecinos sin CZ en esa capa reciben tasa 0. Medida (TREX): generador X en cada qubit medido con
# λ = −½·ln(1 − 2·p_lect), que da probabilidad de inversión p_lect.


def modelo_sustituto(unique_2q, boxed, backend):
    """dict ref -> PauliLindbladMap (índices locales de la caja), derivado de los errores del backend."""
    generadores = generate_noise_model_paulis(unique_2q, backend.coupling_map, boxed)
    target = backend.target
    acoplados = {tuple(sorted(e)) for e in backend.coupling_map.get_edges()}
    modelo = {}
    for ins in unique_2q:
        ref = ref_inject_noise(ins)
        if ref is None:
            continue
        # Índice local j del generador = j-ésimo qubit de la caja en orden canónico (físico
        # ordenado): es la convención de generate_noise_model_paulis (_find_reduced_coupling_map).
        fisicos = sorted(qubits_caja(boxed, ins))
        pares = pares_cz(boxed, ins)
        error_par = {}
        socio = {}
        for a, b in pares:
            props = target["cz"].get((a, b)) or target["cz"].get((b, a))
            error_par[(a, b)] = props.error
            socio[a], socio[b] = (a, b), (a, b)
        lista = generadores[ref]
        tasas = []
        for etiqueta, indices in lista.to_sparse_list():
            fis = [fisicos[i] for i in indices]
            if len(fis) == 1:
                par = socio.get(fis[0])
                tasas.append(error_par[par] / 15 if par else 0.0)
            else:
                par = (min(fis), max(fis))
                if par not in acoplados:
                    raise RuntimeError(f"Generador de peso 2 sobre qubits no acoplados: {par}")
                tasas.append(error_par[par] / 15 if par in error_par else 0.0)
        modelo[ref] = PauliLindbladMap.from_components(np.array(tasas), lista)
    return modelo


def medida_sustituta(boxed, backend):
    """PauliLindbladMap de lectura (orden canónico) a partir de los errores de lectura."""
    canon = qubits_canonicos(boxed)
    terminos = []
    for j, q in enumerate(canon):
        p = backend.target["measure"][(q,)].error
        terminos.append(("X", [j], -0.5 * math.log(1.0 - 2.0 * p)))
    return PauliLindbladMap.from_sparse_list(terminos, num_qubits=len(canon))


# ----------------------------------------------------------------------------------------------
# Construcción común de los elementos del programa
# ----------------------------------------------------------------------------------------------


def _plantilla_y_samplex(boxed, backend):
    plantilla, samplex = samplomatic.build(boxed)
    pm = PassManager([
        AddSpectatorMeasures(backend.coupling_map),
        AddPostSelectionMeasures(x_pulse_type=X_PULSE_TYPE),
    ])
    return pm.run(plantilla), samplex


def _observable_virtual(observable_isa_, layout):
    """Observable físico (ancho del backend) -> observable sobre los 15 qubits virtuales."""
    pos = {q: i for i, q in enumerate(layout)}
    terminos = []
    for etiqueta, indices, coef in observable_isa_.to_sparse_list():
        terminos.append((etiqueta, [pos[q] for q in indices], coef))
    return SparsePauliOp.from_sparse_list(terminos, num_qubits=len(layout))


def _bases(observable_virtual, layout, canon):
    obs_canon = map_observable_virtual_to_canonical(observable_virtual, layout, canon)
    bases_canon, _ = get_measurement_bases(obs_canon)
    if len(bases_canon) != 1:
        raise RuntimeError(f"El sustituto solo admite una base de medida; hay {len(bases_canon)}")
    return bases_canon[0]


def _anadir_item(program, plantilla, samplex, base, escala_ruido, num_randomizations):
    clave_base = next(s.name.split(".", 1)[1] for s in samplex.inputs().get_specs("basis_changes"))
    refs = [s.name.split(".", 1)[1] for s in samplex.inputs().get_specs("noise_scales")]
    entradas = {f"noise_scales.{r}": float(escala_ruido) for r in refs}
    entradas |= {"basis_changes": {clave_base: base}}
    program.append_samplex_item(
        circuit=plantilla,
        samplex=samplex,
        samplex_arguments=samplex.inputs().make_broadcastable().bind(**entradas),
        shape=(num_randomizations,),
    )
    return len(program.items) - 1


def _preparar(nombre, escalas, program, boxed_circuit, observable_isa_, modelo, backend, *,
              layout=None, observable=None, boxed_espejo=None, boxed_espejo_corto=None,
              num_randomizations=NUM_RANDOMIZATIONS, con_gamma=False):
    """Contrato del integrador (13:40): `boxed_circuit` es solo `circuit`; en **opciones llegan
    `boxed_espejo=` y `boxed_espejo_corto=` (opcionales: None → no se añaden) y `layout=` y
    `observable=` (virtual), obligatorios."""
    if layout is None or observable is None:
        raise ValueError("layout= y observable= (virtual) son obligatorios en preparar_items")
    if isinstance(boxed_circuit, dict):
        raise ValueError("boxed_circuit es solo el circuito `circuit` encajonado (ya no un dict)")
    layout = [int(q) for q in layout]
    if not observable.apply_layout(layout, num_qubits=backend.num_qubits).equiv(observable_isa_):
        raise ValueError("observable (virtual) con layout no coincide con observable_isa")
    circuitos = {c: b for c, b in (("circuit", boxed_circuit), ("espejo", boxed_espejo),
                                   ("espejo_corto", boxed_espejo_corto)) if b is not None}
    meta = {"estrategia": nombre, "sustituto": True, "circuitos": list(circuitos), "items": {},
            "gamma": {}, "plantillas": {}, "canonicos": {}, "layout": layout,
            "observable": [[e, [int(x) for x in i], float(np.real(c))]
                           for e, i, c in observable.to_sparse_list()],
            "aristas": aristas(backend),
            "opciones": {"num_randomizations": num_randomizations,
                         "shots": program.shots, "escalas": escalas, "x_pulse_type": X_PULSE_TYPE}}
    for c, boxed in circuitos.items():
        if layout_desde_medidas(boxed) != layout:
            raise ValueError(f"{c}: las medidas del circuito encajonado no siguen layout=")
        canon = qubits_canonicos(boxed)
        base = _bases(observable, layout, canon)
        plantilla, samplex = _plantilla_y_samplex(boxed, backend)
        meta["items"][c] = {etiqueta: _anadir_item(program, plantilla, samplex, base, escala,
                                                   num_randomizations)
                            for etiqueta, escala in escalas.items()}
        gamma = 1.0
        if con_gamma:
            gamma = float(gamma_from_noisy_boxes(modelo, map_modifier_ref_to_ref(boxed)))
        meta["gamma"][c] = gamma
        meta["plantillas"][c] = circuito_a_texto(plantilla)
        meta["canonicos"][c] = canon
    return meta


def _llamar(datum, rev_v, mascara, trex, gamma, rebanada=slice(None)):
    signos = datum.get("pauli_signs", None)
    return executor_expectation_values(
        datum["meas"][rebanada], rev_v, None, avg_axis=0,
        measurement_flips=datum["measurement_flips.meas"][rebanada],
        pauli_signs=None if signos is None else signos[rebanada],
        postselect_mask=None if mascara is None else mascara[rebanada],
        rescale_factors=trex,
        gamma_factor=gamma,
    )[0]


def _valor(datum, rev_v, mascara, trex, gamma):
    """INTERFAZ v2: "valor" con todas las aleatorizaciones; "error" = desviación típica entre
    aleatorizaciones / √(aleatorizaciones usadas); "error_executor" = la de executor_expectation_values."""
    media, varianza = _llamar(datum, rev_v, mascara, trex, gamma)
    n = datum["meas"].shape[0]
    por_aleat = []
    for r in range(n):
        v = float(np.real(_llamar(datum, rev_v, mascara, trex, gamma, slice(r, r + 1))[0]))
        if np.isfinite(v):
            por_aleat.append(v)
    usadas = len(por_aleat)
    error = float(np.std(por_aleat, ddof=1) / np.sqrt(usadas)) if usadas >= 2 else float("nan")
    return {"valor": float(np.real(media)), "error": error,
            "error_executor": float(np.sqrt(np.real(varianza))), "aleatorizaciones_usadas": usadas}


def _posprocesar(resultado_programa, metadatos, resultado_aprendizaje, etiqueta_principal):
    mapa_medida = resultado_aprendizaje[-1].to_pauli_lindblad_map()
    salida = {"estrategia": metadatos["estrategia"], "variantes": {}}
    layout = metadatos["layout"]
    if mapa_medida.num_qubits != len(layout):
        raise ValueError(f"El último resultado del aprendizaje tiene {mapa_medida.num_qubits} qubits; "
                         f"se esperaba la caja de medida ({len(layout)})")
    obs_v = SparsePauliOp.from_sparse_list(
        [(e, i, coef) for e, i, coef in metadatos["observable"]], num_qubits=len(layout))
    for c in CIRCUITOS:
        if c not in metadatos["items"]:
            salida[c] = None  # ese circuito no se lanzó
            continue
        canon = metadatos["canonicos"][c]
        obs_c = map_observable_virtual_to_canonical(obs_v, layout, canon)
        _, rev_c = get_measurement_bases(obs_c)
        _, rev_v = get_measurement_bases(obs_v)
        trex = trex_factors(mapa_medida, rev_c)
        plantilla = texto_a_circuito(metadatos["plantillas"][c])
        ps = PostSelector.from_circuit(circuit=plantilla, coupling_map=metadatos["aristas"])
        for etiqueta, indice in metadatos["items"][c].items():
            datum = resultado_programa[indice]
            gamma = metadatos["gamma"][c] if etiqueta == "mitigado" else 1.0
            for ps_nombre in ("node", "edge"):
                mascara = ps.compute_mask(datum, strategy=ps_nombre)
                for trex_nombre, factores in (("trex", trex), ("sin_trex", None)):
                    clave = f"{c}/{etiqueta}/{ps_nombre}/{trex_nombre}"
                    salida["variantes"][clave] = _valor(datum, rev_v, mascara, factores, gamma)
            salida["variantes"][f"{c}/{etiqueta}/sin_postsel/sin_trex"] = _valor(
                datum, rev_v, None, None, gamma)
        salida[c] = salida["variantes"][f"{c}/{etiqueta_principal}"]
    return salida


# ----------------------------------------------------------------------------------------------
# Pipelines sustitutos con la interfaz de src/slc/pipeline.py y src/pna/pipeline.py
# ----------------------------------------------------------------------------------------------


class SLCSustituto:
    """PEC completo (todas las noise_scales a −1) más un elemento sin mitigar por circuito."""

    NOMBRE = "SLC (SUSTITUTO: PEC completo)"
    # Principal: el criterio por defecto del laboratorio SLC (post-selección "node" + TREX).
    PRINCIPAL = "mitigado/node/trex"

    @staticmethod
    def preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones):
        # Modo lote v2: incluir_sin_mitigar=False quita el elemento sin mitigar, como en src/slc.
        escalas = ({"mitigado": -1.0, "sin_mitigar": 0.0} if opciones.pop("incluir_sin_mitigar", True)
                   else {"mitigado": -1.0})
        return _preparar(SLCSustituto.NOMBRE, escalas, program,
                         boxed_circuit, observable_isa, modelo, backend, con_gamma=True,
                         **opciones)

    @staticmethod
    def posprocesar(resultado_programa, metadatos, resultado_aprendizaje):
        return _posprocesar(resultado_programa, metadatos, resultado_aprendizaje,
                            SLCSustituto.PRINCIPAL)


class PNASustituto:
    """Sin PNA real: noise_scales a 0 y observable original (solo prueba el cableado). Dos elementos
    por circuito, «mitigado» y «sin_mitigar», como pide INTERFAZ v2 (aquí son iguales)."""

    NOMBRE = "PNA (SUSTITUTO: sin mitigar de compuerta)"
    PRINCIPAL = "mitigado/node/trex"

    @staticmethod
    def preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones):
        return _preparar(PNASustituto.NOMBRE, {"mitigado": 0.0, "sin_mitigar": 0.0}, program,
                         boxed_circuit, observable_isa, modelo, backend, con_gamma=False,
                         **opciones)

    @staticmethod
    def posprocesar(resultado_programa, metadatos, resultado_aprendizaje):
        return _posprocesar(resultado_programa, metadatos, resultado_aprendizaje,
                            PNASustituto.PRINCIPAL)
