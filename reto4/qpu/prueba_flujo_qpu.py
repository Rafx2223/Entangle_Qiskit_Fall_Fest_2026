"""Prueba de la lógica de la rama real de `ejecutar_qpu.py` (`flujo_qpu`) con dobles locales.

No toca la guardia ni pone QPU_PERMITIDO: no se crea ningún QiskitRuntimeService. El «servicio» es
un objeto local que devuelve FakeTorino; el «NoiseLearnerV3» valida las opciones con
`NoiseLearnerV3Options` y devuelve el aprendizaje sustituto; el «Executor» solo guarda el programa
(no simula). Las respuestas a `input()` se simulan. `jobs.json` y los metadatos van a
`resultados/qpu/prueba_flujo_<fecha>/`, nunca a `qpu/jobs.json`.

Casos: (1) todo nuevo → envía los dos trabajos; (2) repetir → reutiliza los dos y no envía nada;
(3) solo existe el aprendizaje → lo reutiliza (con su backend y su cadena) y envía el Executor;
(4) la persona responde «no» → no se envía nada; (5) el aprendizaje reutilizado está en ERROR → se
para sin enviar nada.
"""

import builtins
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "qpu"))
sys.stdout.reconfigure(encoding="utf-8")

import guardia_qpu  # noqa: F401,E402

import ejecutar_qpu as E  # noqa: E402

# Estas pruebas comprueban el flujo de envío, no la calibración: la cadena de FakeTorino tiene casos
# extremos (lectura q82, T2 q80) que activarían el aviso del lote v2 y pedirían una respuesta más.
E.UMBRALES_CALIBRACION.update(cz=1.0, lectura=1.0, t1_us=0.0, t2_us=0.0)

ENVIOS = []


class _Nombre:
    def __init__(self, name):
        self.name = name


class TrabajoDoble:
    def __init__(self, job_id, backend_name, resultado):
        self._id, self._backend, self._resultado = job_id, backend_name, resultado

    def job_id(self):
        return self._id

    def status(self):
        return getattr(self, "estado", "DONE")

    def usage(self):
        return getattr(self, "uso", 60.0)

    def backend(self):
        return _Nombre(self._backend)

    def result(self):
        return self._resultado


class ServicioDoble:
    def __init__(self):
        from qiskit_ibm_runtime.fake_provider import FakeTorino

        self._backend = FakeTorino()
        self.trabajos = {}
        self.llamadas_backend = []

    def least_busy(self, **kw):
        assert kw.get("operational") is True and kw.get("simulator") is False
        assert kw.get("use_fractional_gates") is True, "least_busy debe filtrar por fraccionarias"
        return _Nombre(self._backend.name)

    def backend(self, nombre, **kw):
        self.llamadas_backend.append((nombre, kw))
        assert kw.get("use_fractional_gates") is True, "hay que pedir use_fractional_gates=True"
        assert nombre == self._backend.name
        return self._backend

    def job(self, job_id):
        return self.trabajos[job_id]


def fabricas(servicio):
    import _sustitutos as sus
    from qiskit_ibm_runtime.options_models import NoiseLearnerV3Options
    from qiskit_ibm_runtime.results.noise_learner_v3 import NoiseLearnerV3Result, NoiseLearnerV3Results
    from qiskit.quantum_info import QubitSparsePauliList

    class NoiseLearnerDoble:
        def __init__(self, mode, options):
            NoiseLearnerV3Options(**options)  # mismas validaciones que el de verdad
            self.backend = mode

        def run(self, instrucciones):
            instrucciones = list(instrucciones)
            # Encajonado de referencia para el modelo sustituto: `circuit` con la misma cadena.
            boxed = PROBLEMA["encajonados"]["circuit"]
            modelo = sus.modelo_sustituto(instrucciones, boxed, self.backend)
            datos = []
            for ins in instrucciones:
                ref = E.ref_de(ins)
                mapa = modelo[ref] if ref else sus.medida_sustituta(boxed, self.backend)
                gens = [QubitSparsePauliList.from_sparse_list([(e, i)], num_qubits=mapa.num_qubits)
                        for e, i, _ in mapa.to_sparse_list()]
                datos.append(NoiseLearnerV3Result.from_generators(
                    gens, [t for _, _, t in mapa.to_sparse_list()]))
            jid = f"nl-doble-{len(ENVIOS)}"
            servicio.trabajos[jid] = TrabajoDoble(jid, self.backend.name, NoiseLearnerV3Results(datos))
            ENVIOS.append(("aprendizaje", jid, len(instrucciones)))
            return servicio.trabajos[jid]

    class ExecutorDoble:
        def __init__(self, mode):
            self.backend = mode

        def run(self, program):
            jid = f"ex-doble-{len(ENVIOS)}"
            servicio.trabajos[jid] = TrabajoDoble(jid, self.backend.name, None)
            ENVIOS.append(("executor", jid, len(program.items)))
            ALEATORIZACIONES_ENVIADAS.append(sorted({int(it.shape[0]) for it in program.items}))
            return servicio.trabajos[jid]

    return NoiseLearnerDoble, ExecutorDoble


PROBLEMA = {}
ALEATORIZACIONES_ENVIADAS = []


