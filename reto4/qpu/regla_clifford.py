"""Criterios C3 y C4 de qpu/REGLA_HERMANOS.md («Hermanos CLIFFORD…», fijados 29/11 ~07:50, antes de datos).

C3 · ¿se confirma la corrección por ejecución (01:15) con ejecuciones nuevas?
C4 · ¿corrigen los hermanos Clifford (rx = π/2 → 0, rx = π → 1) lo mismo que los cercanos (3π/16, 5π/16)?
No usa el exacto del objetivo ni el grader (el de los hermanos sí: para eso existen).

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
from regla_v3 import CLIFFORD, interpolado  # noqa: E402

V_SLC, V_PNA = "edge_trex", "node_sin_trex"
PREFIJO = sys.argv[1] if len(sys.argv) > 1 else "clifford_"
ANTERIORES_SLC = ("hermanos_1", "confirmacion_1", "confirmacion_2")  # + PNA v3 (la única PNA con hermanos)
REFERENCIA = (0.6936, 0.0036)  # corrección por ejecución de las 01:15 (envío 9)
A_MINIMA = 0.5


def media_ponderada(pts):
    w = [1 / s ** 2 for _, s in pts]
    m = sum(wi * v for wi, (v, _) in zip(w, pts)) / sum(w)
    chi = sum(wi * (v - m) ** 2 for wi, (v, _) in zip(w, pts))
    return m, 1 / math.sqrt(sum(w)), chi, len(pts) - 1


def correccion_cercanos(c, herm, var):
    """V_K = C − b_K, con b_K el sesgo de los hermanos cercanos en π/4 (ajuste lineal; con 2 simétricos, punto medio)."""
    b, sb, _ = interpolado(herm, var)
    return c["valor"] - b, math.hypot(c["error"], sb), b, sb


def correccion_clifford(c, herm, var):
    """V_L = (C − b)/a con la recta valor = a·exacto + b de los dos Clifford (exactos 0 y 1)."""
    h0, h1 = herm["hermano_pi2"]["variantes"][var], herm["hermano_pi"]["variantes"][var]
    b, a = h0["valor"], h1["valor"] - h0["valor"]
    v = (c["valor"] - b) / a
    # derivadas: ∂V/∂C = 1/a; ∂V/∂m0 = (−a + (C − b))/a² = (V − 1)/a; ∂V/∂m1 = −V/a
    s = math.sqrt((c["error"] / a) ** 2 + ((v - 1) * h0["error"] / a) ** 2 + (v * h1["error"] / a) ** 2)
    return v, s, a, b


def main():
    anteriores, nuevas = [], []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        lote = ruta.parent.name
        var = d["resultados"]["SLC"]["variantes"]
        c, m, herm = var["circuit"].get(V_SLC), var["espejo_corto"].get(V_SLC), d["resultados"].get("HERMANOS")
        if not (c and m and herm):
            continue
        fila = {"lote": lote, "id": jid, "C": [c["valor"], c["error"]], "M": m["valor"],
                "espejo_ok": abs(m["valor"] - 1) <= VENTANA_ESPEJO}
        vk, sk, bk, sbk = correccion_cercanos(c, herm, V_SLC)
        fila.update(V_K=[vk, sk], b_K=[bk, sbk])
        if lote.startswith(PREFIJO):
            if all(n in herm for n in CLIFFORD):
                vl, sl, a, b = correccion_clifford(c, herm, V_SLC)
                fila.update(V_L=[vl, sl], recta=[a, b], recta_valida=a > A_MINIMA)
            nuevas.append(fila)
        elif lote in ANTERIORES_SLC:
            anteriores.append(fila)
    por_id = {}
    for ruta in sorted((RAIZ / "resultados" / "pna" / "qpu").glob("posprocesado_*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        jid = d["jobs"]["executor"]["job_id"]
        if jid not in por_id or d["fecha"] > por_id[jid]["fecha"]:
            por_id[jid] = d
    for jid, d in por_id.items():
        c, m, herm = _variantes(d, "circuit").get(V_PNA), _variantes(d, "espejo_corto").get(V_PNA), \
            d["resultado"].get("HERMANOS")
        if c and m and herm:
            vk, sk, bk, sbk = correccion_cercanos(c, herm, V_PNA)
            anteriores.append({"lote": "PNA v3", "id": jid, "C": [c["valor"], c["error"]], "M": m["valor"],
                               "espejo_ok": abs(m["valor"] - 1) <= VENTANA_ESPEJO, "V_K": [vk, sk], "b_K": [bk, sbk]})

    print("=" * 92)
    print(f"HERMANOS CLIFFORD · C3 y C4 (REGLA_HERMANOS.md, fijada 29/11 ~07:50) · lotes nuevos «{PREFIJO}*»")
    print("=" * 92)
    for f in anteriores + nuevas:
        extra = ""
        if "V_L" in f:
            extra = (f" · V_L {f['V_L'][0]:.4f} ± {f['V_L'][1]:.4f} (recta a = {f['recta'][0]:.3f}, b = {f['recta'][1]:+.4f}"
                     f"{'' if f['recta_valida'] else ', NO VÁLIDA'})")
        print(f"  {f['lote']:15s} C {f['C'][0]:.4f} ± {f['C'][1]:.4f} · M {f['M']:.4f}{'' if f['espejo_ok'] else ' (ALARMA)'}"
              f" · b_K {f['b_K'][0]:+.4f} ± {f['b_K'][1]:.4f} · V_K {f['V_K'][0]:.4f} ± {f['V_K'][1]:.4f}{extra}")
    validas = [f for f in nuevas if f["espejo_ok"]]
    res = {"anteriores": anteriores, "nuevas": nuevas}
    if not validas:
        print("Aún no hay ejecuciones nuevas válidas: no se evalúan C3 ni C4.")
    else:
        todas = [tuple(f["V_K"]) for f in anteriores if f["espejo_ok"]] + [tuple(f["V_K"]) for f in validas]
        m6, s6, chi6, gl6 = media_ponderada(todas)
        p6 = float(chi2.sf(chi6, gl6)) if gl6 > 0 else float("nan")
        mn, sn, _, _ = media_ponderada([tuple(f["V_K"]) for f in validas])
        z = abs(mn - REFERENCIA[0]) / math.hypot(sn, REFERENCIA[1])
        c3 = p6 >= 0.05 and z <= 2
        infl = math.sqrt(max(1.0, chi6 / gl6)) if gl6 > 0 else 1.0
        print("-" * 92)
        print(f"C3 · {len(todas)} valores V_K: χ² = {chi6:.2f} con {gl6} gl (p = {p6:.3f}) · nuevas {mn:.4f} ± {sn:.4f} "
              f"frente a {REFERENCIA[0]} ± {REFERENCIA[1]} ({z:.1f}σ) → {'SE CUMPLE' if c3 else 'NO se cumple'}")
        c4_filas = []
        for f in validas:
            if "V_L" not in f:
                c4_filas.append(False)
                print(f"C4 · {f['lote']}: faltan los hermanos Clifford → no se cumple")
                continue
            d_ = f["V_L"][0] - f["V_K"][0]
            sd = math.hypot(f["V_L"][1], f["V_K"][1])
            ok = f["recta_valida"] and abs(d_) <= 2 * sd
            c4_filas.append(ok)
            print(f"C4 · {f['lote']}: V_L − V_K = {d_:+.4f} ± {sd:.4f} ({abs(d_) / sd:.1f}σ) · σ(V_L)/σ(V_K) = "
                  f"{f['V_L'][1] / f['V_K'][1]:.2f} → {'compatible' if ok else 'NO compatible'}")
        c4 = len(c4_filas) == 2 and all(c4_filas)
        print(f"C4 (las dos ejecuciones): {'SE CUMPLE' if c4 else 'NO se cumple'}")
        print("-" * 92)
        if c3:
            print(f"VALOR (C3 cumple): media de los {len(todas)} V_K = {m6:.4f} ± {s6 * infl:.4f}"
                  + (f" (σ inflada ×{infl:.2f})" if infl > 1 else ""))
        else:
            print("C3 no se cumple: el valor defendible es el de la regla v3 → ejecutar qpu/regla_v3.py "
                  "(ya ignora los hermanos Clifford).")
        res.update(C3={"cumple": c3, "chi2": chi6, "gl": gl6, "p": p6, "nuevas": [mn, sn], "z": z,
                       "valor": [m6, s6 * infl] if c3 else None},
                   C4={"cumple": c4, "por_ejecucion": c4_filas})
    print("=" * 92)
    marca = datetime.now().astimezone()
    salida = RAIZ / "resultados" / "qpu" / f"regla_clifford_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "prefijo": PREFIJO, **res}, indent=2, ensure_ascii=False),
                      encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
