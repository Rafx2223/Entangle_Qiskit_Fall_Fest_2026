---
name: submission-check
description: Use on Sunday before opening the final Pull Request, or when asked to prepare/check the hackathon submission, README or slides.
---

# Submission check (Qiskit Fall Fest Madrid 2026)

Rules: projects are submitted as a PR to QuantumMadrid/Entangle_Qiskit_Fall_Fest_2026 before the announced deadline. Fork → copy `submissions/_template/` → `submissions/<team>/` → add code, README and `slides.pdf` → PR. AI tools are allowed only if the README says so. Default license Apache-2.0.

Check and report pass/fail for each item, then fix what you can:

1. `submissions/<team>/` exists and follows `submissions/_template/` (if the template exists upstream — `git fetch upstream` first).
2. `README.md` has: team name and members, track and level, problem, approach (and why), results with the main figure, how to reproduce (exact commands), limitations and next steps, **AI tools used** (Claude Code — what for), license.
3. `slides.pdf` present (≤ ~6 slides for a 5-minute pitch).
4. Code runs from a clean checkout: list dependencies (`requirements.txt` from `uv pip freeze`, trimmed to what is imported); notebooks executed top to bottom without errors.
5. No secrets anywhere: search for API keys/tokens (`grep -rniE "token|api[_-]?key"`), no `.env`, no `~/.qiskit` content.
6. Hardware job IDs from `results/jobs.json` are cited in the README.
7. Nothing large or irrelevant committed (`.venv`, caches, raw dumps > 10 MB).
Do NOT open the PR or push yourself — tell the user it is ready.
