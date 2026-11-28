"""B4 reducido (instrucción del integrador, 28/11 15:02): barrido de max_obs_terms, solo CPU.

max_err_terms = 1000 fijo (valor de B3); max_obs_terms en 1000, 10 000 y 50 000 (AGENTE.md, B4).
Para el espejo corto y `circuit`: tiempo de la propagación, nº de términos, ‖Õ‖₁, coeficiente de Z6Z7,
fracción diagonal en Z y peso X/Y del top 10 (pna.pipeline.observable_pna).
Uso:  .venv\\Scripts\\python.exe src\\pna\\b4_barrido.py
Salida: resultados/pna/b4_barrido_max_obs.json
"""

import datetime
import json
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

from qiskit_ibm_runtime.fake_provider import FakeTorino  # noqa: E402

from comun.modelo_ruido_io import cargar_modelo  # noqa: E402
from comun.preparacion import elegir_layout, encajonar, observable_isa, transpilar  # noqa: E402
from pna.pipeline import OPCIONES_PNA, observable_pna  # noqa: E402
from problema import build_problem  # noqa: E402
from slc.pipeline import espejo_corto  # noqa: E402

RAIZ = _SRC.parent
VALORES = (1000, 10_000, 50_000)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    backend = FakeTorino()
    circuit, _, obs = build_problem()
    modelo, meta_modelo = cargar_modelo(RAIZ / "resultados" / "comun" / "modelo_ruido_FakeTorino.json")
    layout = elegir_layout(backend, circuit)
    assert layout == meta_modelo["layout"]
    obs_isa = observable_isa(obs, layout, backend.num_qubits)
    filas = []
    for nombre, qc in (("espejo_corto", espejo_corto()), ("circuit", circuit)):
        boxed, _ = encajonar(transpilar(qc, backend, layout))
        for max_obs in VALORES:
            o = {**OPCIONES_PNA, "max_err_terms": 1000, "max_obs_terms": max_obs}
            virt, diag, s = observable_pna(boxed, obs_isa, modelo, layout, o)
            zz = float(next(c.real for p, c in zip(virt.paulis, virt.coeffs) if p.to_label() == "IIIIIIIZZIIIIII"))
            fila = {"elemento": nombre, "max_err_terms": 1000, "max_obs_terms": max_obs, "coef_Z6Z7": zz,
                    "norma1_diagonal_z": float(abs(diag.coeffs).sum()),
                    **{k: v for k, v in s.items() if k != "top10"}}
            filas.append(fila)
            print(f"{nombre} obs={max_obs}: {s['segundos_pna']:.1f} s, {s['terminos']} términos, "
                  f"‖Õ‖₁ {s['norma1']:.4f}, Z6Z7 {zz:.5f}, diag Z {s['terminos_diagonales_z']} "
                  f"({s['fraccion_norma1_diagonal_z']:.1%}, ‖·‖₁ {fila['norma1_diagonal_z']:.4f}), "
                  f"X/Y top10 {s['fraccion_xy_top10']:.2%}", flush=True)
    datos = {"fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             "backend": "FakeTorino", "layout": layout, "num_processes": OPCIONES_PNA["num_processes"],
             "inject_noise_before": False, "filas": filas}
    ruta = RAIZ / "resultados" / "pna" / "b4_barrido_max_obs.json"
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), flush=True)


if __name__ == "__main__":
    main()
