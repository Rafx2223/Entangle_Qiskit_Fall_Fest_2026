"""Prueba de DERIVA (qpu/REGLA_HERMANOS.md, fijada 29/11 ~09:50, antes de enviar): ¿el error del modelo que mide el
hermano π es del aprendizaje, de la deriva del chip o propio de la cadena?

Para cada cuenta r: «entonces» = inyeccion_r (09:25), A = deriva_a{r} (mismo aprendizaje, ahora),
B = deriva_b{r} (aprendizaje nuevo en la misma cadena, ahora). Distintas si |Δb| > 3σ.
Uso (desde reto4/):  .venv/bin/python qpu/regla_deriva.py
"""

import glob
import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
VAR = "edge_trex"
EXACTO = 0.6953125  # solo para la parte descriptiva del objetivo


def cargar(lote):
    fs = sorted(glob.glob(str(RAIZ / "resultados" / "qpu" / "lote" / lote / "posprocesado_*.json")))
    return json.load(open(fs[-1]))["resultados"] if fs else None


def sesgos(r):
    """{elemento: (sesgo, σ)} con s = 1 y con s = 0,7; el objetivo, frente al exacto (solo descriptivo)."""
    out = {}
    for n, h in r["HERMANOS"].items():
        v = h["variantes"][VAR]
        out[f"{n} s=1"] = (v["valor"] - h["exacto"], v["error"])
    for n, h in r.get("ESCALADOS", {}).items():
        v = h["variantes"][VAR]
        out[f"{n} s=0.7"] = (v["valor"] - (h["exacto"] if h["exacto"] is not None else EXACTO), v["error"])
    c = r["SLC"]["variantes"]["circuit"][VAR]
    out["objetivo s=1"] = (c["valor"] - EXACTO, c["error"])
    return out


def distintas(a, b):
    z = abs(a[0] - b[0]) / math.hypot(a[1], b[1])
    return z > 3, z


def main():
    res = {}
    print("=" * 96)
    print("PRUEBA DE DERIVA (REGLA_HERMANOS.md, ~09:50) · hermano π con s = 1 (exacto 1)")
    print("=" * 96)
    for r in ("1", "2"):
        e, a, b = cargar(f"inyeccion_{r}"), cargar(f"deriva_a{r}"), cargar(f"deriva_b{r}")
        if not (e and a and b):
            print(f"  cuenta {r}: faltan datos (entonces {bool(e)}, A {bool(a)}, B {bool(b)})")
            continue
        se, sa, sb = sesgos(e), sesgos(a), sesgos(b)
        k = "hermano_pi s=1"
        d_ae, z_ae = distintas(sa[k], se[k])
        d_ba, z_ba = distintas(sb[k], sa[k])
        d_be, z_be = distintas(sb[k], se[k])
        if not d_ae and not d_be:
            v = "PROPIO DE LA CADENA (reproducible con aprendizaje nuevo y una hora después)"
        elif not d_ae and d_ba:
            v = "DEL APRENDIZAJE (cada aprendizaje trae su error)"
        elif d_ae and not d_ba:
            v = "DERIVA DEL CHIP (el modelo caduca)"
        else:
            v = "MEZCLA"
        print(f"  cuenta {r}: π entonces {se[k][0]:+.4f} ± {se[k][1]:.4f} · A (mismo modelo, ahora) {sa[k][0]:+.4f} ± "
              f"{sa[k][1]:.4f} · B (modelo nuevo, ahora) {sb[k][0]:+.4f} ± {sb[k][1]:.4f}")
        print(f"     A−entonces {z_ae:.1f}σ · B−A {z_ba:.1f}σ · B−entonces {z_be:.1f}σ → {v}")
        res[r] = {"entonces": se, "A": sa, "B": sb, "veredicto": v, "z": {"A-entonces": z_ae, "B-A": z_ba, "B-entonces": z_be}}
        print("     descriptivo (sesgo ± σ):")
        for clave in ("hermano_pi s=0.7", "hermano_pi2 s=1", "hermano_3pi16 s=1", "hermano_5pi16 s=1", "objetivo s=1"):
            if clave in se and clave in sa and clave in sb:
                print(f"       {clave:18s} entonces {se[clave][0]:+.4f} ± {se[clave][1]:.4f} · A {sa[clave][0]:+.4f} ± "
                      f"{sa[clave][1]:.4f} · B {sb[clave][0]:+.4f} ± {sb[clave][1]:.4f}")
    vs = {x["veredicto"] for x in res.values()}
    if len(res) == 2:
        print("-" * 96)
        print("CONCLUSIÓN: " + (vs.pop() if len(vs) == 1 else "las dos cuentas difieren: " +
                                " | ".join(f"cuenta {r}: {x['veredicto']}" for r, x in res.items())))
    print("=" * 96)
    marca = datetime.now().astimezone()
    salida = RAIZ / "resultados" / "qpu" / f"regla_deriva_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), **res}, indent=2, ensure_ascii=False, default=list),
                      encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
