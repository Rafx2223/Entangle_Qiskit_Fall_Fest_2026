"""Figura: curva sesgo–varianza de PNA en HARDWARE (ibm_kingston, Executor dc5i7sanj2vs73dlie1g).

Datos: resultados/pna/qpu/posprocesado_dc5i7sanj2vs73dlie1g.json (PNA) y, como referencia en el mismo
chip, SLC del lote rafa_2 (resultados/qpu/lote/rafa_2/posprocesado_20261128_172351.json, Executor
dc5funthdvas73br3q30). Sin exacto: son datos de hardware (regla 3).
Salida: resultados/pna/figuras/b6_curva_hw.png
"""

import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[2]
PNA = RAIZ / "resultados" / "pna" / "qpu" / "posprocesado_dc5i7sanj2vs73dlie1g.json"
SLC = RAIZ / "resultados" / "qpu" / "lote" / "rafa_2" / "posprocesado_20261128_172351.json"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pna = json.loads(PNA.read_text(encoding="utf-8"))["resultado"]["sin_trex"]
    slc = json.loads(SLC.read_text(encoding="utf-8"))["resultados"]["SLC"]["variantes"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
    for ax, circ, titulo in ((axs[0], "espejo_corto", "Espejo corto (ideal 1)"), (axs[1], "circuit", "circuit")):
        var = pna["variantes"][circ]
        ks = sorted(int(k) for k in var["por_K"])
        for est, estilo, nombre in (("node", "o-", "PNA node"), ("edge", "s--", "PNA edge")):
            vals = [var["por_K"][str(k)][f"{est}_sin_trex"]["valor"] for k in ks]
            errs = [var["por_K"][str(k)][f"{est}_sin_trex"]["error"] for k in ks]
            ax.errorbar(ks, vals, yerr=errs, fmt=estilo, capsize=3, label=f"{nombre} (sin TREX)")
        for clave, color, nombre in (("edge_trex", "tab:green", "SLC edge+TREX"),
                                     ("node_sin_trex", "tab:purple", "SLC node (sin TREX)")):
            v, e = slc[circ][clave]["valor"], slc[circ][clave]["error"]
            ax.axhspan(v - e, v + e, color=color, alpha=0.15)
            ax.axhline(v, color=color, lw=1, label=f"{nombre}: {v:.3f} ± {e:.3f}")
        sm = var["sin_mitigar"]
        ax.axhline(sm["valor"], color="gray", ls=":", label=f"sin mitigar (corrida PNA): {sm['valor']:.3f}")
        if circ == "espejo_corto":
            ax.axhline(1.0, color="k", lw=1.2, label="ideal")
        ax.set_xscale("log")
        ax.set_xlabel("K' = nº de términos mayores de Õ medidos (escala log)")
        ax.set_ylabel("⟨Z₆Z₇⟩ (adimensional)")
        ax.set_title(titulo)
        ax.legend(fontsize=7)
    fig.suptitle("PNA en ibm_kingston: sesgo–varianza frente al nº de términos medidos "
                 "(Executor dc5i7sanj2vs73dlie1g; SLC: dc5funthdvas73br3q30)", fontsize=10)
    fig.tight_layout()
    salida = RAIZ / "resultados" / "pna" / "figuras" / "b6_curva_hw.png"
    fig.savefig(salida, dpi=130)
    print("guardado:", salida.relative_to(RAIZ))


if __name__ == "__main__":
    main()
