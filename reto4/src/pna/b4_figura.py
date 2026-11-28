"""Figura del barrido B4 (resultados/pna/b4_barrido_max_obs.json) -> resultados/pna/figuras/b4_max_obs.png"""

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[2]
d = json.loads((RAIZ / "resultados" / "pna" / "b4_barrido_max_obs.json").read_text(encoding="utf-8"))
fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
for elem, c in (("espejo_corto", "C0"), ("circuit", "C1")):
    f = [x for x in d["filas"] if x["elemento"] == elem]
    m = [x["max_obs_terms"] for x in f]
    ax[0].plot(m, [x["segundos_pna"] for x in f], "o-", c=c, label=elem)
    ax[1].plot(m, [x["norma1"] for x in f], "o-", c=c, label=f"{elem}: ‖Õ‖₁")
    ax[1].plot(m, [x["norma1_diagonal_z"] for x in f], "s--", c=c, label=f"{elem}: ‖Õ_Z‖₁ (medido)")
    ax[2].plot(m, [100 * x["fraccion_xy_top10"] for x in f], "o-", c=c, label=elem)
ax[2].axhline(5, c="k", ls=":", label="umbral 5 %")
for a, t in zip(ax, ("Tiempo de propagación (s, 4 procesos)", "Norma 1 del observable",
                     "Peso X/Y del top 10 (% de ‖Õ‖₁)")):
    a.set_xscale("log")
    a.set_xlabel("max_obs_terms (max_err_terms = 1000)")
    a.set_ylabel(t)
    a.legend(fontsize=7)
fig.suptitle("B4 · barrido de max_obs_terms (FakeTorino, modelo de A3, solo CPU)")
fig.tight_layout()
salida = RAIZ / "resultados" / "pna" / "figuras" / "b4_max_obs.png"
salida.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(salida, dpi=130)
print("guardado:", salida.relative_to(RAIZ))
