"""Criterios C3 y C4 de qpu/REGLA_HERMANOS.md («Hermanos CLIFFORD…», fijados 29/11 ~07:50; v2 ~08:10, antes de datos).

C3 · ¿se confirma la corrección por ejecución (01:15) con ejecuciones nuevas? (prueba de «no contradicción»)
C4 · ¿corrigen los hermanos Clifford (rx = π/2 → 0, rx = π → 1) lo mismo que los cercanos (3π/16, 5π/16)?
     Tres resultados: APOYADO, REFUTADO o NO CONCLUYENTE (v2).
Las decisiones no usan el exacto del objetivo. Al final se imprime una evaluación con el exacto, solo
informativa (punto 6 de la v2), que no decide nada.

Uso (desde reto4/):  .venv/bin/python qpu/regla_clifford.py [prefijo_de_lote]     (por defecto «clifford_»)
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

from scipy.stats import chi2

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "qpu"))
from combinar import VENTANA_ESPEJO, cargar  # noqa: E402
from estimacion_final import _variantes  # noqa: E402
from regla_v3 import CLIFFORD, hermanos_sin_alarma, interpolado  # noqa: E402

V_SLC, V_PNA = "edge_trex", "node_sin_trex"
PREFIJO = sys.argv[1] if len(sys.argv) > 1 else "clifford_"
ANTERIORES_SLC = ("hermanos_1", "confirmacion_1", "confirmacion_2")  # + PNA v3 (la única PNA con hermanos)
REFERENCIA = (0.6936, 0.0036)  # corrección por ejecución de las 01:15 (envío 9)
A_MINIMA = 0.5
DELTA = 0.008       # v2: dispersión cuadrática media de b_K en las 4 ejecuciones de las 01:15
EXACTO = 0.6953125  # SOLO para la evaluación informativa del final (punto 6); no decide nada


def media_ponderada(pts):
    w = [1 / s ** 2 for _, s in pts]
    m = sum(wi * v for wi, (v, _) in zip(w, pts)) / sum(w)
    chi = sum(wi * (v - m) ** 2 for wi, (v, _) in zip(w, pts))
    return m, 1 / math.sqrt(sum(w)), chi, len(pts) - 1


def pendiente(xs, ys, sy):
    """Ajuste ponderado y = k·x + c; devuelve (k, σ_k). Error solo en y (descriptivo)."""
    w = [1 / s ** 2 for s in sy]
    sw, sx, sxx = sum(w), sum(a * b for a, b in zip(w, xs)), sum(a * b * b for a, b in zip(w, xs))
    sy_, sxy = sum(a * b for a, b in zip(w, ys)), sum(a * b * c for a, b, c in zip(w, xs, ys))
    det = sw * sxx - sx * sx
    return (sw * sxy - sx * sy_) / det, math.sqrt(sw / det)


def fila_de(lote, jid, c, m, herm, var):
    fila = {"lote": lote, "id": jid, "C": [c["valor"], c["error"]], "M": m["valor"] if m else None}
    fila["valida"] = (abs(m["valor"] - 1) <= VENTANA_ESPEJO) if m else hermanos_sin_alarma(herm, var)
    b, sb, _ = interpolado(herm, var)
    fila.update(b_K=[b, sb], V_K=[c["valor"] - b, math.hypot(c["error"], sb)])
    if all(n in herm for n in CLIFFORD):
        h0, h1 = herm["hermano_pi2"]["variantes"][var], herm["hermano_pi"]["variantes"][var]
        bb, a = h0["valor"], h1["valor"] - h0["valor"]
        vl = (c["valor"] - bb) / a
        # V_L = (C − m0)/a, a = m1 − m0:  ∂V_L/∂C = 1/a, ∂V_L/∂m0 = (V_L − 1)/a, ∂V_L/∂m1 = −V_L/a
        sl = math.sqrt((c["error"] / a) ** 2 + ((vl - 1) * h0["error"] / a) ** 2 + (vl * h1["error"] / a) ** 2)
        # Δ = V_L − V_K = V_L − C + b_K:  ∂Δ/∂C = 1/a − 1, ∂Δ/∂b_K = 1 (v2: C compartido)
        sd = math.sqrt(((1 / a - 1) * c["error"]) ** 2 + ((vl - 1) * h0["error"] / a) ** 2
                       + (vl * h1["error"] / a) ** 2 + sb ** 2)
        fila.update(V_L=[vl, sl], recta=[a, bb], recta_valida=a > A_MINIMA, Delta=[vl - fila["V_K"][0], sd])
    return fila


def main():
    anteriores, nuevas = [], []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        lote = ruta.parent.name
        var = d["resultados"]["SLC"]["variantes"]
        c, m = var["circuit"].get(V_SLC), var.get("espejo_corto", {}).get(V_SLC)
        herm = d["resultados"].get("HERMANOS")
        if not (c and herm):
            continue
        if lote.startswith(PREFIJO):
            nuevas.append(fila_de(lote, jid, c, m, herm, V_SLC))
        elif lote in ANTERIORES_SLC:
            anteriores.append(fila_de(lote, jid, c, m, herm, V_SLC))
    por_id = {}
    for ruta in sorted((RAIZ / "resultados" / "pna" / "qpu").glob("posprocesado_*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        jid = d["jobs"]["executor"]["job_id"]
        if jid not in por_id or d["fecha"] > por_id[jid]["fecha"]:
            por_id[jid] = d
    for jid, d in por_id.items():
        c, m = _variantes(d, "circuit").get(V_PNA), _variantes(d, "espejo_corto").get(V_PNA)
        herm = d["resultado"].get("HERMANOS")
        if c and m and herm:
            anteriores.append(fila_de("PNA v3", jid, c, m, herm, V_PNA))

    print("=" * 96)
    print(f"HERMANOS CLIFFORD · C3 y C4 (REGLA_HERMANOS.md, v2 ~08:10) · lotes nuevos «{PREFIJO}*»")
    print("=" * 96)
    for f in anteriores + nuevas:
        alarma = "" if f["valida"] else "  ← ALARMA: no cuenta"
        espejo = f"M {f['M']:.4f}" if f["M"] is not None else "sin espejo"
        print(f"  {f['lote']:15s} C {f['C'][0]:.4f} ± {f['C'][1]:.4f} · {espejo} · b_K {f['b_K'][0]:+.4f} ± "
              f"{f['b_K'][1]:.4f} · V_K {f['V_K'][0]:.4f} ± {f['V_K'][1]:.4f}{alarma}")
        if "V_L" in f:
            print(f"  {'':15s} recta a = {f['recta'][0]:.3f}, b = {f['recta'][1]:+.4f}"
                  f"{'' if f['recta_valida'] else ' (NO VÁLIDA, a ≤ 0,5)'} · V_L {f['V_L'][0]:.4f} ± {f['V_L'][1]:.4f}"
                  f" · Δ = V_L − V_K = {f['Delta'][0]:+.4f} ± {f['Delta'][1]:.4f}")
    validas = [f for f in nuevas if f["valida"]]
    res = {"anteriores": anteriores, "nuevas": nuevas}
    if not validas:
        print("Aún no hay ejecuciones nuevas válidas: no se evalúan C3 ni C4.")
    else:
        todas = [tuple(f["V_K"]) for f in anteriores if f["valida"]] + [tuple(f["V_K"]) for f in validas]
        m_t, s_t, chi_t, gl_t = media_ponderada(todas)
        p_t = float(chi2.sf(chi_t, gl_t)) if gl_t > 0 else float("nan")
        mn, sn, _, _ = media_ponderada([tuple(f["V_K"]) for f in validas])
        z = abs(mn - REFERENCIA[0]) / math.hypot(sn, REFERENCIA[1])
        c3 = p_t >= 0.05 and z <= 2
        infl = math.sqrt(max(1.0, chi_t / gl_t)) if gl_t > 0 else 1.0
        print("-" * 96)
        print(f"C3 · {len(todas)} valores V_K: χ² = {chi_t:.2f} con {gl_t} gl (p = {p_t:.3f}) · nuevas {mn:.4f} ± "
              f"{sn:.4f} frente a {REFERENCIA[0]} ± {REFERENCIA[1]} ({z:.1f}σ) → "
              f"{'SE CUMPLE (no contradice)' if c3 else 'NO se cumple'}")
        con_d = [f for f in validas if "Delta" in f and f["recta_valida"]]
        if len(con_d) < len(validas):
            c4, detalle = "NO CONCLUYENTE", "falta algún Clifford o la recta no es válida en alguna ejecución"
            dm = sd_m = chi_d = p_d = float("nan")
        else:
            dm, sd_m, _, _ = media_ponderada([tuple(f["Delta"]) for f in con_d])
            chi_d = sum((f["Delta"][0] / f["Delta"][1]) ** 2 for f in con_d)
            p_d = float(chi2.sf(chi_d, len(con_d)))
            if abs(dm) > 2 * sd_m or p_d < 0.05:
                c4 = "REFUTADO"
            elif 2 * sd_m <= DELTA:
                c4 = "APOYADO"
            else:
                c4 = "NO CONCLUYENTE"
            detalle = (f"Δ̄ = {dm:+.4f} ± {sd_m:.4f} (2σ = {2 * sd_m:.4f}, δ = {DELTA}) · χ² = {chi_d:.2f} "
                       f"con {len(con_d)} gl (p = {p_d:.3f})")
        print(f"C4 · {detalle} → {c4}")
        print("-" * 96)
        if c3:
            print(f"VALOR (C3 cumple): media de los {len(todas)} V_K = {m_t:.4f} ± {s_t * infl:.4f}"
                  + (f" (σ inflada ×{infl:.2f})" if infl > 1 else ""))
        else:
            print("C3 no se cumple: el valor defendible es el de la regla v3 → qpu/regla_v3.py "
                  "(ignora los hermanos Clifford y acepta las ejecuciones sin espejo sin alarma).")
        res.update(C3={"cumple": c3, "chi2": chi_t, "gl": gl_t, "p": p_t, "nuevas": [mn, sn], "z": z,
                       "valor": [m_t, s_t * infl] if c3 else None},
                   C4={"resultado": c4, "Delta_media": [dm, sd_m], "chi2": chi_d, "p": p_d, "delta": DELTA})
        # ---- Evaluación con el exacto: SOLO informativa (punto 6 de la v2); no cambia nada de lo anterior.
        print("EVALUACIÓN CON EL EXACTO (solo informativa, no decide nada):")
        for grupo, filas in (("nuevas", validas), ("las 7 (4 ya vistas)", [f for f in anteriores if f["valida"]] + validas)):
            chi_c = sum(((f["C"][0] - EXACTO) / f["C"][1]) ** 2 for f in filas)
            chi_v = sum(((f["V_K"][0] - EXACTO) / f["V_K"][1]) ** 2 for f in filas)
            linea = f"  {grupo}: Σχ² sin corregir {chi_c:.2f} · corregido con cercanos {chi_v:.2f} (n = {len(filas)})"
            if len(filas) >= 3:
                k, sk = pendiente([f["b_K"][0] for f in filas], [f["C"][0] - EXACTO for f in filas], [f["C"][1] for f in filas])
                linea += f" · pendiente de (C − E) frente a b_K: {k:.2f} ± {sk:.2f} (corrección por ejecución → 1; nada → 0)"
            print(linea)
        for f in validas:
            if "V_L" in f:
                print(f"  {f['lote']}: V_L − E = {f['V_L'][0] - EXACTO:+.4f} ± {f['V_L'][1]:.4f} · "
                      f"V_K − E = {f['V_K'][0] - EXACTO:+.4f} ± {f['V_K'][1]:.4f} · C − E = {f['C'][0] - EXACTO:+.4f}")
    print("=" * 96)
    marca = datetime.now().astimezone()
    salida = RAIZ / "resultados" / "qpu" / f"regla_clifford_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "prefijo": PREFIJO, **res}, indent=2, ensure_ascii=False),
                      encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
