"""A8 · calibrar la escala del modelo con el espejo corto (encargo del integrador, 28/11 ~19:20).

Idea: mitigar con el modelo aprendido × s para varias s, medir el espejo corto M(s), buscar s* tal que
M(s*) = 1 (SOLO con el espejo) y tomar C(s*) de `circuit`. El exacto solo evalúa al final (regla 3).

Montaje (el de A7, slc/comprobacion3.py): FakeKingston, layout del modelo, SLC sin post-selección ni
TREX ("sin_ps_sin_trex"), opciones de la QPU (lote v2), 4096 aleatorizaciones × 1 disparo, Aer MPS sin
truncamiento con el ruido de capa completa de slc.ruido_capa.
- Modelo aprendido L = resultados/comun/modelo_ruido_ibm_kingston_20261128.json.
- Ruido verdadero = L × t (PauliLindbladMap.scale_rates). El método NO conoce t.
- Mitigación con L × s.

Uso (desde reto4/):
  .venv\\Scripts\\python.exe src\\slc\\comprobacion_a8.py ejecutar <t> <s> <elemento> [aleat] [semilla]
      elemento: circuit | espejo_corto
      salida: resultados/slc/a8/a8_<elemento>_t<t>_s<s>_<aleat>x1_semilla<semilla>.json
  .venv\\Scripts\\python.exe src\\slc\\comprobacion_a8.py analizar
      salida: resultados/slc/a8/resumen.json (si existe, resumen_v2.json, ...)

Análisis (por cada t):
1. Ajuste lineal ponderado (pesos 1/σ_M²) M(s) = a + b·s con la covarianza de los parámetros sacada de
   σ(M). s* = (1 − a)/b; σ(s*)² = gᵀ·Cov·g, g = (−1/b, −(1 − a)/b²). Se dan los residuos (en σ) y χ²/gl.
   Si el ajuste no parece lineal, solo se avisa: cambiar a cuadrático lo decide el integrador.
2. C(s*) por interpolación lineal entre los dos puntos de `circuit` que rodean s*:
   C* = (1 − w)·C_i + w·C_j, w = (s* − s_i)/(s_j − s_i);
   σ(C*)² = (1 − w)²·σ_i² + w²·σ_j² + (dC/ds·σ(s*))², dC/ds = (C_j − C_i)/(s_j − s_i).
   Si s* cae fuera de las s con `circuit`, no se extrapola: se avisa. Excepción (instrucción del
   integrador, 28/11 19:53): en el caso 2 solo hay `circuit` en s = 1,0 y 1,1; si s* < 1,0 se extrapola
   con la recta de ese tramo y se marca ("extrapolado"). El ajuste de M(s) usa solo s = 1,0–1,3
   (S_REJILLA). La linealidad de C(s) se comprueba solo en el caso 1 (ajuste lineal de los 4 puntos).
3. Comparación con C(1) y con C(1)/M(1), σ(C/M) = |C/M|·√((σC/C)² + (σM/M)²).
4. γ_C y γ_M de cada s.

Criterio (fijado por el integrador ANTES de ver resultados):
- Caso 1 (t = 1,15): |C* − exacto| ≤ 2σ(C*) y |C* − exacto| < |C(1) − exacto|.
- Caso 2 (t = 1,0): |s* − 1| ≤ 2σ(s*) y |C* − exacto| ≤ 2σ(C*).
El método se aprueba solo si se cumplen los dos.
"""

import datetime
import json
import math
import pathlib
import sys
import time

_SRC = pathlib.Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import guardia_qpu  # noqa: F401,E402

import numpy as np  # noqa: E402

RAIZ = _SRC.parent
MODELO = RAIZ / "resultados" / "comun" / "modelo_ruido_ibm_kingston_20261128.json"
SALIDA = RAIZ / "resultados" / "slc" / "a8"
OPCIONES_SLC_QPU = {"incluir_sin_mitigar": False}  # = qpu/ejecutar_qpu.py, OPCIONES_SLC (lote v2)
VARIANTE = "sin_ps_sin_trex"
T_CASO = {1.15: "caso 1 (principal)", 1.0: "caso 2 (control)"}
S_REJILLA = (1.0, 1.1, 1.2, 1.3)  # espejos que entran en el ajuste de M(s)