def main():
    # Esta prueba es de la lógica de envío: usa los pipelines sustitutos (rápidos) aunque existan los
    # reales, para no repetir varias veces los ~4 min de cotas de SLC.
    import _sustitutos as sus

    E.cargar_modulos = lambda: (sus, {"SLC": sus.SLCSustituto, "PNA": sus.PNASustituto},
                                {"comun": "SUSTITUTO", "SLC": "SUSTITUTO", "PNA": "SUSTITUTO"})
    carpeta = RAIZ / "resultados" / "qpu" / f"prueba_flujo_{E.ahora().strftime('%Y%m%d_%H%M%S')}"
    carpeta.mkdir(parents=True, exist_ok=False)
    E.RUTA_JOBS = carpeta / "jobs.json"
    E.DIR_RESULTADOS = carpeta
    servicio = ServicioDoble()
    NL, EX = fabricas(servicio)

    # Guardar el problema preparado para que el aprendizaje doble use el mismo encajonado.
    original = E.preparar_problema

    def preparar_y_guardar(backend, layout, comun):
        PROBLEMA.update(original(backend, layout, comun))
        return PROBLEMA

    E.preparar_problema = preparar_y_guardar
    respuestas = []
    builtins.input = lambda texto="": respuestas.pop(0)

    # (4) la persona dice «no» al primer trabajo → no se envía nada
    respuestas[:] = ["no"]
    try:
        E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
        raise AssertionError("debía cancelar")
    except SystemExit as e:
        print("caso 4:", e)
    assert ENVIOS == [] and not E.RUTA_JOBS.exists(), "no debía enviar nada ni crear jobs.json"

    # (1) todo nuevo → dos envíos
    respuestas[:] = ["si", "si"]
    E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
    jobs = json.loads(E.RUTA_JOBS.read_text(encoding="utf-8"))
    assert [k for k, _, _ in ENVIOS] == ["aprendizaje", "executor"], ENVIOS
    assert set(jobs) - {"calibracion"} == {"aprendizaje", "executor"}
    assert (RAIZ / jobs["executor"]["metadatos"]).exists()
    assert jobs["aprendizaje"]["layout"] == jobs["executor"]["layout"]
    print("caso 1: OK", ENVIOS)

    # (2) repetir → reutiliza ambos, sin envíos nuevos
    n = len(ENVIOS)
    respuestas[:] = []
    E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
    assert len(ENVIOS) == n, "no debía reenviar nada"
    print("caso 2: OK (sin reenvíos)")

    # (3) solo el aprendizaje → lo reutiliza y envía el Executor con la misma cadena
    del jobs["executor"]
    jobs["aprendizaje"]["layout"] = list(jobs["aprendizaje"]["layout"])
    E.RUTA_JOBS.write_text(json.dumps(jobs, indent=2), encoding="utf-8")
    respuestas[:] = ["si"]
    E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
    jobs2 = json.loads(E.RUTA_JOBS.read_text(encoding="utf-8"))
    assert [k for k, _, _ in ENVIOS[n:]] == ["executor"], ENVIOS[n:]
    assert jobs2["aprendizaje"]["job_id"] == jobs["aprendizaje"]["job_id"]
    assert jobs2["executor"]["layout"] == jobs["aprendizaje"]["layout"]
    print("caso 3: OK", ENVIOS[n:])

    # (5) el aprendizaje reutilizado terminó en ERROR → se para sin enviar nada
    servicio.trabajos[jobs2["aprendizaje"]["job_id"]].estado = "ERROR"
    m = len(ENVIOS)
    respuestas[:] = ["si", "si"]
    try:
        E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
        raise AssertionError("debía pararse con el aprendizaje en ERROR")
    except SystemExit as e:
        print("caso 5:", str(e).splitlines()[0])
    assert len(ENVIOS) == m, "no debía enviar nada"

    # (6) el aprendizaje costó 430 s (de 450; con el lote v2 de 2 elementos, 400 s aún cabían): el Executor de 16 × 4096 ya no cabe → propone menos
    # aleatorizaciones; la persona acepta con «si» → se envía con la propuesta.
    servicio.trabajos[jobs2["aprendizaje"]["job_id"]].estado = "DONE"
    servicio.trabajos[jobs2["aprendizaje"]["job_id"]].uso = 430.0
    j = json.loads(E.RUTA_JOBS.read_text(encoding="utf-8"))
    del j["executor"]
    E.RUTA_JOBS.write_text(json.dumps(j, indent=2), encoding="utf-8")
    E.NUM_RANDOMIZATIONS_SLC = E.NUM_RANDOMIZATIONS_PNA = 4096
    E.SHOTS_POR_ALEATORIZACION = 16
    respuestas[:] = ["si", "si"]  # aceptar la propuesta y luego confirmar el envío
    E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
    enviadas = ALEATORIZACIONES_ENVIADAS[-1]
    assert enviadas and max(enviadas) < 4096, enviadas  # 4096 = valor puesto para este caso
    print(f"caso 6: OK (uso real 430 s → Executor enviado con {enviadas} aleatorizaciones)")

    # (7) igual, pero la persona responde «no» a la propuesta → no se envía el Executor
    j = json.loads(E.RUTA_JOBS.read_text(encoding="utf-8"))
    del j["executor"]
    E.RUTA_JOBS.write_text(json.dumps(j, indent=2), encoding="utf-8")
    E.NUM_RANDOMIZATIONS_SLC = E.NUM_RANDOMIZATIONS_PNA = 4096
    m = len(ENVIOS)
    respuestas[:] = ["no"]
    try:
        E.flujo_qpu(servicio, "instancia-de-prueba", NL, EX)
        raise AssertionError("debía parar")
    except SystemExit as e:
        print("caso 7:", str(e)[:70])
    assert len(ENVIOS) == m, "no debía enviar nada"
    assert all(kw.get("use_fractional_gates") for _, kw in servicio.llamadas_backend)
    print(f"TODO OK. Llamadas a service.backend: {len(servicio.llamadas_backend)}, todas con "
          f"use_fractional_gates=True. Archivos en {carpeta.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
