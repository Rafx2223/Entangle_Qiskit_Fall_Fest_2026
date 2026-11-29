"""Regla v3 y criterios de confirmación de qpu/REGLA_HERMANOS.md (fijados 29/11 ~00:45, antes de datos nuevos).
No usa el exacto del objetivo ni el grader (el exacto de los HERMANOS sí: para eso existen).

Uso (desde reto4/):  .venv/bin/python qpu/regla_v3.py
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "qpu"))
from combinar import VENTANA_ESPEJO, cargar  # noqa: E402
from estimacion_final import _variantes, efectos_aleatorios, media_inflada  # noqa: E402

V_SLC, V_PNA = "edge_trex", "node_sin_trex"
LOTE_NUEVO = "confirmacion_"  # confirmacion_1, confirmacion_2
JOBS_PNA_NUEVO = RAIZ / "resultados" / "pna" / "qpu" / "jobs_pna_v4.json"
H = ("hermano_3pi16", "hermano_5pi16")


CLIFFORD = ("hermano_pi2", "hermano_pi")  # REGLA_HERMANOS.md, 29/11 ~07:50: no entran en la regla v3


def hermanos_sin_alarma(herm, var):
    """Alarma de fallos gruesos para las ejecuciones SIN espejo (lotes clifford_*, REGLA_HERMANOS.md v2 ~08:10):
    válida si todos los hermanos cercanos tienen |sesgo| ≤ 0,05 y los Clifford están a ≤ 0,10 de su exacto."""
    for n, h in herm.items():
        v = h["variantes"].get(var)
        if v is None or abs(v["valor"] - h["exacto"]) > (0.10 if n in CLIFFORD else 0.05):
            return False
    return True


def puntos_hermanos(herm, var):
    """[(θ en unidades de π, exacto, sesgo, σ)] de los hermanos CERCANOS que tengan la variante."""
    return sorted((h["rx_en_pi"], h["exacto"], h["variantes"][var]["valor"] - h["exacto"], h["variantes"][var]["error"])
                  for n, h in herm.items() if var in h["variantes"] and n not in CLIFFORD)


def interpolado(herm, var):
    """Sesgo en θ = π/4 con un ajuste lineal ponderado (1/σ²) de sesgo frente a θ. Con 2 hermanos simétricos
    respecto a π/4 da exactamente el punto medio, como la regla anterior. Error con la covarianza del ajuste."""
    pts = puntos_hermanos(herm, var)
    x = [p[0] - 0.25 for p in pts]
    w = [1 / p[3] ** 2 for p in pts]
    y = [p[2] for p in pts]
    sw, sx, sxx = sum(w), sum(wi * xi for wi, xi in zip(w, x)), sum(wi * xi * xi for wi, xi in zip(w, x))
    sy, sxy = sum(wi * yi for wi, yi in zip(w, y)), sum(wi * xi * yi for wi, xi, yi in zip(w, x, y))
    det = sw * sxx - sx * sx
    a = (sxx * sy - sx * sxy) / det          # ordenada en θ = π/4
    return a, math.sqrt(sxx / det), [round(p[2], 4) for p in pts]


def forma_del_sesgo(herm, var):
    """Descriptivo (no decide nada): χ² de sesgo = constante frente a sesgo = k·exacto (proporcional)."""
    pts = puntos_hermanos(herm, var)
    if len(pts) < 3:
        return None
    w = [1 / p[3] ** 2 for p in pts]
    c = sum(wi * p[2] for wi, p in zip(w, pts)) / sum(w)
    k = sum(wi * p[1] * p[2] for wi, p in zip(w, pts)) / sum(wi * p[1] ** 2 for wi, p in zip(w, pts))
    chi_c = sum(wi * (p[2] - c) ** 2 for wi, p in zip(w, pts))
    chi_k = sum(wi * (p[2] - k * p[1]) ** 2 for wi, p in zip(w, pts))
    return {"constante": c, "chi2_constante": chi_c, "k_relativo": k, "chi2_proporcional": chi_k, "n": len(pts)}


def main():
    pna_nuevo = (json.loads(JOBS_PNA_NUEVO.read_text(encoding="utf-8")).get("executor", {}).get("job_id")
                 if JOBS_PNA_NUEVO.exists() else None)
    sesgos, slc_pts, pna_pts = [], [], []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        var = d["resultados"]["SLC"]["variantes"]
        c, m = var["circuit"].get(V_SLC), var.get("espejo_corto", {}).get(V_SLC)
        herm = d["resultados"].get("HERMANOS")
        valida = (m and abs(m["valor"] - 1) <= VENTANA_ESPEJO) or (m is None and herm and hermanos_sin_alarma(herm, V_SLC))
        if c and valida:
            slc_pts.append((c["valor"], c["error"]))
            if d["resultados"].get("HERMANOS"):
                b, s, bs = interpolado(d["resultados"]["HERMANOS"], V_SLC)
                sesgos.append({"metodo": "SLC", "id": jid, "nueva": ruta.parent.name.startswith(LOTE_NUEVO),
                               "b": b, "s": s, "por_hermano": bs,
                               "forma": forma_del_sesgo(d["resultados"]["HERMANOS"], V_SLC)})
    por_id = {}
    for ruta in sorted((RAIZ / "resultados" / "pna" / "qpu").glob("posprocesado_*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        jid = d["jobs"]["executor"]["job_id"]
        if jid not in por_id or d["fecha"] > por_id[jid]["fecha"]:
            por_id[jid] = d
    for jid, d in sorted(por_id.items(), key=lambda kv: kv[1]["fecha"]):
        c, m = _variantes(d, "circuit").get(V_PNA), _variantes(d, "espejo_corto").get(V_PNA)
        if c and m and abs(m["valor"] - 1) <= VENTANA_ESPEJO:
            pna_pts.append((c["valor"], c["error"]))
            if d["resultado"].get("HERMANOS"):
                b, s, bs = interpolado(d["resultado"]["HERMANOS"], V_PNA)
                sesgos.append({"metodo": "PNA", "id": jid, "nueva": jid == pna_nuevo, "b": b, "s": s, "por_hermano": bs})

    print("=" * 88)
    print("REGLA v3 (REGLA_HERMANOS.md, fijada 29/11 ~00:45)")
    print("=" * 88)
    for x in sesgos:
        print(f"  {x['metodo']} {x['id']}{' [NUEVA]' if x['nueva'] else ''}: sesgos "
              + ", ".join(f"{v:+.4f}" for v in x["por_hermano"]) + f" → en π/4 {x['b']:+.4f} ± {x['s']:.4f}")
    bt, st, chi, n = media_inflada([(x["b"], x["s"]) for x in sesgos])
    corrige = abs(bt) > 2 * st
    s_m, s_s, s_chi, s_n = media_inflada(slc_pts)
    p_m, p_s, p_chi, p_n = media_inflada(pna_pts)
    ea = efectos_aleatorios({"SLC": (s_m, s_s), "PNA": (p_m, p_s)})
    valor, err = ea["valor"], ea["sigma"]
    if corrige:
        valor, err = valor - bt, math.hypot(err, st)
    for x in sesgos:
        if x.get("forma"):
            f = x["forma"]
            print(f"  forma {x['id']}: constante {f['constante']:+.4f} (χ² {f['chi2_constante']:.1f}) · proporcional "
                  f"{100 * f['k_relativo']:+.2f} % (χ² {f['chi2_proporcional']:.1f}), n = {f['n']}")
    print(f"Sesgo conjunto (todas): {bt:+.4f} ± {st:.4f} (n = {n}, χ²/gl = {chi:.2f}) → "
          + ("SE CORRIGE (> 2σ)" if corrige else "no se corrige"))
    print(f"SLC {V_SLC}: {s_m:.4f} ± {s_s:.4f} (n = {s_n}) · PNA {V_PNA}: {p_m:.4f} ± {p_s:.4f} (n = {p_n}) · "
          f"τ = {ea['tau']:.4f}")
    print(f"VALOR REGLA v3: {valor:+.4f} ± {err:.4f}")
    print("-" * 88)
    nuevas, viejas = [x for x in sesgos if x["nueva"]], [x for x in sesgos if not x["nueva"]]
    conf = {}
    if nuevas and viejas:
        bn, sn, _, _ = media_inflada([(x["b"], x["s"]) for x in nuevas])
        bv, sv, _, _ = media_inflada([(x["b"], x["s"]) for x in viejas])
        z = abs(bn - bv) / math.hypot(sn, sv)
        conf = {"nuevo": [bn, sn], "anterior": [bv, sv], "C1_reproducible": z <= 2, "z": z,
                "C2_negativo_y_significativo": bn < 0 and abs(bn) > 2 * sn}
        print(f"CONFIRMACIÓN · sesgo nuevo {bn:+.4f} ± {sn:.4f} frente a anterior {bv:+.4f} ± {sv:.4f} ({z:.1f}σ)")
        print(f"  C1 reproducible: {'SÍ' if conf['C1_reproducible'] else 'NO'} · "
              f"C2 negativo y > 2σ: {'SÍ' if conf['C2_negativo_y_significativo'] else 'NO'}")
    else:
        print("CONFIRMACIÓN: aún no hay ejecución nueva con hermanos.")
    print("=" * 88)
    marca = datetime.now().astimezone()
    salida = RAIZ / "resultados" / "qpu" / f"regla_v3_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "sesgos": sesgos, "sesgo_conjunto": [bt, st, chi, n],
                                  "corrige": corrige, "SLC": [s_m, s_s, s_n], "PNA": [p_m, p_s, p_n],
                                  "entre_metodos": ea, "valor": valor, "error": err, "confirmacion": conf},
                                 indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
