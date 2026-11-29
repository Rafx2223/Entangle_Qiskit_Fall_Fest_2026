"""F8 · Prueba de deriva: sesgo del hermano π (exacto 1) en cada cuenta, «entonces», A (mismo modelo, ahora) y
B (modelo nuevo, ahora). Uso: python figura_deriva.py <ruta reto4> <salida.png>"""
import glob
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

R = (sys.argv[1] if len(sys.argv) > 1 else ".").rstrip("/") + "/"
OUT = sys.argv[2] if len(sys.argv) > 2 else "f8_deriva.png"
VAR = "edge_trex"
AZUL, NAR, TINTA = "#1a73e8", "#e8710a", "#202124"
plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200,
                     "axes.titlesize": 15, "axes.titleweight": "bold", "axes.titlelocation": "left"})
coma = lambda v, d=3: f"{v:.{d}f}".replace(".", ",").replace("-", "−")  # noqa: E731


def pi(lote, clave="HERMANOS"):
    fs = sorted(glob.glob(R + f"resultados/qpu/lote/{lote}/posprocesado_*.json"))
    h = json.load(open(fs[-1]))["resultados"][clave]["hermano_pi"]
    v = h["variantes"][VAR]
    return v["valor"] - 1.0, v["error"]


fig, ax = plt.subplots(figsize=(11, 6))
etq = ["09:25\n(aprendizaje 1, Executor 1)", "~09:55 · A\n(mismo aprendizaje, Executor nuevo)", "~10:00 · B\n(aprendizaje nuevo, Executor nuevo)"]
for r, col, nombre in (("1", AZUL, "cuenta4 · cadena [57…128]"), ("2", NAR, "cuenta5 · cadena [15…93]")):
    pts = [pi(f"inyeccion_{r}"), pi(f"deriva_a{r}"), pi(f"deriva_b{r}")]
    xs = [i + (0.08 if r == "2" else -0.08) for i in range(3)]
    ax.errorbar(xs, [p[0] for p in pts], yerr=[p[1] for p in pts], fmt="o-", color=col, ms=10, capsize=5, lw=1.5, label=nombre)
    for x, p in zip(xs, pts):
        ax.annotate(coma(p[0]), (x, p[0]), xytext=(12, -4), textcoords="offset points", fontsize=11, color=col)
ax.axhline(0, color=TINTA, lw=1)
ax.set_xticks(range(3), etq)
ax.set_ylabel("sesgo del hermano π mitigado (valor − 1)")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: coma(v)))
ax.set_title("¿De dónde viene el error del modelo? Hermano π (exacto 1), misma cadena")
ax.legend(frameon=False, loc="best")
fig.tight_layout()
fig.savefig(OUT)
print("guardada", OUT)
