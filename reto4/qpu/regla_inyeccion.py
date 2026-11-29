"""Prueba de INYECCIÓN de sesgo (qpu/REGLA_HERMANOS.md, fijada 29/11 ~08:34, antes de datos).

En cada ejecución `inyeccion_*` se mide todo dos veces con el MISMO aprendizaje: mitigando con el modelo aprendido
(s = 1) y con el modelo escalado (s = 0,7), que deja un sesgo grande y conocido. Pregunta: ¿qué fracción f del sesgo
inducido en el objetivo, δC = C(s) − C(1), miden los hermanos?
    f_K = δb_K / δC   (hermanos cercanos 3π/16 y 5π/16; b_K = punto medio de sus sesgos)
    f_L = δb_L / δC   (Clifford π/2 y π; b_L = C − V_L, con V_L = (C − m(π/2)) / (m(π) − m(π/2)))
f = 1: los hermanos miden todo el sesgo inducido; f = 0: no ven nada. Las decisiones no usan el exacto del objetivo.
σ por Monte Carlo (20 000 muestras gaussianas de cada valor medido; todos los elementos son independientes).

Uso (desde reto4/):  .venv/bin/python qpu/regla_inyeccion.py [prefijo]     (por defecto «inyeccion_»)
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "qpu"))
from combinar import cargar  # noqa: E402
from regla_v3 import hermanos_sin_alarma  # noqa: E402

VAR = "edge_trex"
PREFIJO = sys.argv[1] if len(sys.argv) > 1 else "inyeccion_"
CERCANOS, CLIFF = ("hermano_3pi16", "hermano_5pi16"), ("hermano_pi2", "hermano_pi")
EXACTO = 0.6953125  # SOLO evaluación informativa del final
N_MC = 20000
rng = np.random.default_rng(20261129)


def muestra(v):
    return rng.normal(v["valor"], v["error"], N_MC)


def bias_cercanos(h, ex):
    return sum(muestra(h[n]) - ex[n] for n in CERCANOS) / 2


def v_clifford(c, h):
    m0, m1 = muestra(h["hermano_pi2"]), muestra(h["hermano_pi"])
    return (c - m0) / (m1 - m0)


def main():
    filas = []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        lote = ruta.parent.name
        if not lote.startswith(PREFIJO):
            continue
        r = d["resultados"]
        herm, esc = r.get("HERMANOS") or {}, r.get("ESCALADOS") or {}
        if not herm or not esc:
            print(f"  {lote}: faltan HERMANOS o ESCALADOS; no cuenta")
            continue
        ex = {n: herm[n]["exacto"] for n in herm}
        h1 = {n: herm[n]["variantes"][VAR] for n in herm}
        hs = {n: esc[n]["variantes"][VAR] for n in esc if n != "objetivo"}
        c1, cs = r["SLC"]["variantes"]["circuit"][VAR], esc["objetivo"]["variantes"][VAR]
        s = esc["objetivo"]["escala_modelo"]
        valida = hermanos_sin_alarma(herm, VAR)
        C1, Cs = muestra(c1), muestra(cs)
        bK1, bKs = bias_cercanos(h1, ex), bias_cercanos(hs, ex)
        VL1, VLs = v_clifford(C1, h1), v_clifford(Cs, hs)
        bL1, bLs = C1 - VL1, Cs - VLs
        filas.append({"lote": lote, "id": jid, "s": s, "valida": valida,
                      "dC": Cs - C1, "dbK": bKs - bK1, "dbL": bLs - bL1,
                      "VK1": C1 - bK1, "VKs": Cs - bKs, "VL1": VL1, "VLs": VLs, "C1": C1, "Cs": Cs})

    print("=" * 96)
    print(f"PRUEBA DE INYECCIÓN (REGLA_HERMANOS.md, ~08:34) · lotes «{PREFIJO}*» · variante {VAR}")
    print("=" * 96)
    ms = lambda a: (float(np.mean(a)), float(np.std(a)))  # noqa: E731
    for f in filas:
        t = {k: ms(f[k]) for k in ("dC", "dbK", "dbL", "VK1", "VKs", "VL1", "VLs")}
        print(f"  {f['lote']} (s = {f['s']}){'' if f['valida'] else '  ← ALARMA de hermanos: no cuenta'}")
        print(f"    sesgo inducido δC = {t['dC'][0]:+.4f} ± {t['dC'][1]:.4f} · cercanos δb_K = {t['dbK'][0]:+.4f} ± "
              f"{t['dbK'][1]:.4f} · Clifford δb_L = {t['dbL'][0]:+.4f} ± {t['dbL'][1]:.4f}")
        print(f"    V_K: s=1 {t['VK1'][0]:.4f} ± {t['VK1'][1]:.4f} → s={f['s']} {t['VKs'][0]:.4f} ± {t['VKs'][1]:.4f} · "
              f"V_L: s=1 {t['VL1'][0]:.4f} ± {t['VL1'][1]:.4f} → s={f['s']} {t['VLs'][0]:.4f} ± {t['VLs'][1]:.4f}")
    validas = [f for f in filas if f["valida"]]
    res = {"lotes": [f["lote"] for f in filas], "validas": [f["lote"] for f in validas]}
    if not validas:
        print("Sin ejecuciones válidas: no se evalúa nada.")
    else:
        def media(clave):  # media ponderada por 1/σ² de cada ejecución, con las muestras de Monte Carlo
            w = np.array([1 / np.var(f[clave]) for f in validas])
            return sum(wi * f[clave] for wi, f in zip(w, validas)) / w.sum()
        dC, dbK, dbL = media("dC"), media("dbK"), media("dbL")
        senal = abs(np.mean(dC)) > 3 * np.std(dC)
        print("-" * 96)
        print(f"Sesgo inducido medio δC = {np.mean(dC):+.4f} ± {np.std(dC):.4f} → "
              + ("hay señal (> 3σ)" if senal else "SIN SEÑAL (≤ 3σ): la prueba no informa"))
        veredictos = {}
        for nombre, db in (("cercanos (pregunta 1)", dbK), ("Clifford (pregunta 2)", dbL)):
            f = db / dC
            fm, fs = float(np.median(f)), float(0.5 * (np.percentile(f, 84) - np.percentile(f, 16)))
            if not senal:
                v = "SIN SEÑAL"
            elif abs(fm - 1) > 2 * fs:
                v = "NO SIGUEN el sesgo (f incompatible con 1 a > 2σ)"
            elif fm > 3 * fs:
                v = "SIGUEN el sesgo (f compatible con 1 e incompatible con 0 a > 3σ)"
            else:
                v = "NO CONCLUYENTE (f compatible con 1 pero no se separa de 0)"
            veredictos[nombre] = {"f": fm, "sigma": fs, "veredicto": v}
            print(f"  {nombre}: fracción del sesgo inducido que miden f = {fm:.2f} ± {fs:.2f} → {v}")
        res.update(dC=[float(np.mean(dC)), float(np.std(dC))], senal=bool(senal), veredictos=veredictos)
        print("EVALUACIÓN CON EL EXACTO (solo informativa, no decide nada):")
        for f in validas:
            e = {k: ms(f[k] - EXACTO) for k in ("C1", "Cs", "VK1", "VKs", "VL1", "VLs")}
            print(f"  {f['lote']}: sin corregir s=1 {e['C1'][0]:+.4f} / s={f['s']} {e['Cs'][0]:+.4f} · cercanos "
                  f"{e['VK1'][0]:+.4f} / {e['VKs'][0]:+.4f} · Clifford {e['VL1'][0]:+.4f} / {e['VLs'][0]:+.4f} "
                  f"(±{e['VKs'][1]:.4f} / ±{e['VLs'][1]:.4f})")
    print("=" * 96)
    marca = datetime.now().astimezone()
    salida = RAIZ / "resultados" / "qpu" / f"regla_inyeccion_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "prefijo": PREFIJO, **res}, indent=2, ensure_ascii=False),
                      encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
