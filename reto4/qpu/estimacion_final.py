"""Estimación final combinando MÉTODOS independientes (SLC y PNA) con sus barras sistemáticas.

Sin exacto del objetivo y sin grader. Cada método entra con SU propia regla, ya fijada antes:
  - SLC: regla v2 de combinar.py (edge+TREX, espejo corto |M − 1| ≤ 0,05), validada con los hermanos
    (qpu/REGLA_HERMANOS.md: edge+TREX elegida, sin corrección). Media ponderada de las ejecuciones,
    con el error inflado por sqrt(χ²/gl) si χ²/gl > 1.
  - PNA: regla del agente B (posprocesado más reciente de cada Executor; variante node con o sin TREX
    cuyo espejo corto esté más cerca de 1), con la misma ventana |M − 1| ≤ 0,05. Media ponderada de las
    ejecuciones con la misma inflación por χ².
Combinación entre métodos: efectos aleatorios (DerSimonian–Laird). Si los métodos discrepan más que sus
barras, se estima una varianza sistemática τ² entre métodos y se suma a cada uno: ningún método
domina solo porque su barra estadística sea pequeña, y la barra final incluye la discrepancia.
Se imprimen también el efecto fijo y cada método por separado (análisis de sensibilidad).

Uso (desde reto4/):  .venv/bin/python qpu/estimacion_final.py
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "qpu"))
from combinar import VARIANTE, VENTANA_ESPEJO, cargar  # noqa: E402

DIR = RAIZ / "resultados"


def media_inflada(puntos):
    """[(valor, σ)] → (media, σ inflada por sqrt(χ²/gl) si > 1, χ²/gl, n)."""
    w = [1 / s ** 2 for _, s in puntos]
    m = sum(wi * v for wi, (v, _) in zip(w, puntos)) / sum(w)
    s = 1 / math.sqrt(sum(w))
    gl = len(puntos) - 1
    chi = sum(wi * (v - m) ** 2 for wi, (v, _) in zip(w, puntos)) / gl if gl else float("nan")
    return m, (s * math.sqrt(chi) if gl and chi > 1 else s), chi, len(puntos)


def metodo_slc():
    puntos, filas = [], []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        var = d["resultados"].get("SLC", {}).get("variantes", {})
        c, m = var.get("circuit", {}).get(VARIANTE), var.get("espejo_corto", {}).get(VARIANTE)
        if not c or not m:
            continue
        ok = abs(m["valor"] - 1) <= VENTANA_ESPEJO
        filas.append((jid, d["jobs"]["executor"]["backend"], m["valor"], c["valor"], c["error"], ok))
        if ok:
            puntos.append((c["valor"], c["error"]))
    return media_inflada(puntos), filas


PREF_PNA = ["node_trex", "edge_trex", "node_sin_trex", "edge_sin_trex", "sin_ps_trex", "sin_ps_sin_trex"]


def _variantes(d, circ):
    """Variantes de `circ` de un posprocesado de PNA, juntando las de con_trex y sin_trex."""
    out = {}
    for modo in ("sin_trex", "con_trex"):
        r = d["resultado"].get(modo)
        if r:
            out.update({k: v for k, v in r["variantes"][circ].items() if isinstance(v, dict) and "valor" in v})
    return out


def regla_hermanos_pna(por_id):
    """REGLA_HERMANOS.md, sección PNA. Devuelve None si no hay ejecuciones PNA con hermanos."""
    con_h = [d for d in por_id.values() if d["resultado"].get("HERMANOS")]
    if not con_h:
        return None
    tabla = {}
    for v in PREF_PNA:
        sesgos = {}
        for h in ("hermano_3pi16", "hermano_5pi16"):
            pts = [(x["HERMANOS"][h]["variantes"][v]["valor"], x["HERMANOS"][h]["variantes"][v]["error"])
                   for x in (d["resultado"] for d in con_h)
                   if v in x["HERMANOS"][h]["variantes"]
                   and abs(_variantes({"resultado": x}, "espejo_corto").get(v, {"valor": 9})["valor"] - 1) <= VENTANA_ESPEJO]
            if not pts:
                break
            m, e, _, _ = media_inflada(pts)
            sesgos[h] = (m - con_h[0]["resultado"]["HERMANOS"][h]["exacto"], e)
        if len(sesgos) == 2:
            (b1, s1), (b2, s2) = sesgos.values()
            tabla[v] = {"sesgos": sesgos, "mae": (abs(b1) + abs(b2)) / 2, "mae_sigma": math.hypot(s1, s2) / 2}
    if not tabla:
        return None
    v_min = min(tabla, key=lambda v: tabla[v]["mae"])
    elegida = next(v for v in PREF_PNA if v in tabla and tabla[v]["mae"] - tabla[v_min]["mae"]
                   <= math.hypot(tabla[v]["mae_sigma"], tabla[v_min]["mae_sigma"]))
    (b1, s1), (b2, s2) = tabla[elegida]["sesgos"].values()
    b, sb = (b1 + b2) / 2, math.hypot(s1, s2) / 2
    corregir = (b1 > 0) == (b2 > 0) and abs(b) > 2 * sb
    return {"tabla": tabla, "menor_mae": v_min, "elegida": elegida, "sesgo": b, "sesgo_sigma": sb,
            "corregir": corregir}


def metodo_pna():
    por_id = {}
    for ruta in sorted((DIR / "pna" / "qpu").glob("posprocesado_*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        jid = d["jobs"]["executor"]["job_id"]
        if jid not in por_id or d["fecha"] > por_id[jid]["fecha"]:
            por_id[jid] = d
    regla = regla_hermanos_pna(por_id)
    puntos, filas = [], []
    if regla:
        v = regla["elegida"]
        for jid, d in sorted(por_id.items(), key=lambda kv: kv[1]["fecha"]):
            c, m = _variantes(d, "circuit").get(v), _variantes(d, "espejo_corto").get(v)
            if not c or not m:
                continue
            ok = abs(m["valor"] - 1) <= VENTANA_ESPEJO
            filas.append((jid, d["jobs"]["executor"]["backend"], m["valor"], c["valor"], c["error"], ok, v))
            if ok:
                puntos.append((c["valor"], c["error"]))
        mm, ss, chi, n = media_inflada(puntos)
        if regla["corregir"]:
            mm, ss = mm - regla["sesgo"], math.hypot(ss, regla["sesgo_sigma"])
        return (mm, ss, chi, n), filas, regla
    for jid, d in sorted(por_id.items(), key=lambda kv: kv[1]["fecha"]):
        r = min((v for k, v in d["resultado"].items() if k in ("con_trex", "sin_trex")), key=lambda x: abs(x["espejo_corto"]["valor"] - 1))
        c, m = r["circuit"], r["espejo_corto"]
        ok = abs(m["valor"] - 1) <= VENTANA_ESPEJO
        filas.append((jid, d["jobs"]["executor"]["backend"], m["valor"], c["valor"], c["error"], ok,
                      c.get("variante")))
        if ok:
            puntos.append((c["valor"], c["error"]))
    return media_inflada(puntos), filas, None


def efectos_aleatorios(metodos):
    """DerSimonian–Laird sobre {nombre: (x, σ)} → dict con fijo, τ, aleatorio."""
    x = {k: v[0] for k, v in metodos.items()}
    w = {k: 1 / v[1] ** 2 for k, v in metodos.items()}
    sw = sum(w.values())
    fijo = sum(w[k] * x[k] for k in x) / sw
    q = sum(w[k] * (x[k] - fijo) ** 2 for k in x)
    gl = len(x) - 1
    c = sw - sum(wi ** 2 for wi in w.values()) / sw
    tau2 = max(0.0, (q - gl) / c) if gl and c > 0 else 0.0
    wr = {k: 1 / (metodos[k][1] ** 2 + tau2) for k in x}
    aleat = sum(wr[k] * x[k] for k in x) / sum(wr.values())
    return {"fijo": fijo, "fijo_sigma": 1 / math.sqrt(sw), "Q": q, "gl": gl,
            "p_homogeneidad": math.erfc(math.sqrt(q / 2)) if gl == 1 else None,
            "tau": math.sqrt(tau2), "valor": aleat, "sigma": 1 / math.sqrt(sum(wr.values())),
            "pesos": {k: wr[k] / sum(wr.values()) for k in x}}


def main():
    (s_m, s_s, s_chi, s_n), s_filas = metodo_slc()
    (p_m, p_s, p_chi, p_n), p_filas, regla = metodo_pna()
    print("=" * 92)
    print("ESTIMACIÓN FINAL · SLC y PNA, cada uno con su regla; combinación con efectos aleatorios")
    print("=" * 92)
    print("SLC (edge+TREX, |M−1| ≤ 0,05):")
    for jid, be, m, c, e, ok in s_filas:
        print(f"   {jid}  {be:13s} M {m:.4f}  C {c:.4f} ± {e:.4f}  {'' if ok else 'EXCLUIDA'}")
    print(f"   → {s_m:.4f} ± {s_s:.4f}  (n = {s_n}, χ²/gl = {s_chi:.2f})")
    if regla:
        print(f"PNA · regla de hermanos: elegida {regla['elegida']} (menor MAE {regla['menor_mae']}); sesgo "
              f"interpolado {regla['sesgo']:+.4f} ± {regla['sesgo_sigma']:.4f} → "
              + ("SE CORRIGE" if regla["corregir"] else "no se corrige"))
        for v, t in regla["tabla"].items():
            print(f"   {v:16s} MAE {t['mae']:.4f} ± {t['mae_sigma']:.4f}  sesgos "
                  + ", ".join(f"{b:+.4f} ± {e:.4f}" for b, e in t["sesgos"].values()))
    else:
        print("PNA · sin hermanos: variante node con espejo más cerca de 1 (regla de B)")
    print("PNA (|M−1| ≤ 0,05):")
    for jid, be, m, c, e, ok, v in p_filas:
        print(f"   {jid}  {be:13s} M {m:.4f}  C {c:.4f} ± {e:.4f}  {v}  {'' if ok else 'EXCLUIDA'}")
    print(f"   → {p_m:.4f} ± {p_s:.4f}  (n = {p_n}, χ²/gl = {p_chi:.2f})")
    ea = efectos_aleatorios({"SLC": (s_m, s_s), "PNA": (p_m, p_s)})
    print("-" * 92)
    print(f"Discrepancia SLC − PNA: {s_m - p_m:+.4f} ({abs(s_m - p_m) / math.hypot(s_s, p_s):.1f} σ); "
          f"Q = {ea['Q']:.1f}, p(homogéneos) = {ea['p_homogeneidad']:.2g}")
    print(f"Sistemático entre métodos τ = {ea['tau']:.4f}; pesos: "
          + ", ".join(f"{k} {v:.0%}" for k, v in ea["pesos"].items()))
    print(f"Efecto fijo (ignora la discrepancia, NO usar): {ea['fijo']:.4f} ± {ea['fijo_sigma']:.4f}")
    print(f"VALOR FINAL (efectos aleatorios): {ea['valor']:+.4f} ± {ea['sigma']:.4f}")
    print("=" * 92)
    marca = datetime.now().astimezone()
    salida = DIR / "qpu" / f"estimacion_final_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "metodo": __doc__,
                                  "SLC": {"valor": s_m, "error": s_s, "chi2_gl": s_chi, "n": s_n, "ejecuciones": s_filas},
                                  "PNA": {"valor": p_m, "error": p_s, "chi2_gl": p_chi, "n": p_n, "ejecuciones": p_filas, "regla_hermanos": regla},
                                  "combinacion": ea}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
