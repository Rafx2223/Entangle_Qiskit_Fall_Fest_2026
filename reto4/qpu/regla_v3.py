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
LOTE_NUEVO = "confirmacion_1"
JOBS_PNA_NUEVO = RAIZ / "resultados" / "pna" / "qpu" / "jobs_pna_v4.json"
H = ("hermano_3pi16", "hermano_5pi16")


def interpolado(herm, var):
    b = [herm[h]["variantes"][var]["valor"] - herm[h]["exacto"] for h in H]
    s = [herm[h]["variantes"][var]["error"] for h in H]
    return (b[0] + b[1]) / 2, math.hypot(*s) / 2, b


def main():
    pna_nuevo = (json.loads(JOBS_PNA_NUEVO.read_text(encoding="utf-8")).get("executor", {}).get("job_id")
                 if JOBS_PNA_NUEVO.exists() else None)
    sesgos, slc_pts, pna_pts = [], [], []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        var = d["resultados"]["SLC"]["variantes"]
        c, m = var["circuit"].get(V_SLC), var["espejo_corto"].get(V_SLC)
        if c and m and abs(m["valor"] - 1) <= VENTANA_ESPEJO:
            slc_pts.append((c["valor"], c["error"]))
            if d["resultados"].get("HERMANOS"):
                b, s, bs = interpolado(d["resultados"]["HERMANOS"], V_SLC)
                sesgos.append({"metodo": "SLC", "id": jid, "nueva": ruta.parent.name == LOTE_NUEVO,
                               "b": b, "s": s, "por_hermano": bs})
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
              f"{x['por_hermano'][0]:+.4f}, {x['por_hermano'][1]:+.4f} → interpolado {x['b']:+.4f} ± {x['s']:.4f}")
    bt, st, chi, n = media_inflada([(x["b"], x["s"]) for x in sesgos])
    corrige = abs(bt) > 2 * st
    s_m, s_s, s_chi, s_n = media_inflada(slc_pts)
    p_m, p_s, p_chi, p_n = media_inflada(pna_pts)
    ea = efectos_aleatorios({"SLC": (s_m, s_s), "PNA": (p_m, p_s)})
    valor, err = ea["valor"], ea["sigma"]
    if corrige:
        valor, err = valor - bt, math.hypot(err, st)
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
