"""A5 reducido: gráfica γ² frente al sesgo acotado y tabla CALCULADA de aleatorizaciones necesarias.

No simula nada: lee resultados/slc/barrido_bias_*.json y resultados/slc/15q_*_8192x1*.json /
15q_circuit_s200?_2048x1.json.

Tabla: con 1 disparo por aleatorización, la barra es σ/√k (σ = desviación típica de los estimadores
por aleatorización). σ se saca de las ejecuciones hechas: σ = error × √(aleatorizaciones usadas).
k(e) = (σ/e)². Es una PREDICCIÓN, no una convergencia medida (los JSON no guardan datos por
aleatorización).

Uso:  .venv\\Scripts\\python.exe src\\slc\\figuras_a5.py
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

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = _SRC.parent
RES = RAIZ / "resultados" / "slc"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    # --- gráfica γ² frente al sesgo acotado ---
    fig, ax = plt.subplots(figsize=(7, 4.5))
    estilos = {60: dict(ls="-", marker="o"), 300: dict(ls="--", marker="x", ms=9)}
    colores = {"circuit": "tab:blue", "espejo_corto": "tab:orange", "espejo": "tab:green"}
    barridos = {}
    for ruta in sorted(RES.glob("barrido_bias_*_t*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        barridos[(d["circuito"], d["timeout"])] = d
        xs = [f["sesgo_acotado"] for f in d["barrido"]]
        ys = [f["gamma2"] for f in d["barrido"]]
        ax.plot(xs, ys, color=colores[d["circuito"]], label=f"{d['circuito']}, timeout {d['timeout']} s",
                **estilos.get(d["timeout"], {}))
    ax.set_xlabel("sesgo acotado por SLC (adimensional, cota de |⟨Z6Z7⟩ sesgado − ideal|)")
    ax.set_ylabel("γ² (factor de disparos sobre un estimador sin mitigar)")
    ax.set_title("SLC, FakeTorino + modelo de A3: coste frente a sesgo\n"
                 "bias_tolerance = 0; 0,001; 0,01; 0,03; 0,1")
    ax.axvline(0.001, color="grey", lw=0.8, ls=":", label="|error| 0,001 (100 puntos)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    (RES / "figuras").mkdir(parents=True, exist_ok=True)
    ruta_fig = RES / "figuras" / "a5_gamma2_frente_sesgo.png"
    fig.tight_layout()
    fig.savefig(ruta_fig, dpi=150)
    print("figura:", ruta_fig.relative_to(RAIZ))

    # --- tabla calculada de aleatorizaciones ---
    fuentes = {"espejo_corto": ["15q_espejo_corto_s1234_8192x1.json"],
               "espejo": ["15q_espejo_s1235_8192x1.json", "15q_espejo_s1236_8192x1.json"],
               "circuit": [f"15q_circuit_s{s}_2048x1.json" for s in (2001, 2002, 2003, 2004)]}
    tabla = {}
    for nombre, archivos in fuentes.items():
        sigmas, usados = [], []
        for a in archivos:
            ruta = RES / a
            if not ruta.exists():
                continue
            d = json.loads(ruta.read_text(encoding="utf-8"))
            p = d["principal"]
            sigmas.append(p["error"] * math.sqrt(p["n_aleatorizaciones_usadas"]))
            usados.append(a)
        if not sigmas:
            continue
        sigma = sum(sigmas) / len(sigmas)
        tabla[nombre] = {"sigma_por_aleatorizacion": sigma, "fuentes": usados,
                         "gamma": json.loads((RES / usados[0]).read_text(encoding="utf-8"))["principal"]["gamma"],
                         "k_error_0_02": math.ceil((sigma / 0.02) ** 2),
                         "k_error_0_01": math.ceil((sigma / 0.01) ** 2)}
        t = tabla[nombre]
        print(f"{nombre}: γ {t['gamma']:.3f}, σ por aleatorización {sigma:.3f} -> k(0,02) = {t['k_error_0_02']}, "
              f"k(0,01) = {t['k_error_0_01']}  ({len(usados)} ejecuciones)")
    salida = {"fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "nota": "PREDICCIÓN k = (σ/e)², con 1 disparo por aleatorización; no es una convergencia medida.",
              "tabla": tabla,
              "barrido_resumen": {f"{c}_t{t}": d["barrido"] for (c, t), d in barridos.items()}}
    ruta = RES / "a5_resumen.json"
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ))


if __name__ == "__main__":
    main()
