---
name: sim-vs-hw-report
description: Use when turning saved results into the team's standard comparison figure and table (exact/ideal vs noisy simulation vs real hardware, raw and mitigated), or when asked for "the main plot" or a results summary.
---

# Standard results report

1. Load everything relevant from `results/` (never re-run hardware jobs to make a plot).
2. Make ONE main figure with matplotlib:
   - exact/classical reference as a solid line,
   - ideal simulation as markers,
   - noisy simulation as a dashed line,
   - hardware raw and hardware mitigated as markers with error bars (shot noise),
   - labelled axes with units, legend, readable fonts (≥ 11 pt), no title clutter.
   Save as `results/fig_main.png` (300 dpi) and `results/fig_main.pdf`.
3. Make a small table (markdown) with, per data point or setting: exact value, hardware raw, hardware mitigated, absolute error, and QPU seconds used. Save as `results/summary.md`.
4. Write 3–5 honest sentences interpreting the result: what worked, how big the hardware error is, what mitigation recovered, and the main limitation. Include anything that did NOT work — judges value a defended strategy.
