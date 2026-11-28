"""Junta los bloques de `circuit` (15 qubits, SLC, 8192 × 1 repartido en 4 × 2048) y el sin mitigar.

Los 4 bloques mitigados tienen el mismo tamaño y el mismo γ, así que el estimador combinado es la
media de los 4 valores y su error √(Σ σ_i²)/4 (equivale a la barra por aleatorización con las 8192).
No simula nada. El exacto solo se usa para el |error| de calibración (regla 3).

Uso:  .venv\\Scripts\\python.exe src\\slc\\juntar_circuit.py
"""

import datetime
import json
import math
import pathlib
import sys

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

from comun.referencia import cargar_referencia  # noqa: E402

RES = _SRC.parent / "resultados" / "slc"
SEMILLAS = (2001, 2002, 2003, 2004)
A3 = {"valor": 0.6162, "error": 0.0021}  # circuit sin mitigar, circuito compacto (resultados/comun/inyeccion_FakeTorino.json)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bloques = []
    for s in SEMILLAS:
        d = json.loads((RES / f"15q_circuit_s{s}_2048x1.json").read_text(encoding="utf-8"))
        p = d["principal"]
        bloques.append({"semilla": s, "valor": p["valor"], "error": p["error"],
                        "error_executor": p["error_executor"], "n": p["n_aleatorizaciones_usadas"],
                        "gamma": p["gamma"], "segundos_executor": d["segundos_executor"]})
        print(f"bloque s{s}: {p['valor']:.4f} ± {p['error']:.4f} ({p['n_aleatorizaciones_usadas']} aleat.)")
    assert len({b["n"] for b in bloques}) == 1 and len({round(b["gamma"], 12) for b in bloques}) == 1
    valor = sum(b["valor"] for b in bloques) / len(bloques)
    error = math.sqrt(sum(b["error"] ** 2 for b in bloques)) / len(bloques)
    vals = [b["valor"] for b in bloques]
    media = sum(vals) / len(vals)
    desv = math.sqrt(sum((v - media) ** 2 for v in vals) / (len(vals) - 1))
    sin = json.loads((RES / "15q_circuit_s2005_2048x1_sin.json").read_text(encoding="utf-8"))["variantes"]["sin_mitigar"]
    exacto = cargar_referencia()["circuit"]
    err_slc, err_sin = abs(valor - exacto), abs(sin["valor"] - exacto)
    dif_a3 = abs(sin["valor"] - A3["valor"]) / math.hypot(sin["error"], A3["error"])
    print(f"SLC combinado (4 × 2048 = {4 * bloques[0]['n']}): {valor:.4f} ± {error:.4f} | desv. entre bloques "
          f"{desv:.4f} | |error| calibración {err_slc:.4f} = {err_slc / error:.2f} σ")
    print(f"sin mitigar (2048): {sin['valor']:.4f} ± {sin['error']:.4f} | |error| calibración {err_sin:.4f}")
    print(f"comparación con A3 (sin mitigar, circuito compacto {A3['valor']} ± {A3['error']}): "
          f"diferencia {dif_a3:.2f} σ")
    salida = {"AVISO": "Simulación con el modelo de A3 inyectado. El exacto solo se usa para |error| (regla 3).",
              "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "bloques": bloques, "slc": {"valor": valor, "error": error, "desv_entre_bloques": desv,
                                          "aleatorizaciones": 4 * bloques[0]["n"], "gamma": bloques[0]["gamma"],
                                          "abs_error_calibracion": err_slc},
              "sin_mitigar": {**sin, "abs_error_calibracion": err_sin},
              "comparacion_A3_sin_mitigar_sigmas": dif_a3}
    ruta = RES / "15q_circuit_combinado.json"
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(_SRC.parent))


if __name__ == "__main__":
    main()
