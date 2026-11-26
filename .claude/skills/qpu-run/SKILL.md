---
name: qpu-run
description: Use before submitting ANY circuit or job to real IBM Quantum hardware (QiskitRuntimeService, EstimatorV2/SamplerV2 with a real backend). Enforces simulate-first, budget estimate and explicit user approval.
---

# Checklist before a real-hardware run

Free QPU time is the team's scarcest resource (~10 min per account per 28 days). Never skip a step.

1. **Simulated first.** Confirm the same circuits already ran on the ideal `AerSimulator` and on a noisy simulator (`AerSimulator.from_backend(backend)` or a fake backend) and the results look physically sane. If not, do that first.
2. **Transpile for the target.** `generate_preset_pass_manager(optimization_level=3, backend=backend)`. Report the 2-qubit gate count and depth of each ISA circuit, and the physical qubits chosen.
3. **One job.** Group all circuits/PUBs into a single job (or a `Batch`). Choose the smallest shots that give the error bar we need (standard error ≈ 1/√shots for a ±1 observable).
4. **Mitigation options.** State exactly what is on (e.g. TREX/measure mitigation, dynamical decoupling, gate twirling, ZNE) — these multiply cost.
5. **Estimate and ASK.** Show: backend, #circuits, shots, options, estimated QPU seconds, minutes remaining if known. Then STOP and wait for an explicit "yes" from the user.
6. **Log immediately.** Right after `run()`, append to `results/jobs.json`: job_id, backend, date (ISO), shots, options, circuit description, git commit hash.
7. **Save results raw.** When the job finishes, save raw results to `results/` before any analysis, so nothing needs re-running.
