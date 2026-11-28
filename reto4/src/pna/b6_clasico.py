"""B6, parte clásica: Õ con el modelo real (Kingston o Fez), bases y fracción de ‖Õ‖₁ sin medir por K.

Uso:  .venv\\Scripts\\python.exe src\\pna\\b6_clasico.py <kingston|fez>
Para el espejo corto y `circuit`, y K = 10, 30, 100:
  - bases de get_measurement_bases(top K)
  - fracción de ‖Õ‖₁ sin medir si se miden SOLO los K términos
  - fracción sin medir si además se aprovechan los términos de Õ diagonales en alguna de esas bases
    (salen de los mismos disparos)
Salida: resultados/pna/b6_clasico_<backend>.json
"""

import json
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402
from qiskit_addon_utils.exp_vals.measurement_bases import get_measurement_bases  # noqa: E402
from qiskit_ibm_runtime.fake_provider import FakeFez, FakeKingston  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import encajonar, observable_isa, transpilar  # noqa: E402
from pna.pipeline import OPCIONES_PNA, observable_pna  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent
BACKENDS = {"kingston": (FakeKingston, "modelo_ruido_ibm_kingston_20261128.json"),
            "fez": (FakeFez, "modelo_ruido_ibm_fez_20261128.json")}


def cubiertos(virt, bases):
    """Máscara de términos de virt medibles con alguna de las bases.

    Las bases de get_measurement_bases son arrays uint8 por qubit (índice = qubit virtual) con
    I=0, Z=1, X=2, Y=3 (comprobado con un ejemplo). Un término se mide con una base si en cada qubit
    donde no es I coincide con la base (un I de la base no mide ese qubit)."""
    z, x = virt.paulis.z, virt.paulis.x
    codigo = np.where(z & ~x, 1, 0) + np.where(x & ~z, 2, 0) + np.where(x & z, 3, 0)
    mask = np.zeros(len(virt), dtype=bool)
    for b in bases:
        ok = np.all((codigo == 0) | (codigo == np.asarray(b)[None, :]), axis=1)
        mask |= ok
    return mask


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    clave = sys.argv[1]
    clase, archivo = BACKENDS[clave]
    backend = clase()
    circuit, _, obs = build_problem()
    modelo, meta = cargar_modelo(RAIZ / "resultados" / "comun" / archivo)
    layout = [int(q) for q in meta["layout"]]
    obs_isa = observable_isa(obs, layout, backend.num_qubits)
    salida = {"backend": clave, "layout": layout, "circuitos": {}}
    for nombre, qc in (("espejo_corto", espejo_corto()), ("circuit", circuit)):
        boxed, _ = encajonar(transpilar(qc, backend, layout))
        virt, diag, s = observable_pna(boxed, obs_isa, modelo, layout, dict(OPCIONES_PNA))
        coef = np.abs(virt.coeffs)
        norma = coef.sum()
        orden = np.argsort(coef)[::-1]
        filas = []
        for k in (10, 30, 100, 150, 200, 300):
            top = virt[orden[:k]]
            bases, _ = get_measurement_bases(top)
            libres = cubiertos(virt, bases)
            filas.append({"K": k, "bases": len(bases),
                          "frac_sin_medir_solo_topK": float(1 - coef[orden[:k]].sum() / norma),
                          "terminos_cubiertos_por_bases": int(libres.sum()),
                          "frac_sin_medir_con_libres": float(1 - coef[libres].sum() / norma),
                          "norma1_medida_con_libres": float(coef[libres].sum())})
        r = {k: v for k, v in s.items() if k != "top10"} | {"top10": s["top10"], "por_K": filas}
        salida["circuitos"][nombre] = r
        print(nombre, f"‖Õ‖₁ {norma:.4f}, propagación {s['segundos_pna']:.1f} s, X/Y top10 "
              f"{s['fraccion_xy_top10']:.1%}", flush=True)
        for f in filas:
            print("   ", f, flush=True)
    ruta = RAIZ / "resultados" / "pna" / f"b6_clasico_{clave}.json"
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), flush=True)


if __name__ == "__main__":
    main()
