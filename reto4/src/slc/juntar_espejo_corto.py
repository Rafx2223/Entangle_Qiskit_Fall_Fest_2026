"""Combina las 3 semillas del espejo corto (15 qubits, SLC, 8192 × 1 cada una). No simula nada.

Media de las 3, barra combinada √(Σσ_i²)/3 y dispersión (desv. típica, ddof=1) entre semillas.
Uso:  .venv\\Scripts\\python.exe src\\slc\\juntar_espejo_corto.py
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

RES = _SRC.parent / "resultados" / "slc"
SEMILLAS = (1234, 1235, 1236)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    filas = []
    for s in SEMILLAS:
        p = json.loads((RES / f"15q_espejo_corto_s{s}_8192x1.json").read_text(encoding="utf-8"))["principal"]
        filas.append({"semilla": s, "valor": p["valor"], "error": p["error"], "gamma": p["gamma"],
                      "n": p["n_aleatorizaciones_usadas"]})
        print(f"s{s}: {p['valor']:.4f} ± {p['error']:.4f}")
    vals = [f["valor"] for f in filas]
    media = sum(vals) / len(vals)
    barra = math.sqrt(sum(f["error"] ** 2 for f in filas)) / len(filas)
    desv = math.sqrt(sum((v - media) ** 2 for v in vals) / (len(vals) - 1))
    sig = abs(media - 1.0) / barra
    print(f"media {media:.4f} ± {barra:.4f} | desv. entre semillas {desv:.4f} | |media − 1| = "
          f"{abs(media - 1):.4f} = {sig:.2f} σ")
    salida = {"fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "circuito": "espejo corto 4 + 4 pasos, ideal 1", "semillas": filas,
              "media": media, "barra_combinada": barra, "desv_entre_semillas": desv,
              "distancia_a_1_sigmas": sig}
    ruta = RES / "15q_espejo_corto_combinado.json"
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(_SRC.parent))


if __name__ == "__main__":
    main()
