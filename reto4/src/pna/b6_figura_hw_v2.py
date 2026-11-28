"""Figura: PNA en HARDWARE (ibm_kingston), v1 y v2, frente al nº de términos medidos K'.

v1: Executor dc5i7sanj2vs73dlie1g, reprocesado con TREX corregido (posprocesado_..._v2.json).
v2: Executor dc5jbrmq4uuc73aad3k0 (configuración del tutorial adaptada).
Referencia: SLC en el mismo chip (lote rafa_2, Executor dc5funthdvas73br3q30). Sin exacto (regla 3).
Salida: resultados/pna/figuras/b6_curva_hw_v1_v2.png
"""

import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[2]
Q = RAIZ / "resultados" / "pna" / "qpu"
V1 = Q / "posprocesado_dc5i7sanj2vs73dlie1g_v2.json"
V2 = Q / "posprocesado_dc5jbrmq4uuc73aad3k0.json"
SLC = RAIZ / "resultados" / "qpu" / "lote" / "rafa_2" / "posprocesado_20261128_172351.json"


def curva(var, clave):
    ks = sorted(int(k) for k in var["por_K"])
    return ks, [var["por_K"][str(k)][clave]["valor"] for k in ks], [var["por_K"][str(k)][clave]["error"] for k in ks]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    v1 = json.loads(V1.read_text(encoding="utf-8"))["resultado"]["con_trex"]["variantes"]
    v2 = json.loads(V2.read_text(encoding="utf-8"))["resultado"]["con_trex"]["variantes"]
    slc = json.loads(SLC.read_text(encoding="utf-8"))["resultados"]["SLC"]["variantes"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6))
    for ax, circ, titulo in ((axs[0], "espejo_corto", "Espejo corto (ideal 1)"), (axs[1], "circuit", "circuit")):
        for var, clave, estilo, color, nombre in (
                (v2[circ], "node_trex", "o-", "tab:blue", "PNA v2 node + TREX"),
                (v2[circ], "edge_trex", "s--", "tab:cyan", "PNA v2 edge + TREX"),
                (v1[circ], "node_sin_trex", "^-", "tab:orange", "PNA v1 node sin TREX"),
                (v1[circ], "node_trex", "v:", "tab:red", "PNA v1 node + TREX")):
            ks, vals, errs = curva(var, clave)
            ax.errorbar(ks, vals, yerr=errs, fmt=estilo, color=color, capsize=3, label=nombre)
        v, e = slc[circ]["edge_trex"]["valor"], slc[circ]["edge_trex"]["error"]
        ax.axhspan(v - e, v + e, color="tab:green", alpha=0.15)
        ax.axhline(v, color="tab:green", lw=1, label=f"SLC edge+TREX (rafa_2): {v:.3f} ± {e:.3f}")
        if circ == "espejo_corto":
            ax.axhline(1.0, color="k", lw=1.2, label="ideal")
        ax.set_xscale("log")
        ax.set_xlabel("K' = nº de términos mayores de Õ medidos (escala log)")
        ax.set_ylabel("⟨Z₆Z₇⟩ (adimensional)")
        ax.set_title(titulo)
        ax.legend(fontsize=7)
    fig.suptitle("PNA en ibm_kingston: v1 (dc5i7sanj2vs73dlie1g) y v2 (dc5jbrmq4uuc73aad3k0) frente a SLC",
                 fontsize=10)
    fig.tight_layout()
    salida = RAIZ / "resultados" / "pna" / "figuras" / "b6_curva_hw_v1_v2.png"
    fig.savefig(salida, dpi=130)
    print("guardado:", salida.relative_to(RAIZ))


if __name__ == "__main__":
    main()
