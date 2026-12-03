# Schedule Risk & Early-Warning Engine

![CI](https://github.com/Aishamdawood/schedule-risk-engine/actions/workflows/ci.yml/badge.svg)
**[Live demo](https://aishamdawood.github.io/-schedule-risk-engine/docs/index.html)** · Python 3.10+ · MIT

Critical-path and Monte Carlo analysis for EPC schedules. It finds the **true delay drivers** and
raises **early warnings** (median drift, eroding float, hidden critical paths) by comparing a
baseline with a status update, so slippage is visible before it lands on the critical path.

> **Data note:** the bundled schedule is a **synthetic, illustrative** 15-activity EPC process unit.
> Replace it with your own schedule export to use the tool for real work.

## Why a single critical path is not enough

A deterministic plan (CPM) uses one duration per activity. When several paths converge, the project
finishes at the **latest** of them, so uncertainty on near-critical paths pushes the real finish later
than the plan shows ("merge bias"). Monte Carlo makes this visible:

- **P50 / P80 / P90 finish** instead of one date, plus the chance of meeting a deadline.
- **Criticality index:** how often each activity is actually on the critical path.
- **Duration correlation:** how strongly each activity's duration moves the project finish.
- **Hidden criticals:** activities that look safe in CPM but are critical in a large share of
  simulations. This is where surprises come from.

## Architecture

```mermaid
flowchart LR
  A[Schedule JSON<br/>3-point durations] --> V[Validation<br/>NetworkX DAG, cycle check]
  U[Status update<br/>revised durations] --> V
  V --> C[CPM<br/>float, critical path]
  V --> M[Monte Carlo<br/>NumPy, triangular sampling]
  C --> R[Risk report<br/>P50/P80/P90, criticality]
  M --> R
  R --> W[Early-warning rules<br/>drift, hidden critical, float erosion]
  W --> O[CLI text / JSON]
```

## Technology

| Technology | Used for |
|---|---|
| **Python 3.10+** | Typed dataclasses for activities, reports, and alerts |
| **NumPy** | Fully vectorized Monte Carlo: all iterations propagate through the network at once; critical paths are traced backwards for every iteration simultaneously |
| **NetworkX** | Schedule graph: cycle detection, unknown-predecessor checks, deterministic topological order |
| **pandas** | Tabular outputs (CPM table, driver ranking) |
| **Triangular distribution** | Three-point (optimistic / most likely / pessimistic) duration inputs, familiar to schedulers |
| **pytest + ruff** | 16 tests: known-answer CPM, zero-uncertainty equivalence, serial-chain and parallel-path criticality, alert rules, CLI |
| **GitHub Actions** | Lint + tests on Python 3.10 to 3.12 for every push |
| **Vanilla JS** | A dependency-free browser demo (`docs/index.html`) that runs the same method |

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

srisk analyze --schedule data/sample_epc_schedule.json --deadline 560
srisk compare --baseline data/sample_epc_schedule.json \
              --update data/sample_status_update.json --deadline 560
```

### Example: baseline analysis

```text
Schedule risk report
====================
Deterministic (most-likely) finish: day 465
Simulated finish  P50 533 | P80 567 | P90 586
Chance of finishing by day 560: 75%

Activity     Criticality  Dur. corr  Float (d)  Name
COMM                100%       0.22          0  Pre-commissioning and commissioning
SAT                 100%       0.11          0  Performance test and handover
MECH                 99%       0.37          0  Mechanical equipment installation
EI                   99%       0.36          0  Electrical and instrumentation
ENG                  96%       0.30          0  Detailed engineering
LL_MFG               95%       0.71          0  Long-lead equipment manufacturing
LL_SHIP              95%       0.19          0  Shipping and customs
LL_PO                95%       0.11          0  Long-lead equipment PO
```

### Example: status update raises early warnings

```text
After status update
===================
Deterministic (most-likely) finish: day 495
Simulated finish  P50 571 | P80 603 | P90 620
Chance of finishing by day 560: 38%

Activity     Criticality  Dur. corr  Float (d)  Name
COMM                100%       0.26          0  Pre-commissioning and commissioning
SAT                 100%       0.12          0  Performance test and handover
MECH                 96%       0.40          0  Mechanical equipment installation
EI                   96%       0.37          0  Electrical and instrumentation
ENG                  80%       0.27          0  Detailed engineering
LL_MFG               67%       0.57          0  Long-lead equipment manufacturing
LL_SHIP              67%       0.14          0  Shipping and customs
LL_PO                67%       0.09          0  Long-lead equipment PO

Early warnings
==============
[CRITICAL] P50_DRIFT: Median finish moved 39 days later.
[WARNING ] DEADLINE_RISK: Only 38% chance of finishing by day 560.
[WARNING ] HIDDEN_CRITICAL: CIVIL (Foundations and civil works) is on the critical path in 33% of simulations but shows 15 days of float in the deterministic plan.
[WARNING ] FLOAT_EROSION: CIVIL (Foundations and civil works) float fell from 60 to 15 days.
[WARNING ] HIDDEN_CRITICAL: STEEL (Structural steel erection) is on the critical path in 33% of simulations but shows 15 days of float in the deterministic plan.
[WARNING ] FLOAT_EROSION: STEEL (Structural steel erection) float fell from 60 to 15 days.
```

Add `--json` for machine-readable output.

## Early-warning rules

| Code | Fires when |
|---|---|
| `DEADLINE_RISK` | Chance of meeting the deadline falls below 50% (warning) or 20% (critical) |
| `P50_DRIFT` | Median finish moves 10+ days (warning) or 30+ days (critical) later than baseline |
| `HIDDEN_CRITICAL` | An activity is critical in 25%+ of simulations but shows positive float in CPM |
| `FLOAT_EROSION` | Float drops by 10+ days and is now under 20 days |
| `PATH_SHIFT` | An activity becomes newly critical (info) |

Thresholds are constants in `src/srisk/alerts.py`.

## Input format

```json
{
  "activities": [
    {"id": "ENG", "name": "Detailed engineering", "optimistic": 60, "most_likely": 80,
     "pessimistic": 120, "predecessors": []}
  ]
}
```

Durations are in days; logic is finish-to-start. A status update is
`{"updates": {"ACTIVITY_ID": {"optimistic": ..., "most_likely": ..., "pessimistic": ...}}}`.

## Project layout

```text
src/srisk/   schedule.py (model), cpm.py, montecarlo.py, analysis.py, alerts.py, cli.py
tests/       CPM, simulation, alert, and CLI tests
data/        synthetic sample schedule and status update
docs/        index.html (front page + live demo), architecture.md
```

## Live demo (GitHub Pages)

In the repository settings choose **Pages**, then **Deploy from a branch**, branch `main`, folder
`/docs`. The page appears at `https://aishamdawood.github.io/schedule-risk-engine/`.

## Limitations and roadmap

- Finish-to-start logic only (no lags or other relationship types yet).
- Activity durations are sampled independently; correlated risks (a shared supplier or weather) are
  not modelled.
- No resource or calendar constraints.
- Planned: Primavera P6 (XER) and MS Project import, risk-event modelling, and a tool interface so an
  AI agent can call the engine (see the control-tower project in this portfolio).

## License

MIT
