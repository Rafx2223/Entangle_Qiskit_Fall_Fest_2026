"""Combina todas las ejecuciones de SLC en la QPU con la regla fijada ANTES de ver resultados
(integrador, 28/11/2026 ~17:05):

  1. Método fijo: SLC con post-selección "edge" + TREX (variante "edge_trex").
  2. (v2, 28/11 ~19:50) Una ejecución es VÁLIDA si su espejo corto mitigado cumple |M − 1| ≤ 0,05:
     el espejo queda como ALARMA de fallos gruesos (layout, modelo o qubits rotos), no como filtro fino.
     Historia: la v1 (hasta ~19:50) exigía |M − 1| ≤ 2σ. Se cambió por dos motivos que NO usan el valor
     exacto ni el grader: (a) en las 6 ejecuciones de hardware M y circuit no están correlacionados
     (si M siguiera la calidad de cada ejecución, circuit debería seguirlo con pendiente ~2, según la
     comprobación 3), así que el corte a 2σ no selecciona mejores ejecuciones; (b) todos los espejos salen
     ~1 % por debajo de 1, y al bajar σ (≈ 0,006) el corte a 2σ pasa a medir ese sesgo propio del espejo
     y rechaza ejecuciones por ser precisas. 0,05 es la misma ventana de cordura de la normalización C/M.
  3. Valor final: media ponderada (pesos 1/σ²) de circuit de TODAS las ejecuciones válidas.
     Error combinado: 1/sqrt(Σ 1/σ²). Se informa también χ²/gl entre ejecuciones; si es > 1, se da
     además el error inflado por sqrt(χ²/gl) (más honesto), pero el valor enviado no cambia.

Lee los posprocesados de resultados/qpu/posprocesado_*.json (ejecución 1) y de
resultados/qpu/lote/*/posprocesado_*.json (modo lote). Si un mismo trabajo del Executor se
posprocesó varias veces, usa el posprocesado más reciente. No usa el valor exacto ni el grader.

Uso (desde reto4/):  .venv/bin/python qpu/combinar.py      (Windows: .venv\\Scripts\\python.exe)
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "resultados" / "qpu"
VARIANTE = "edge_trex"
VENTANA_ESPEJO = 0.05  # regla v2: válida si |M − 1| ≤ VENTANA_ESPEJO


def cargar():
    archivos = sorted(DIR.glob("posprocesado_*.json")) + sorted(DIR.glob("lote/*/posprocesado_*.json"))
    por_executor = {}
    for ruta in archivos:
        d = json.loads(ruta.read_text(encoding="utf-8"))
        jobs = d.get("jobs", {})
        if jobs.get("local") or "executor" not in jobs:
            continue  # pruebas locales: no cuentan
        jid = jobs["executor"]["job_id"]
        if jid not in por_executor or d["fecha"] > por_executor[jid][1]["fecha"]:
            por_executor[jid] = (ruta, d)
    return por_executor


def main():
    filas = []
    for jid, (ruta, d) in sorted(cargar().items(), key=lambda kv: kv[1][1]["fecha"]):
        r = d["resultados"].get("SLC")
        if r is None:
            continue
        var = r.get("variantes", {})
        m = var.get("espejo_corto", {}).get(VARIANTE)
        c = var.get("circuit", {}).get(VARIANTE)
        if not m or not c:
            filas.append({"executor": jid, "ruta": str(ruta.relative_to(RAIZ)), "valida": False,
                          "motivo": f"falta {VARIANTE} en espejo_corto o circuit"})
            continue
        z = abs(m["valor"] - 1) / m["error"] if m["error"] > 0 else math.inf
        filas.append({
            "executor": jid, "backend": d["jobs"]["executor"]["backend"],
            "aprendizaje": d["jobs"]["aprendizaje"]["job_id"], "ruta": str(ruta.relative_to(RAIZ)),
            "espejo": m["valor"], "sigma_espejo": m["error"], "z_espejo": z,
            "circuit": c["valor"], "sigma_circuit": c["error"],
            "fraccion_aceptada": c.get("fraccion_disparos_aceptados"),
            "valida": abs(m["valor"] - 1) <= VENTANA_ESPEJO,
            "motivo": "" if abs(m["valor"] - 1) <= VENTANA_ESPEJO else f"espejo corto fuera de ±{VENTANA_ESPEJO}"})

    print("=" * 96)
    print(f"COMBINACIÓN · SLC {VARIANTE} · regla v2: |M − 1| ≤ {VENTANA_ESPEJO} (ver docstring)")
    print("=" * 96)
    print(f"{'executor':22s} {'backend':14s} {'espejo ± σ':>18s} {'z':>5s} {'circuit ± σ':>18s} válida")
    for f in filas:
        if "espejo" not in f:
            print(f"{f['executor']:22s} {'':14s} {'':>18s} {'':>5s} {'':>18s} no ({f['motivo']})")
            continue
        print(f"{f['executor']:22s} {f['backend']:14s} {f['espejo']:+.4f} ± {f['sigma_espejo']:.4f} "
              f"{f['z_espejo']:5.2f} {f['circuit']:+.4f} ± {f['sigma_circuit']:.4f} "
              f"{'sí' if f['valida'] else 'NO (' + f['motivo'] + ')'}")

    validas = [f for f in filas if f.get("valida")]
    print("-" * 96)
    if not validas:
        sys.exit("Ninguna ejecución válida: no hay valor que enviar.")
    w = [1 / f["sigma_circuit"] ** 2 for f in validas]
    media = sum(wi * f["circuit"] for wi, f in zip(w, validas)) / sum(w)
    sigma = 1 / math.sqrt(sum(w))
    gl = len(validas) - 1
    chi2 = sum(wi * (f["circuit"] - media) ** 2 for wi, f in zip(w, validas))
    chi2_gl = chi2 / gl if gl > 0 else float("nan")
    sigma_inflada = sigma * math.sqrt(chi2_gl) if gl > 0 and chi2_gl > 1 else sigma
    print(f"Ejecuciones válidas: {len(validas)} de {len(filas)}")
    print(f"χ²/gl entre ejecuciones: {chi2_gl:.2f}" + ("" if gl > 0 else " (hace falta más de una)"))
    print(f"VALOR COMBINADO (enviar este): {media:+.4f} ± {sigma:.4f}"
          + (f"   [error inflado por χ²: ± {sigma_inflada:.4f}]" if sigma_inflada > sigma else ""))
    print("=" * 96)

    marca = datetime.now().astimezone()
    salida = DIR / f"combinado_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    salida.write_text(json.dumps({"fecha": marca.isoformat(), "variante": VARIANTE,
                                  "regla": __doc__, "ventana_espejo": VENTANA_ESPEJO, "ejecuciones": filas,
                                  "valor": media, "error": sigma, "error_inflado": sigma_inflada,
                                  "chi2_gl": chi2_gl, "n_validas": len(validas)},
                                 indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Guardado en {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