def nombre_archivo(elemento, t, s, aleat, semilla):
    return f"a8_{elemento}_t{t:.2f}_s{s:.2f}_{aleat}x1_semilla{semilla}.json"


def ejecutar(t, s, elemento, aleat, semilla):
    from qiskit_ibm_runtime import QuantumProgram
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    from comun.modelo_ruido_io import cargar_modelo
    from comun.preparacion import encajonar, observable_isa, transpilar
    from problema import build_problem
    from slc import ruido_capa
    from slc.pipeline import espejo_corto, posprocesar, preparar_items

    if elemento not in ("circuit", "espejo_corto"):
        raise ValueError("elemento: circuit | espejo_corto")
    ruta = SALIDA / nombre_archivo(elemento, t, s, aleat, semilla)
    if ruta.exists():
        raise FileExistsError(f"{ruta} ya existe (regla 8: no se sobrescribe)")
    t0 = time.time()

    backend = FakeKingston()
    circuit, _, obs = build_problem()
    aprendido, meta_modelo = cargar_modelo(MODELO)
    layout = list(meta_modelo["layout"])
    verdadero = {ref: plm.scale_rates(t) for ref, plm in aprendido.items()}
    mitigacion = {ref: plm.scale_rates(s) for ref, plm in aprendido.items()}

    qc = circuit if elemento == "circuit" else espejo_corto()
    boxed, _ = encajonar(transpilar(qc, backend, layout))
    obs_isa = observable_isa(obs, layout, backend.num_qubits)

    program = QuantumProgram(shots=1, noise_maps=mitigacion)
    kw = {"boxed_espejo_corto": boxed} if elemento == "espejo_corto" else {}
    meta = preparar_items(program, boxed, obs_isa, mitigacion, backend, layout=layout, observable=obs,
                          num_randomizations=aleat, elementos=(elemento,), **OPCIONES_SLC_QPU, **kw)
    meta = json.loads(json.dumps(meta))
    m = meta["circuitos"][elemento]
    t_clasico = time.time() - t0
    print(f"t={t} s={s} {elemento}: γ = {m['gamma']:.4f} (γ² {m['gamma'] ** 2:.3f}), sesgo acotado "
          f"{m['sesgo_acotado']:.2e}, parte clásica {t_clasico:.0f} s", flush=True)

    t1 = time.time()
    res, n_errores = ruido_capa.ejecutar(program, verdadero, semilla)
    t_exec = time.time() - t1
    if n_errores != [16]:
        raise RuntimeError(f"Se esperaban 16 errores de capa por circuito y hay {n_errores}")
    salida = posprocesar(res, meta, None)
    variantes = salida["variantes"][elemento]
    v = variantes[VARIANTE]
    # Aquí NO se compara con el exacto: eso solo se hace en `analizar` (regla 3).
    print(f"  {VARIANTE}: {v['valor']:.5f} ± {v['error']:.5f} | Executor {t_exec:.0f} s", flush=True)

    datos = {
        "AVISO": "Simulación (ruido de ibm_kingston × t inyectado). El exacto NO se usa aquí (regla 3).",
        "tarea": "A8 · calibrar la escala del modelo con el espejo corto",
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": "FakeKingston", "modelo_aprendido": str(MODELO.relative_to(RAIZ)),
        "factor_t_ruido_verdadero": t, "factor_s_modelo_mitigacion": s,
        "elemento": elemento, "semilla_simulador": semilla,
        "aleatorizaciones": aleat, "disparos_por_aleatorizacion": 1,
        "opciones_pipeline": {**OPCIONES_SLC_QPU, "num_randomizations": aleat},
        "aer": "matrix_product_state sin truncamiento; único ruido: el modelo aprendido × t de capa "
               "completa (14 qubits, con diafonía) tras las CZ de cada caja (slc.ruido_capa)",
        "errores_de_capa_por_circuito": n_errores,
        "variante": VARIANTE, "valor": v,
        "metadatos": meta, "variantes": variantes,
        "segundos_clasico": t_clasico, "segundos_executor": t_exec,
    }
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ), f"({time.time() - t0:.0f} s)", flush=True)


