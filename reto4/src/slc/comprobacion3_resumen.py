"""A7 · resumen de la comprobación 3: C, M, C/M y el criterio del integrador (fijado antes de ver datos).

R = C/M, σ(R) = |R|·√((σC/C)² + (σM/M)²) (C y M son ejecuciones independientes).
Criterio «no empeora»: para cada s ≠ 1, |R − exacto| ≤ |C − exacto| + σ(R).
Control s = 1: C y R compatibles con el exacto a 2σ (la convención de este informe).
El exacto (Statevector) es SOLO para calibrar en simulación (regla 3).

Uso: .venv\\Scripts\\python.exe src\\slc\\comprobacion3_resumen.py
Salida: resultados/slc/comprobacion3/resumen.json (si existe, resumen_v2.json, ...)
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

CARPETA = _SRC.parent / "resultados" / "slc" / "comprobacion3"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    datos = {}
    for ruta in sorted(CARPETA.glob("c3_*_4096x1_semilla*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        datos[(d["factor_s_modelo_mitigacion"], d["elemento"])] = (d, ruta.name)
    filas = []
    for s in sorted({k[0] for k in datos}):
        if (s, "circuit") not in datos or (s, "espejo_corto") not in datos:
            print(f"s = {s}: falta {'circuit' if (s, 'circuit') not in datos else 'espejo_corto'}")
            continue
        (dc, fc), (dm, fm) = datos[(s, "circuit")], datos[(s, "espejo_corto")]
        c, sc = dc["valor"]["valor"], dc["valor"]["error"]
        m, sm = dm["valor"]["valor"], dm["valor"]["error"]
        ex = dc["exacto_calibracion"]
        r = c / m
        sr = abs(r) * math.hypot(sc / c, sm / m)
        f = {"s": s, "C": c, "sigma_C": sc, "M": m, "sigma_M": sm, "C_sobre_M": r, "sigma_C_sobre_M": sr,
             "exacto_calibracion": ex, "err_C": abs(c - ex), "err_C_sigmas": abs(c - ex) / sc,
             "err_R": abs(r - ex), "err_R_sigmas": abs(r - ex) / sr,
             "err_M_sigmas": abs(m - 1) / sm,
             "gamma_C": dc["metadatos"]["circuitos"]["circuit"]["gamma"],
             "gamma_M": dm["metadatos"]["circuitos"]["espejo_corto"]["gamma"],
             "archivos": [fc, fm]}
        if s == 1.0:
            f["control_C_compatible_2sigma"] = f["err_C_sigmas"] <= 2
            f["control_R_compatible_2sigma"] = f["err_R_sigmas"] <= 2
        else:
            f["no_empeora"] = f["err_R"] <= f["err_C"] + sr
        filas.append(f)
        print(f"s={s:.1f}  C {c:.4f}±{sc:.4f}  M {m:.4f}±{sm:.4f}  C/M {r:.4f}±{sr:.4f}  "
              f"|C−ex| {f['err_C']:.4f} ({f['err_C_sigmas']:.2f}σ)  |C/M−ex| {f['err_R']:.4f} "
              f"({f['err_R_sigmas']:.2f}σ)  "
              + (f"no_empeora={f['no_empeora']}" if s != 1.0 else
                 f"control C {f['control_C_compatible_2sigma']} R {f['control_R_compatible_2sigma']}"))
    salida = {"AVISO": "Simulación; el exacto es solo para calibrar (regla 3).",
              "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "criterio": "s≠1: |C/M − exacto| ≤ |C − exacto| + σ(C/M); s=1: C y C/M a ≤ 2σ del exacto",
              "propagacion": "σ(C/M) = |C/M|·√((σC/C)² + (σM/M)²)", "filas": filas}
    ruta = CARPETA / "resumen.json"
    k = 2
    while ruta.exists():
        ruta = CARPETA / f"resumen_v{k}.json"
        k += 1
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.name)


if __name__ == "__main__":
    main()
