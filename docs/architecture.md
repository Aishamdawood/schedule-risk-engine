# Architecture and method

```mermaid
flowchart LR
  A[Schedule JSON] --> V[Validation]
  U[Status update] --> V
  V --> C[CPM]
  V --> M[Monte Carlo]
  C --> R[Risk report]
  M --> R
  R --> W[Early-warning rules]
  W --> O[CLI / JSON]
```

## Method

1. **Validation.** `Schedule` builds a directed graph, rejects duplicate ids, unknown predecessors
   and cycles, and stores a deterministic topological order.
2. **CPM.** A forward pass gives early dates; a backward pass gives late dates; total float is the
   difference. Activities with zero float are critical.
3. **Monte Carlo.** For each activity, draw `n_iter` durations from a triangular distribution. In
   topological order, each activity starts at the latest finish among its predecessors; the
   project ends at the latest sink finish.
4. **Criticality.** For every iteration, the predecessor that set each start date is recorded.
   Walking back from the last-finishing sink marks that iteration's critical path. The share of
   iterations in which an activity is marked is its criticality index.
5. **Sensitivity.** Pearson correlation between an activity's sampled duration and the project
   duration shows which uncertainty actually moves the finish date.
6. **Alerts.** Rules compare baseline and updated reports (see README).

## Design decisions

- **Vectorized.** Arrays have shape `(activities, iterations)`, so 5,000 iterations run in
  milliseconds with no per-iteration Python loop in the main pass.
- **Deterministic.** Seeds are explicit, so reports and tests are reproducible.
- **Pure library.** No I/O in the core modules; the CLI is a thin wrapper, ready to be exposed as an
  API or as agent tools.

## Known limitations

See the README. The main modelling gaps are correlated risks, non-FS relationships, and resource
constraints.