# --- análisis --------------------------------------------------------------------------------------

def ajuste_lineal(s, y, sy):
    """Mínimos cuadrados ponderados y = a + b·s. Devuelve (a, b, Cov, residuos_en_sigma, χ², gl)."""
    s, y, sy = map(np.asarray, (s, y, sy))
    A = np.vstack([np.ones_like(s), s]).T
    W = np.diag(1 / sy ** 2)
    cov = np.linalg.inv(A.T @ W @ A)
    a, b = cov @ A.T @ W @ y
    res = (y - (a + b * s)) / sy
    return float(a), float(b), cov, res, float(np.sum(res ** 2)), len(s) - 2


def raiz_y_error(a, b, cov, objetivo=1.0):
    s_est = (objetivo - a) / b
    g = np.array([-1 / b, -(objetivo - a) / b ** 2])
    return float(s_est), float(math.sqrt(g @ cov @ g))


def _recta(si, ci, ei, sj, cj, ej, s_est, sigma_s):
    w = (s_est - si) / (sj - si)
    c = (1 - w) * ci + w * cj
    pendiente = (cj - ci) / (sj - si)
    e_interp = math.hypot((1 - w) * ei, w * ej)
    e_s = abs(pendiente) * sigma_s
    return {"C": c, "sigma": math.hypot(e_interp, e_s), "sigma_interpolacion": e_interp,
            "sigma_por_s": e_s, "dC_ds": pendiente, "entre": [si, sj], "w": w, "extrapolado": False}


def interpolar(puntos, s_est, sigma_s, extrapolar_abajo=False):
    """puntos: lista ordenada de (s, C, σC). Devuelve dict o None si s_est cae fuera.
    extrapolar_abajo=True (caso 2, instrucción del integrador 19:53): si s_est < primer punto, recta
    del primer tramo, marcada con "extrapolado": True. (La misma fórmula sirve: w < 0.)"""
    for (si, ci, ei), (sj, cj, ej) in zip(puntos, puntos[1:]):
        if si <= s_est <= sj:
            return _recta(si, ci, ei, sj, cj, ej, s_est, sigma_s)
    if extrapolar_abajo and len(puntos) >= 2 and s_est < puntos[0][0]:
        (si, ci, ei), (sj, cj, ej) = puntos[0], puntos[1]
        return {**_recta(si, ci, ei, sj, cj, ej, s_est, sigma_s), "extrapolado": True}
    return None


