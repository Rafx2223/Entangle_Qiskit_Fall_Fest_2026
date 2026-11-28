"""Figura principal y tabla resumen: exacto vs simulación con ruido vs hardware (crudo y mitigado).

Solo LEE lo guardado en resultados/ (no ejecuta nada en hardware). Se regenera con:
    .venv/bin/python qpu/figura_principal.py
Salidas: resultados/figuras/fig_main.png (300 dpi), fig_main.pdf y resultados/figuras/summary.md

El valor exacto (statevector) se dibuja solo como referencia de la figura: ninguna decisión
(validez, regla, combinación) se toma con él; esas salen de combinar.py (regla fijada de antemano).
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "resultados"
SALIDA = RES / "figuras"
VARIANTE = "edge_trex"


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def ejecuciones_hardware():
    """Último posprocesado de cada executor real (los 'local-*' son pruebas en simulador)."""
    archivos = sorted((RES / "qpu").glob("posprocesado_*.json")) + sorted((RES / "qpu" / "lote").glob("*/posprocesado_*.json"))
    por_id = {}
    for ruta in archivos:
        d = leer(ruta)
        ex = d["jobs"].get("executor", {})
        jid = ex.get("job_id", "") if isinstance(ex, dict) else str(ex)
        if not jid or jid.startswith("local"):
            continue
        var = d["resultados"]["SLC"]["variantes"]
        nombre = ruta.parent.name if ruta.parent.parent.name == "lote" else "ejecución 1"
        por_id[jid] = {"id": jid, "nombre": nombre, "backend": ex.get("backend", "?"), "var": var, "ruta": ruta}
    return list(por_id.values())


def main():
    exacto = leer(RES / "comun" / "referencia_local.json")["exacto"]["circuit"]
    sim_crudo = leer(RES / "slc" / "15q_circuit_s2005_2048x1_sin.json")["variantes"]["sin_mitigar"]
    sim_slc = leer(RES / "slc" / "15q_circuit_combinado.json")["slc"]
    sim_espejo = leer(RES / "slc" / "15q_espejo_corto_combinado.json")
    ultimo_comb = sorted((RES / "qpu").glob("combinado_*.json"))[-1]
    comb = leer(ultimo_comb)
    validas = {f["executor"]: f["valida"] for f in comb.get("ejecuciones", [])} or None
    ventana = comb.get("ventana_espejo")

    ejec = ejecuciones_hardware()
    # validez: la de combinar.py (si el JSON no trae filas, se recalcula con la misma regla 2σ)
    for e in ejec:
        m = e["var"]["espejo_corto"][VARIANTE]
        e["z"] = abs(m["valor"] - 1) / m["error"]
        if not validas or e["id"] not in validas:
            raise SystemExit(f"{e['id']} no está en {ultimo_comb.name}: ejecuta antes qpu/combinar.py")
        e["valida"] = validas[e["id"]]
    ejec.sort(key=lambda e: e["var"]["circuit"][VARIANTE].get("valor"))  # orden estable cualquiera
    ejec.sort(key=lambda e: e["nombre"])

    plt.rcParams.update({"font.size": 12})
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 7), gridspec_kw={"width_ratios": [3, 2]})

    # PNA en hardware (agente B, otro método; no entra en el combinado). Por cada Executor, su posprocesado
    # más reciente y la variante que elige B: la de espejo corto más cerca de 1 (con o sin TREX, node).
    por_id = {}
    for ruta in sorted((RES / "pna" / "qpu").glob("posprocesado_*.json")):
        d = leer(ruta)
        jid = d["jobs"]["executor"]["job_id"]
        if jid not in por_id or d["fecha"] > por_id[jid]["fecha"]:
            por_id[jid] = d
    pna = []
    for jid, d in sorted(por_id.items(), key=lambda kv: kv[1]["fecha"]):
        r = min((v for k, v in d["resultado"].items() if k in ("con_trex", "sin_trex")), key=lambda x: abs(x["espejo_corto"]["valor"] - 1))
        pna.append({"id": jid, "backend": d["jobs"]["executor"]["backend"], "version": f"v{len(pna) + 1}",
                    "C": r["circuit"], "M": r["espejo_corto"], "variante": r["circuit"]["variante"]})
    etiquetas = ["sim. ruido\n(FakeTorino)"] + [f"{e['nombre']}\n({e['backend'].replace('ibm_', '')})" for e in ejec] + \
        [f"PNA {p['version']}\n({p['backend'].replace('ibm_', '')})" for p in pna] + ["COMBINADO\n(SLC)"]
    xs = list(range(len(etiquetas)))

    # --- panel izquierdo: <Z6Z7> del circuito ---
    ax.axhline(exacto, color="k", lw=1.5, label=f"exacto (statevector) = {exacto:.4f}")
    ax.axhline(sim_crudo["valor"], color="tab:gray", ls="--", lw=1.2, label="sim. ruido, sin mitigar")
    ax.errorbar(0, sim_crudo["valor"], sim_crudo["error"], fmt="s", color="tab:gray", capsize=4)
    ax.errorbar(0, sim_slc["valor"], sim_slc["error"], fmt="o", color="tab:purple", capsize=4, label="sim. ruido, SLC")
    primero = {"crudo": True, "sinps": True, "slc": True, "excl": True}
    for i, e in enumerate(ejec, start=1):
        v = e["var"]["circuit"]
        if "sin_mitigar" in v:
            ax.errorbar(i - 0.2, v["sin_mitigar"]["valor"], v["sin_mitigar"]["error"], fmt="s", color="tab:red",
                        capsize=4, label="hardware sin mitigar" if primero["crudo"] else None)
            primero["crudo"] = False
        ax.errorbar(i, v["sin_ps_trex"]["valor"], v["sin_ps_trex"]["error"], fmt="^", color="tab:orange", alpha=0.7,
                    capsize=4, label="hardware SLC+TREX, sin post-selección" if primero["sinps"] else None)
        primero["sinps"] = False
        m = v[VARIANTE]
        if e["valida"]:
            ax.errorbar(i + 0.2, m["valor"], m["error"], fmt="o", color="tab:blue", capsize=4,
                        label="SLC edge+TREX (válida)" if primero["slc"] else None)
            primero["slc"] = False
        else:
            ax.errorbar(i + 0.2, m["valor"], m["error"], fmt="o", mfc="white", color="tab:blue", capsize=4,
                        label="SLC edge+TREX (excluida por el espejo)" if primero["excl"] else None)
            primero["excl"] = False
    for k, p in enumerate(pna):
        ax.errorbar(len(ejec) + 1 + k, p["C"]["valor"], p["C"]["error"], fmt="P", ms=8, color="tab:brown",
                    capsize=4, label="PNA, variante elegida por B (otro método, fuera del combinado)" if k == 0 else None)
    ax.errorbar(xs[-1], comb["valor"], comb["error"], fmt="D", ms=8, color="tab:green", capsize=5,
                label=f"combinado = {comb['valor']:.4f} ± {comb['error']:.4f}")
    ax.set_xticks(xs, etiquetas, fontsize=9, rotation=30, ha="right")
    ax.set_ylabel(r"$\langle Z_6 Z_7\rangle$ (adimensional)")
    ax.legend(fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
    ax.grid(axis="y", alpha=0.3)

    # --- panel derecho: espejo corto (ideal 1), criterio de validez ---
    et2 = ["sim. ruido"] + [e["nombre"] for e in ejec] + [f"PNA {p['version']}" for p in pna]
    for k, p in enumerate(pna):
        ax2.errorbar(len(ejec) + 1 + k, p["M"]["valor"], p["M"]["error"], fmt="P", ms=8, color="tab:brown", capsize=4)
    ax2.axhline(1, color="k", lw=1.5, label="ideal = 1")
    ax2.errorbar(0, sim_espejo["media"], sim_espejo["barra_combinada"], fmt="o", color="tab:purple", capsize=4)
    for i, e in enumerate(ejec, start=1):
        m = e["var"]["espejo_corto"][VARIANTE]
        ax2.errorbar(i, m["valor"], 2 * m["error"], fmt="none", ecolor="tab:blue", alpha=0.3, lw=6)
        ax2.errorbar(i, m["valor"], m["error"], fmt="o", color="tab:blue", mfc=None if e["valida"] else "white", capsize=4)
        ax2.annotate(f"{e['z']:.1f}σ", (i, m["valor"]), xytext=(8, -4), textcoords="offset points", fontsize=9)
    ax2.set_xlim(-0.5, len(et2) - 0.3)
    ax2.set_xticks(range(len(et2)), et2, fontsize=10, rotation=20)
    ax2.set_ylabel("espejo corto mitigado (adimensional)")
    if ventana:
        ax2.axhspan(1 - ventana, 1 + ventana, color="tab:green", alpha=0.08, label=f"válida: |M − 1| ≤ {ventana}")
        ax2.legend(fontsize=9, loc="lower left")
    ax2.set_title("espejo corto (banda azul = 2σ de cada ejecución)", fontsize=11)
    ax2.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    SALIDA.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA / "fig_main.png", dpi=300)
    fig.savefig(SALIDA / "fig_main.pdf")

    # --- tabla resumen ---
    filas = ["| Ejecución | Backend | Sin mitigar | SLC+TREX sin PS | SLC edge+TREX | |error| vs exacto | Espejo corto (z) | Válida |",
             "|---|---|---|---|---|---|---|---|"]
    filas.append(f"| sim. ruido | FakeTorino | {sim_crudo['valor']:.4f} ± {sim_crudo['error']:.4f} | — | "
                 f"{sim_slc['valor']:.4f} ± {sim_slc['error']:.4f} | {abs(sim_slc['valor']-exacto):.4f} | "
                 f"{sim_espejo['media']:.4f} ({sim_espejo['distancia_a_1_sigmas']:.1f}σ) | — |")
    for e in ejec:
        v = e["var"]["circuit"]; m = e["var"]["espejo_corto"][VARIANTE]
        crudo = f"{v['sin_mitigar']['valor']:.4f} ± {v['sin_mitigar']['error']:.4f}" if "sin_mitigar" in v else "no medido"
        filas.append(f"| {e['nombre']} (`{e['id']}`) | {e['backend']} | {crudo} | "
                     f"{v['sin_ps_trex']['valor']:.4f} ± {v['sin_ps_trex']['error']:.4f} | "
                     f"{v[VARIANTE]['valor']:.4f} ± {v[VARIANTE]['error']:.4f} | {abs(v[VARIANTE]['valor']-exacto):.4f} | "
                     f"{m['valor']:.4f} ({e['z']:.1f}σ) | {'sí' if e['valida'] else 'no'} |")
    for p in pna:
        filas.append(f"| PNA {p['version']} (`{p['id']}`, otro método, fuera del combinado) | {p['backend']} | — | — | "
                     f"{p['C']['valor']:.4f} ± {p['C']['error']:.4f} ({p['variante']}) | {abs(p['C']['valor']-exacto):.4f} | "
                     f"{p['M']['valor']:.4f} | — |")
    filas.append(f"| **COMBINADO** | — | — | — | **{comb['valor']:.4f} ± {comb['error']:.4f}** | "
                 f"**{abs(comb['valor']-exacto):.4f}** | χ²/gl = {comb['chi2_gl']:.2f} | {comb['n_validas']} válidas |")
    texto = ("# Resumen de resultados (generado por qpu/figura_principal.py)\n\n"
             f"Exacto (statevector, solo referencia): {exacto:.4f}. Combinación: `{ultimo_comb.name}`.\n\n"
             + "\n".join(filas) + "\n")
    (SALIDA / "summary.md").write_text(texto, encoding="utf-8")
    print(texto)
    print("Figura:", (SALIDA / "fig_main.png").relative_to(RAIZ))


if __name__ == "__main__":
    main()
