"""Elige la mejor cadena lineal de 15 qubits físicos de un backend (tarea C2 del agente C).

Coste (decidido por el vigilante, REVISAR.md 2026-11-28 12:05, opción 1):

    coste = PESO_CZ · Σ_aristas −ln(1 − e_CZ) + Σ_qubits −ln(1 − e_lectura)

con PESO_CZ = 8 (CZ por arista en `circuit`: 112 CZ / 14 aristas). Se descartan las aristas y los
qubits con error ≥ UMBRAL (0,5) o sin dato. La búsqueda recorre todos los caminos simples de
15 qubits del grafo de acoplamiento de CZ (ramificación y poda: el coste nunca baja al alargar el
camino, así que se corta en cuanto el coste parcial supera al mejor encontrado).

Uso (desde la raíz de reto4):
    .venv\\Scripts\\python.exe qpu\\elegir_qubits.py                 # FakeTorino, FakeFez, FakeMarrakesh
    .venv\\Scripts\\python.exe qpu\\elegir_qubits.py FakeTorino      # uno o varios backends falsos

Desde otro script: `from elegir_qubits import elegir_cadena; cadena = elegir_cadena(backend)["cadena"]`.
Funciona con cualquier backend cuyo `target` tenga las operaciones "cz" y "measure" con errores.
"""

import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.stdout.reconfigure(encoding="utf-8")

import guardia_qpu  # noqa: F401,E402

NUM_QUBITS_CADENA = 15
PESO_CZ = 8
UMBRAL = 0.5
# QPU_EXCLUIR_QUBITS="88,93": qubits físicos que no pueden entrar en la cadena (p. ej. un caso extremo
# de la foto de calibración). Sin la variable no se excluye nada.
EXCLUIDOS = {int(q) for q in os.environ.get("QPU_EXCLUIR_QUBITS", "").replace(" ", "").split(",") if q}


def _coste_error(e):
    return -math.log(1.0 - e)


def datos_error(backend, umbral=UMBRAL):
    """Devuelve (vecinos, coste_arista, coste_qubit, e_cz, e_lect) con solo lo utilizable."""
    target = backend.target
    e_lect = {}
    for (q,), props in target["measure"].items():
        if props is not None and props.error is not None and props.error < umbral and q not in EXCLUIDOS:
            e_lect[q] = props.error
    e_cz = {}
    for (a, b), props in target["cz"].items():
        if props is None or props.error is None or props.error >= umbral:
            continue
        if a not in e_lect or b not in e_lect:
            continue
        clave = (min(a, b), max(a, b))
        # Si hay dato en las dos direcciones, se toma el peor (conservador).
        e_cz[clave] = max(e_cz.get(clave, 0.0), props.error)
    vecinos = {}
    for a, b in e_cz:
        vecinos.setdefault(a, set()).add(b)
        vecinos.setdefault(b, set()).add(a)
    coste_arista = {k: _coste_error(v) for k, v in e_cz.items()}
    coste_qubit = {q: _coste_error(v) for q, v in e_lect.items()}
    return vecinos, coste_arista, coste_qubit, e_cz, e_lect


def elegir_cadena(backend, n=NUM_QUBITS_CADENA, peso_cz=PESO_CZ, umbral=UMBRAL):
    """Busca la cadena de `n` qubits conectados de menor coste. Devuelve un diccionario."""
    vecinos, c_ar, c_q, e_cz, e_lect = datos_error(backend, umbral)
    mejor = {"coste": math.inf, "cadena": None}
    explorados = 0

    def arista(a, b):
        return c_ar[(min(a, b), max(a, b))]

    def dfs(camino, en_camino, coste):
        nonlocal explorados
        explorados += 1
        if coste >= mejor["coste"]:
            return
        if len(camino) == n:
            # Cada camino aparece en los dos sentidos: se guarda solo con inicio < fin.
            if camino[0] < camino[-1]:
                mejor["coste"] = coste
                mejor["cadena"] = list(camino)
            return
        ultimo = camino[-1]
        for v in sorted(vecinos.get(ultimo, ())):
            if v in en_camino:
                continue
            camino.append(v)
            en_camino.add(v)
            dfs(camino, en_camino, coste + peso_cz * arista(ultimo, v) + c_q[v])
            en_camino.remove(v)
            camino.pop()

    for inicio in sorted(vecinos):
        dfs([inicio], {inicio}, c_q[inicio])

    cadena = mejor["cadena"]
    if cadena is None:
        raise RuntimeError(f"No hay ninguna cadena de {n} qubits utilizable en {backend.name}")
    validar_cadena(backend, cadena, n)
    pares = [(min(a, b), max(a, b)) for a, b in zip(cadena, cadena[1:])]
    return {
        "backend": backend.name,
        "cadena": cadena,
        "coste": mejor["coste"],
        "fidelidad_estimada": math.exp(-mejor["coste"]),
        "error_cz": [e_cz[p] for p in pares],
        "error_lectura": [e_lect[q] for q in cadena],
        "nodos_explorados": explorados,
        "parametros": {"n": n, "peso_cz": peso_cz, "umbral": umbral},
    }


def validar_cadena(backend, cadena, n=NUM_QUBITS_CADENA):
    """Comprueba que la cadena tiene `n` qubits distintos, conectados por CZ en el backend."""
    if len(cadena) != n or len(set(cadena)) != n:
        raise AssertionError(f"Cadena inválida (longitud o repetidos): {cadena}")
    cz = backend.target["cz"]
    for a, b in zip(cadena, cadena[1:]):
        if (a, b) not in cz and (b, a) not in cz:
            raise AssertionError(f"Qubits {a} y {b} no están conectados por CZ")
    if any(q >= backend.num_qubits for q in cadena):
        raise AssertionError("Qubit fuera de rango")


def _backend_falso(nombre):
    from qiskit_ibm_runtime import fake_provider

    return getattr(fake_provider, nombre)()


def main(nombres):
    import time

    resultados = []
    for nombre in nombres:
        backend = _backend_falso(nombre)
        t = time.time()
        r = elegir_cadena(backend)
        r["segundos"] = round(time.time() - t, 2)
        resultados.append(r)
        print(f"{nombre} ({backend.num_qubits} qubits): cadena {r['cadena']}")
        print(f"  coste {r['coste']:.4f}  fidelidad estimada {r['fidelidad_estimada']:.4f}  "
              f"e_CZ máx {max(r['error_cz']):.4f}  e_lect máx {max(r['error_lectura']):.4f}  "
              f"({r['nodos_explorados']} nodos, {r['segundos']} s)  VALIDA")
    salida = RAIZ / "resultados" / "qpu"
    salida.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().astimezone()
    ruta = salida / f"cadenas_{marca.strftime('%Y%m%d_%H%M%S')}.json"
    ruta.write_text(json.dumps({"fecha": marca.isoformat(), "resultados": resultados},
                               indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Guardado en {ruta.relative_to(RAIZ)}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["FakeTorino", "FakeFez", "FakeMarrakesh"])
