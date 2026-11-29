"""F7 · Prueba final (29/11 mañana): (a) sesgo de cada hermano en las dos ejecuciones nuevas; (b) V_K frente a V_L."""
import glob
import json
import math
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

R = (sys.argv[1] if len(sys.argv) > 1 else ".").rstrip("/") + "/"
OUT = sys.argv[2]
E = 0.6953125
VAR = "edge_trex"
AZUL, NAR, VERDE, GRIS, TINTA = "#1a73e8", "#e8710a", "#188038", "#5f6368", "#202124"
plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200,
                     "axes.titlesize": 15, "axes.titleweight": "bold", "axes.titlelocation": "left"})
coma = lambda v, d=3: f"{v:.{d}f}".replace(".", ",").replace("-", "−")  # noqa: E731
FMT = FuncFormatter(lambda v, _: coma(v))

lotes = []
for n in ("inyeccion_1", "inyeccion_2"):
    r = json.load(open(sorted(glob.glob(R + f"resultados/qpu/lote/{n}/posprocesado_*.json"))[-1]))["resultados"]
    H = r["HERMANOS"]
    c = r["SLC"]["variantes"]["circuit"][VAR]
    s = {k: (H[k]["variantes"][VAR]["valor"] - H[k]["exacto"], H[k]["variantes"][VAR]["error"]) for k in H}
    bK = (s["hermano_3pi16"][0] + s["hermano_5pi16"][0]) / 2
    sbK = 0.5 * math.hypot(s["hermano_3pi16"][1], s["hermano_5pi16"][1])
    m0, m1 = H["hermano_pi2"]["variantes"][VAR], H["hermano_pi"]["variantes"][VAR]
    a = m1["valor"] - m0["valor"]
    vl = (c["valor"] - m0["valor"]) / a
    svl = math.sqrt((c["error"] / a) ** 2 + ((vl - 1) * m0["error"] / a) ** 2 + (vl * m1["error"] / a) ** 2)
    lotes.append({"n": n, "s": s, "C": (c["valor"], c["error"]), "VK": (c["valor"] - bK, math.hypot(c["error"], sbK)),
                  "VL": (vl, svl)})

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [1.15, 1]})
etiquetas = [("hermano_3pi16", "3π/16"), ("hermano_5pi16", "5π/16"), ("hermano_pi2", "π/2\n(Clifford)"), ("hermano_pi", "π\n(Clifford)")]
for li, (L, col) in enumerate(zip(lotes, (AZUL, NAR))):
    xs = np.arange(4) + (li - 0.5) * 0.28
    a1.errorbar(xs, [L["s"][k][0] for k, _ in etiquetas], yerr=[L["s"][k][1] for k, _ in etiquetas], fmt="o", ms=9,
                capsize=4, color=col, label=L["n"].replace("_", " "))
a1.axhline(0, color=TINTA, lw=1)
a1.set_xticks(range(4), [e for _, e in etiquetas])
a1.set_ylabel("sesgo del hermano mitigado (valor − exacto)")
a1.yaxis.set_major_formatter(FMT)
pi = [L["s"]["hermano_pi"] for L in lotes]
z = abs(pi[0][0] - pi[1][0]) / math.hypot(pi[0][1], pi[1][1])
a1.annotate(f"{coma(pi[0][0])} frente a {coma(pi[1][0])}\n({z:.0f}σ de diferencia)", xy=(3, (pi[0][0] + pi[1][0]) / 2),
            xytext=(1.35, 0.016), fontsize=11, arrowprops=dict(arrowstyle="->", color=GRIS))
a1.set_title("El error del modelo cambia en cada ejecución")
a1.legend(frameon=False, loc="upper left")

for li, (L, col) in enumerate(zip(lotes, (AZUL, NAR))):
    for xi, (k, mk) in enumerate((("C", "o"), ("VK", "s"), ("VL", "D"))):
        x = xi + (li - 0.5) * 0.25
        a2.errorbar(x, L[k][0], yerr=L[k][1], fmt=mk, ms=9, capsize=4, color=col)
a2.axhline(E, color=TINTA, ls="--", lw=1.2)
a2.text(0.35, E + 0.0012, "exacto 0,6953 (solo referencia)", fontsize=10.5)
a2.set_xticks(range(3), ["sin corregir", "corregido con\ncercanos", "corregido con\nClifford"])
a2.yaxis.set_major_formatter(FMT)
a2.set_ylabel("⟨Z₆Z₇⟩")
a2.set_title("Clifford ≠ cercanos (C4 refutado, p = 0,012)")
fig.tight_layout()
fig.savefig(OUT)
print("guardada", OUT, round(z, 1))