def analizar():
    from scipy.stats import chi2 as chi2_dist

    from comun.referencia import cargar_referencia

    datos = {}
    for ruta in sorted(SALIDA.glob("a8_*_4096x1_semilla*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        clave = (d["factor_t_ruido_verdadero"], d["elemento"], d["factor_s_modelo_mitigacion"])
        if clave in datos:
            raise RuntimeError(f"Dos archivos para {clave}: {datos[clave][1]} y {ruta.name} (PREGUNTAR)")
        datos[clave] = (d, ruta.name)

    def puntos(t, elemento):
        return sorted((s, d["valor"]["valor"], d["valor"]["error"],
                       d["metadatos"]["circuitos"][elemento]["gamma"], f)
                      for (tt, e, s), (d, f) in datos.items() if tt == t and e == elemento)

    salida = {"AVISO": "Simulación; el exacto es solo para evaluar al final (regla 3).",
              "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "criterio": {"caso 1 (t=1,15)": "|C* − ex| ≤ 2σ(C*) y |C* − ex| < |C(1) − ex|",
                           "caso 2 (t=1,0)": "|s* − 1| ≤ 2σ(s*) y |C* − ex| ≤ 2σ(C*)",
                           "aprobado": "solo si se cumplen los dos casos"},
              "casos": {}}
    exacto = None
    for t in sorted({k[0] for k in datos}, reverse=True):
        caso = {"t": t, "nombre": T_CASO.get(t, "otro")}
        pm, pc = puntos(t, "espejo_corto"), puntos(t, "circuit")
        caso["espejo_corto"] = [{"s": s, "M": m, "sigma_M": e, "gamma_M": g, "archivo": f}
                                for s, m, e, g, f in pm]
        caso["circuit"] = [{"s": s, "C": c, "sigma_C": e, "gamma_C": g, "archivo": f}
                           for s, c, e, g, f in pc]
        print(f"\n== t = {t} · {caso['nombre']}")
        for s, m, e, g, _ in pm:
            print(f"  espejo s={s:.2f}: M {m:.4f} ± {e:.4f}  γ_M {g:.3f} (γ² {g * g:.3f})")
        for s, c, e, g, _ in pc:
            print(f"  circuit s={s:.2f}: C {c:.4f} ± {e:.4f}  γ_C {g:.3f} (γ² {g * g:.3f})")
        pm_aj = [p for p in pm if p[0] in S_REJILLA]  # el ajuste usa SOLO los 4 espejos de la rejilla
        if len(pm_aj) != len(pm):
            print(f"  espejos fuera de la rejilla, NO entran en el ajuste: {[p[0] for p in pm if p not in pm_aj]}")
        if len(pm_aj) < 3:
            print("  faltan espejos para el ajuste (≥ 3)")
            salida["casos"][str(t)] = caso
            continue
        a, b, cov, res, chi2, gl = ajuste_lineal([p[0] for p in pm_aj], [p[1] for p in pm_aj],
                                                 [p[2] for p in pm_aj])
        s_est, sig_s = raiz_y_error(a, b, cov)
        p_valor = float(chi2_dist.sf(chi2, gl)) if gl > 0 else float("nan")
        aviso_lineal = bool(gl > 0 and (p_valor < 0.05 or np.any(np.abs(res) > 2)))
        caso["ajuste"] = {"a": a, "b": b, "cov": cov.tolist(), "residuos_sigma": res.tolist(),
                          "chi2": chi2, "gl": gl, "chi2_gl": chi2 / gl if gl else float("nan"),
                          "p_valor": p_valor, "aviso_no_lineal": aviso_lineal,
                          "s_estrella": s_est, "sigma_s_estrella": sig_s}
        print(f"  ajuste M = {a:.4f} + {b:.4f}·s; residuos (σ) {np.round(res, 2).tolist()}; "
              f"χ²/gl {chi2:.2f}/{gl} (p {p_valor:.2f})" + ("  ¡AVISO: NO LINEAL? PREGUNTAR!" if aviso_lineal else ""))
        print(f"  s* = {s_est:.4f} ± {sig_s:.4f}  (|s* − 1| = {abs(s_est - 1) / sig_s:.2f}σ)")
        if t == 1.15 and len(pc) >= 3:  # linealidad de C(s): solo en el caso 1 (integrador, 19:53)
            ac, bc, _, rc, chi2c, glc = ajuste_lineal([p[0] for p in pc], [p[1] for p in pc], [p[2] for p in pc])
            pc_val = float(chi2_dist.sf(chi2c, glc)) if glc > 0 else float("nan")
            caso["linealidad_C"] = {"a": ac, "b": bc, "residuos_sigma": rc.tolist(), "chi2": chi2c, "gl": glc,
                                    "p_valor": pc_val,
                                    "aviso_no_lineal": bool(glc > 0 and (pc_val < 0.05 or np.any(np.abs(rc) > 2)))}
            print(f"  linealidad C(s): C = {ac:.4f} + {bc:.4f}·s; residuos (σ) {np.round(rc, 2).tolist()}; "
                  f"χ²/gl {chi2c:.2f}/{glc} (p {pc_val:.2f})")
        if len(pc) >= 2:
            # Caso 2: solo circuit en s = 1,0 y 1,1; extrapolación lineal si s* < 1,0 (integrador, 19:53).
            ip = interpolar([(s, c, e) for s, c, e, _, _ in pc], s_est, sig_s, extrapolar_abajo=(t == 1.0))
            caso["C_estrella"] = ip
            if ip is None:
                print(f"  s* fuera de las s con circuit {[p[0] for p in pc]}: no se extrapola (PREGUNTAR)")
            else:
                print(f"  C(s*) = {ip['C']:.4f} ± {ip['sigma']:.4f} (interp. {ip['sigma_interpolacion']:.4f} "
                      f"⊕ s* {ip['sigma_por_s']:.4f}), tramo s = {ip['entre']}"
                      + ("  [EXTRAPOLADO por debajo de 1,0]" if ip["extrapolado"] else ""))
        c1 = next((p for p in pc if p[0] == 1.0), None)
        m1 = next((p for p in pm if p[0] == 1.0), None)
        if c1 and m1:
            r = c1[1] / m1[1]
            sr = abs(r) * math.hypot(c1[2] / c1[1], m1[2] / m1[1])
            caso["C_1"] = {"C": c1[1], "sigma": c1[2]}
            caso["C_sobre_M_1"] = {"valor": r, "sigma": sr}
            print(f"  C(1) = {c1[1]:.4f} ± {c1[2]:.4f};  C/M en s=1 = {r:.4f} ± {sr:.4f}")

        # --- evaluación con el exacto (solo aquí, al final) ---
        ip = caso.get("C_estrella")
        if ip is not None and "C_1" in caso:
            exacto = exacto if exacto is not None else cargar_referencia()["circuit"]
            ev = {"exacto_calibracion": exacto,
                  "err_C_estrella": abs(ip["C"] - exacto), "err_C_estrella_sigmas": abs(ip["C"] - exacto) / ip["sigma"],
                  "err_C_1": abs(caso["C_1"]["C"] - exacto),
                  "err_C_1_sigmas": abs(caso["C_1"]["C"] - exacto) / caso["C_1"]["sigma"],
                  "err_C_sobre_M_1": abs(caso["C_sobre_M_1"]["valor"] - exacto),
                  "err_C_sobre_M_1_sigmas": abs(caso["C_sobre_M_1"]["valor"] - exacto) / caso["C_sobre_M_1"]["sigma"]}
            if t == 1.15:
                ev["cumple"] = bool(ev["err_C_estrella_sigmas"] <= 2 and ev["err_C_estrella"] < ev["err_C_1"])
            elif t == 1.0:
                ev["s_estrella_compatible_1"] = bool(abs(s_est - 1) <= 2 * sig_s)
                ev["cumple"] = bool(ev["s_estrella_compatible_1"] and ev["err_C_estrella_sigmas"] <= 2)
            caso["evaluacion"] = ev
            print(f"  EVALUACIÓN: |C* − ex| {ev['err_C_estrella']:.4f} ({ev['err_C_estrella_sigmas']:.2f}σ); "
                  f"|C(1) − ex| {ev['err_C_1']:.4f} ({ev['err_C_1_sigmas']:.2f}σ); "
                  f"|C/M − ex| {ev['err_C_sobre_M_1']:.4f} ({ev['err_C_sobre_M_1_sigmas']:.2f}σ)"
                  + (f"  → cumple: {ev['cumple']}" if "cumple" in ev else ""))
        salida["casos"][str(t)] = caso

    c1 = salida["casos"].get("1.15", {}).get("evaluacion", {}).get("cumple")
    c2 = salida["casos"].get("1.0", {}).get("evaluacion", {}).get("cumple")
    salida["metodo_aprobado"] = (c1 and c2) if (c1 is not None and c2 is not None) else None
    print(f"\nMétodo aprobado: {salida['metodo_aprobado']} (None = faltan datos)")
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / "resumen.json"
    k = 2
    while ruta.exists():
        ruta = SALIDA / f"resumen_v{k}.json"
        k += 1
    ruta.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print("guardado:", ruta.relative_to(RAIZ) if ruta.is_relative_to(RAIZ) else ruta)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) >= 2 and sys.argv[1] == "analizar":
        analizar()
    elif len(sys.argv) >= 5 and sys.argv[1] == "ejecutar":
        t, s, elemento = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        aleat = int(sys.argv[5]) if len(sys.argv) > 5 else 4096
        semilla = int(sys.argv[6]) if len(sys.argv) > 6 else 1
        ejecutar(t, s, elemento, aleat, semilla)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
