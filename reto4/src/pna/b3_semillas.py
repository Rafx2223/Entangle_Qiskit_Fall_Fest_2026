"""Resumen de las semillas de B3 (resultados/pna/b3_15q_<elemento>_s<semilla>.json).

Media, barra combinada (√Σσ²/n), dispersión entre semillas (desv. típica, ddof=1) y distancia al
exacto (solo calibrar) en unidades de la barra combinada.
Salida: resultados/pna/b3_semillas.json
"""

import json
import pathlib
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SEMILLAS = (1234, 1235, 1236)
salida = {}
for elem in ("espejo_corto", "circuit"):
    for clave in ("principal", "sin_mitigar"):
        vals, errs = [], []
        for s in SEMILLAS:
            d = json.loads((RAIZ / "resultados" / "pna" / f"b3_15q_{elem}_s{s}.json").read_text(encoding="utf-8"))
            p = d["principal"] if clave == "principal" else d["variantes"]["sin_mitigar"]
            vals.append(p["valor"])
            errs.append(p["error"])
            exacto = d["exacto_calibracion"]
        vals, errs = np.array(vals), np.array(errs)
        media = float(vals.mean())
        barra = float(np.sqrt((errs ** 2).sum()) / len(vals))
        r = {"valores": vals.tolist(), "errores": errs.tolist(), "media": media, "barra_combinada": barra,
             "dispersion_semillas": float(vals.std(ddof=1)), "exacto_calibracion": exacto,
             "error_abs": abs(media - exacto), "sigmas": abs(media - exacto) / barra}
        salida[f"{elem}_{'pna' if clave == 'principal' else 'sin_mitigar'}"] = r
        print(f"{elem} {clave}: valores {np.round(vals, 4).tolist()} → media {media:.4f} ± {barra:.4f} "
              f"(dispersión {r['dispersion_semillas']:.4f}); exacto {exacto:.4f}: |error| {r['error_abs']:.4f} "
              f"= {r['sigmas']:.2f} σ")
(RAIZ / "resultados" / "pna" / "b3_semillas.json").write_text(json.dumps(salida, indent=1), encoding="utf-8")
print("guardado: resultados/pna/b3_semillas.json")
