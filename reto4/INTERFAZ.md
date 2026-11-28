# INTERFAZ: lo que comparten los agentes (modo multiagente)

Este archivo fija qué carpeta es de quién y qué forma tienen las piezas que unos agentes usan de
otros. **Solo lo editan personas.** Si a un agente algo de aquí no le encaja (por ejemplo, con la API
real), **no se adapta por su cuenta**: para y pregunta a su vigilante (`CLAUDE.md`, sección 8), y
una persona decide y, si hace falta, edita este archivo.

## 1. Carpetas y dueños

Cada agente escribe **solo** en sus carpetas. Puede leer todo lo demás.

| Agente | Rama | Escribe en | Usa de otros |
|---|---|---|---|
| A · ruido + SLC | `agente-a-slc` | `src/comun/`, `src/slc/`, `resultados/comun/`, `resultados/slc/`, `agentes/A/` | — |
| B · PNA | `agente-b-pna` | `src/pna/`, `resultados/pna/`, `agentes/B/` | `src/comun/`, `resultados/comun/` (de A) |
| C · scripts de QPU | `agente-c-qpu` | `qpu/`, `resultados/qpu/`, `agentes/C/`, `INSTRUCCIONES_QPU.md` | `src/comun/`, `src/slc/`, `src/pna/` |
| D · líneas base (opcional) | `agente-d-base` | `src/base/`, `resultados/base/`, `agentes/D/` | `src/comun/` si existe |

Nadie toca: `src/problema.py`, `src/guardia_qpu.py`, `src/comprobar_entorno.py`, `CLAUDE.md`,
`INTERFAZ.md`, `TAREAS.md`, ni los `PROGRESO.md`, `REVISAR.md` e `INFORME.md` de la raíz (esos son
del modo de un solo agente; en modo multiagente el `INFORME.md` de la raíz lo escribe una persona al
final).

## 2. `src/comun/` (dueño: A, prioridad máxima)

A lo escribe **lo primero** y lo deja en un commit marcado `LISTO PARA SINCRONIZAR` en su
`PROGRESO.md`, para que una persona lo lleve a `main` y lo reciban B y C.

`src/comun/preparacion.py`:

- `elegir_layout(backend, circuito) -> list[int]`: cadena de 15 qubits físicos
  (`optimization_level=3`, como en el laboratorio SLC).
- `transpilar(circuito, backend, layout) -> QuantumCircuit`: `measure_active()` sobre una copia y
  transpilado con `initial_layout=layout`, `optimization_level=0` (mantiene las capas de CZ).
- `encajonar(circuito_isa) -> (boxed_circuit, unique_2q)`: siempre con estos ajustes, para que todos
  los agentes usen exactamente las mismas cajas y refs:
  `twirling_strategy="active"`, `inject_noise_strategy="individual_modification"`,
  `inject_noise_site="after"`, `inject_noise_targets="gates"`, `measure_annotations="all"`.
  `find_unique_box_instructions(..., normalize_annotations=None, undress_boxes=True)`.
- `observable_isa(observable, layout, num_qubits_backend) -> SparsePauliOp`.

`src/comun/modelo_ruido_io.py`:

- `guardar_modelo(ruta, modelo, metadatos)` y `cargar_modelo(ruta) -> (modelo, metadatos)`, con el
  formato de la sección 3. `modelo` es un diccionario `ref -> PauliLindbladMap` (o el tipo que
  devuelva `NoiseLearnerV3Result.to_pauli_lindblad_map()`; mirar la API real).

`src/comun/referencia.py`: valores exactos con `Statevector` (solo para calibrar, regla 3 de
`CLAUDE.md`), guardados en `resultados/comun/referencia_local.json`.

## 3. Formato del modelo de ruido (`resultados/comun/modelo_ruido_<backend>.json`)

```json
{
  "backend": "FakeTorino",
  "fecha": "2026-11-28T12:00:00+01:00",
  "receta": "texto: de dónde salen las tasas (vía c de T4) y cómo se inyectan",
  "layout": [0, 1, 2],
  "capas": [
    {
      "ref": "ref de la anotación InjectNoise de esta capa única",
      "qubits": [0, 1, 2],
      "generadores": [["XI", [0, 1]], ["ZZ", [0, 1]], ["X", [2]]],
      "tasas": [0.0012, 0.0008, 0.0005]
    }
  ]
}
```

