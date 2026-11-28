"""Aplica la regla de qpu/REGLA_HERMANOS.md (fijada antes de tener datos). NO llama al grader y NO usa
el exacto del objetivo: solo el de los hermanos.

Lee los posprocesados (como combinar.py), toma de cada ejecución las variantes de `circuit` del objetivo
y, si las lleva, las de los hermanos; combina por variante (media ponderada 1/σ²) y aplica:
  Paso 1: variante = la primera de la lista de preferencia con MAE compatible (≤ 1σ) con la mejor.
  Paso 2: corrección de sesgo interpolado si los dos sesgos tienen el mismo signo y |b| > 2σ.
Validez de cada ejecución: la de combinar.py (regla v2: espejo corto de esa variante, |M − 1| ≤ 0,05).

Uso (desde reto4/):  .venv/bin/python qpu/evaluar_hermanos.py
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

DIR = RAIZ / "resultados" / "qpu"
PREFERENCIA = ["edge_trex", "node_trex", "sin_ps_trex", "edge_sin_trex", "node_sin_trex",
               "sin_ps_sin_trex", "edge_trex/M"]
HERMANOS = ["hermano_3pi16", "hermano_5pi16"]  # el objetivo (π/4) queda en medio


def media(valores):
    """[(v, σ)] → (media ponderada, σ, χ²/gl)."""
    valores = [(v, s) for v, s in valores if s and s > 0]
    if not valores:
        return None
    w = [1 / s ** 2 for _, s in valores]
    m = sum(wi * v for wi, (v, _) in zip(w, valores)) / sum(w)
    gl = len(valores) - 1
    chi = sum(wi * (v - m) ** 2 for wi, (v, _) in zip(w, valores)) / gl if gl else float("nan")
    return m, 1 / math.sqrt(sum(w)), chi


def recoger():
    """Por variante: valores del objetivo y de cada hermano en las ejecuciones válidas para esa variante."""
    obj = {v: [] for v in PREFERENCIA}
    esp = {v: [] for v in PREFERENCIA}
    her = {h: {v: [] for v in PREFERENCIA} for h in HERMANOS}
    exactos, n_con_hermanos = {}, 0
    for jid, (ruta, d) in cargar().items():
        r = d["resultados"].get("SLC")
        if not r:
            continue
        vc, vm = r["variantes"]["circuit"], r["variantes"]["espejo_corto"]
        hs = d["resultados"].get("HERMANOS", {})
        n_con_hermanos += bool(hs)
        for v in PREFERENCIA:
            base = v.split("/")[0]
            if base not in vc or base not in vm:
                continue
            M = vm[base]
            if abs(M["valor"] - 1) > VENTANA_ESPEJO:
                continue  # misma validez que combinar.py, con el espejo de esta variante
            obj[v].append((vc[base]["valor"], vc[base]["error"]))
            esp[v].append((M["valor"], M["error"]))
            for h in HERMANOS:
                if h in hs and base in hs[h]["variantes"]:
                    x = hs[h]["variantes"][base]
                    her[h][v].append((x["valor"], x["error"]))
                    exactos[h] = hs[h]["exacto"]
    return obj, esp, her, exactos, n_con_hermanos


def normalizar(c, m):
    """C/M con M combinado (global), propagando errores."""
    (cv, cs, _), (mv, ms, _) = c, m
    r = cv / mv
    return r, abs(r) * math.hypot(cs / cv, ms / mv), float("nan")


def main():
    obj, esp, her, exactos, n_h = recoger()
    print("=" * 90)
    print("HERMANOS · regla de qpu/REGLA_HERMANOS.md (fijada antes de los datos)")
    print("=" * 90)
    if n_h == 0 or len(exactos) < len(HERMANOS):
        print("No hay ejecuciones con los dos hermanos: se envía el combinado actual (combinar.py).")
        return
    print(f"Ejecuciones con hermanos: {n_h}. Exactos: " + ", ".join(f"{h} {exactos[h]:.4f}" for h in HERMANOS))
    tabla = {}
    for v in PREFERENCIA:
        o = media(obj[v])
        hs = {h: media(her[h][v]) for h in HERMANOS}
        if v.endswith("/M"):
            m = media(esp[v])
            if o is None or m is None or any(x is None for x in hs.values()):
                continue
            o = normalizar(o, m)
            hs = {h: normalizar(x, m) for h, x in hs.items()}
        if o is None or any(x is None for x in hs.values()):
            continue
        sesgos = {h: (hs[h][0] - exactos[h], hs[h][1]) for h in HERMANOS}
        mae = sum(abs(b) for b, _ in sesgos.values()) / len(HERMANOS)
        mae_s = math.sqrt(sum(s ** 2 for _, s in sesgos.values())) / len(HERMANOS)
        tabla[v] = {"objetivo": o, "hermanos": hs, "sesgos": sesgos, "mae": mae, "mae_sigma": mae_s,
                    "n_obj": len(obj[v]), "n_her": min(len(her[h][v]) for h in HERMANOS)}
    print(f"{'variante':18s} {'MAE ± σ':>18s}  " + "  ".join(f"{'sesgo ' + h[-5:]:>20s}" for h in HERMANOS)
          + f"  {'objetivo ± σ':>18s}  n")
    for v, t in tabla.items():
        print(f"{v:18s} {t['mae']:.4f} ± {t['mae_sigma']:.4f}  "
              + "  ".join(f"{b:+.4f} ± {s:.4f}".rjust(20) for b, s in t["sesgos"].values())
              + f"  {t['objetivo'][0]:.4f} ± {t['objetivo'][1]:.4f}  {t['n_obj']}/{t['n_her']}")

    # Paso 1
    v_min = min(tabla, key=lambda v: tabla[v]["mae"])
    elegida = None
    for v in PREFERENCIA:
        if v not in tabla:
            continue
        dif = tabla[v]["mae"] - tabla[v_min]["mae"]
        s = math.hypot(tabla[v]["mae_sigma"], tabla[v_min]["mae_sigma"])
        if dif <= s:
            elegida = v
            break
    t = tabla[elegida]
    print("-" * 90)
    print(f"Paso 1 · menor MAE: {v_min}. Elegida (primera compatible en la preferencia): {elegida}")

    # Paso 2
    (b1, s1), (b2, s2) = t["sesgos"].values()
    b, sb = (b1 + b2) / 2, 0.5 * math.hypot(s1, s2)
    corregir = (b1 > 0) == (b2 > 0) and abs(b) > 2 * sb
    valor, err = t["objetivo"][0], t["objetivo"][1]
    if corregir:
        valor, err = valor - b, math.hypot(err, sb)
    print(f"Paso 2 · sesgo interpolado en π/4: {b:+.4f} ± {sb:.4f} → "
          + ("SE CORRIGE (mismo signo y > 2σ)" if corregir else "no se corrige"))
    chi = t["objetivo"][2]
    err_inf = err * math.sqrt(chi) if chi == chi and chi > 1 else err
    print(f"VALOR FINAL: {valor:+.4f} ± {err:.4f}" + (f"   [inflado por χ²: ± {err_inf:.4f}]" if err_inf > err else ""))
    print("=" * 90)

    marca = datetime.now().astimezone()
    salida = DIR / f"hermanos_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "regla": "qpu/REGLA_HERMANOS.md",
                                  "tabla": tabla, "menor_mae": v_min, "elegida": elegida,
                                  "sesgo_interpolado": [b, sb], "corregido": corregir,
                                  "valor": valor, "error": err, "error_inflado": err_inf},
                                 indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
