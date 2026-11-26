# Qiskit Fall Fest Madrid 2026 — our team

## Context
- Hackathon Quantum Madrid by Entangle Tech Hub, 27–29 Nov 2026, 42 Madrid.
- Track: TBD on Friday (favourites: 3 Hamiltonian simulation, 5 Bell-pair routing, 1 HeH+ PES). Level: beginner.
- Judges reward a well-defended strategy and an ideal-simulation vs real-hardware comparison.
- Submission: `submissions/<team>/` with code, `README.md` (MUST include an "AI tools used" section) and `slides.pdf`, via Pull Request to QuantumMadrid/Entangle_Qiskit_Fall_Fest_2026.
- Git remotes: `origin` = our fork (Rafx2223), `upstream` = official repo. Never push to upstream.

## Stack
- Python 3.12 in `.venv` (managed with uv). Qiskit 2.x, qiskit-ibm-runtime (V2 primitives: EstimatorV2, SamplerV2), qiskit-aer.
- IBM Quantum Open Plan, instance `open-instance`, us-east. ~10 QPU minutes per account per 28 days.
- Never use removed/deprecated APIs (`execute`, `qiskit.providers.aer`, V1 Estimator/Sampler, `IBMQ`, `backend.run` for runtime). When unsure, check the qiskit-docs MCP server.

## Code layout
- `src/` → reusable functions (Hamiltonians, circuits, analysis). Notebooks only import from `src/` and plot.
- `results/` → one JSON/CSV per run with job ID, backend, shots, options and date. `results/jobs.json` logs every hardware job.
- `notebooks/` → exploration and final figures.

## Rules
- ALWAYS ask before anything that submits to real IBM hardware. First show: backend, number of circuits, shots, mitigation options, estimated QPU seconds. Use the `qpu-run` skill.
- Simulate first (ideal AerSimulator, then a noisy fake backend), hardware last.
- Every result plot: exact/ideal vs noisy simulation vs hardware, labelled axes with units, error bars from shots.
- Never read, print or commit API keys (`.env`, `~/.qiskit`).
- Small, reviewable changes; run the code after editing it.
- The user is a final-year Engineering Physics student: skip basic linear algebra/QM explanations, be concise.