Los índices de `qubits` y de `generadores` son los del circuito transpilado (físicos). El campo
`layout` permite comprobar que el modelo corresponde al mismo encajonado.

## 4. Contrato de los pipelines (lo usa C en `qpu/ejecutar_qpu.py`)

*Versión 2, aprobada por el integrador el 28/11 a las 13:40 (origen de `layout` aclarado a las 14:40).*

`src/slc/pipeline.py` (dueño A) y `src/pna/pipeline.py` (dueño B) exponen las mismas dos funciones,
con la misma firma y los mismos nombres de opciones:

```python
def preparar_items(program, boxed_circuit, observable_isa, modelo, backend, **opciones) -> dict:
    """Añade al QuantumProgram los elementos de esta estrategia y devuelve metadatos
    JSON-serializables: índices de los elementos en el programa, gamma, bases de medida,
    inversores, opciones usadas y qué circuitos se han incluido."""

def posprocesar(resultado_programa, metadatos, resultado_aprendizaje) -> dict:
    """Devuelve {"espejo_corto": {"valor", "error"} | None,
                 "espejo": {"valor", "error"} | None,
                 "circuit": {"valor", "error"},
                 "variantes": {...}}
    (variantes: por ejemplo, post-selección "node" y "edge", con y sin TREX)."""
```

**Opciones de `preparar_items`:**

| Opción | ¿Obligatoria? | Qué es |
|---|---|---|
| `layout=` | Sí | Lista de qubits físicos de la cadena. **En la QPU sale de `qpu/elegir_qubits.py` (agente C)**; en simulación, de `elegir_layout` de `src/comun/`. Tiene que ser el mismo para transpilar los tres circuitos. Si falta: error claro. |
| `observable=` | Sí | Z₆Z₇ virtual (sin layout), tal como sale de `src/problema.py`. Si falta: error claro. |
| `boxed_espejo=` | No | Espejo completo (8 pasos adelante + 8 atrás, ideal 1), encajonado. Si es `None`, no se añade y su clave vale `None`. |
| `boxed_espejo_corto=` | No | Espejo corto (4 pasos adelante + 4 atrás, ideal 1, misma profundidad que `circuit`), encajonado. Si es `None`, no se añade y su clave vale `None`. |

**Reglas:**

- Cada circuito incluido (`circuit`, espejo, espejo corto) lleva **dos elementos**: mitigado y sin
  mitigar.
- Los tres circuitos se transpilan con `src/comun/` sobre **el mismo `layout`** y se miden con **el
  mismo `observable_isa`** (Z₆Z₇). Si la disposición final de alguno no coincide con `layout`, se
  lanza un error claro: no se corrige por cuenta propia.
- El espejo corto se construye en el código del agente (como `construct_ising_circuit` con 4 pasos
  más su inversa). **`src/problema.py` no se toca.** Debe tener las mismas capas únicas que
  `circuit`, así que no hace falta aprender ruido otra vez.
- **Para elegir entre SLC y PNA en la QPU se usa el espejo corto.** El espejo completo de SLC tiene
  γ² ≈ 17 y una barra de error de ~±0,35 con 128 aleatorizaciones.
- Barra de error: `"error"` es la de por aleatorización (desviación típica / √(aleatorizaciones
  usadas)). La del Executor puede ir aparte como `"error_executor"`.
- Ligar **todas** las refs de `noise_scales`: −1 para los elementos mitigados de SLC, 0 para PNA y
  para los elementos sin mitigar.
- Hasta que existan los de verdad, C trabaja con sustitutos en `qpu/_sustitutos.py` que cumplen
  este contrato.

## 5. Resultados

Cada agente guarda sus datos crudos en su carpeta de `resultados/`, en JSON con fecha y
parámetros, y su tabla en `agentes/<X>/INFORME.md` con las columnas de `CLAUDE.md`, sección 5.
