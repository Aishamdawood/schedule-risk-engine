"""Monte Carlo schedule simulation with criticality and sensitivity metrics."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .schedule import Schedule


@dataclass
class SimulationResult:
    finish: np.ndarray  # simulated project duration per iteration (days)
    activities: pd.DataFrame  # id, name, mean_duration, criticality_index, duration_corr

    def percentile(self, p: float) -> float:
        return float(np.percentile(self.finish, p))

    def p_on_time(self, deadline: float) -> float:
        return float((self.finish <= deadline).mean())


def simulate(schedule: Schedule, n_iter: int = 5000, seed: int = 0) -> SimulationResult:
    """Sample triangular durations, propagate through the network, trace critical paths."""
    if n_iter < 100:
        raise ValueError("n_iter must be at least 100")
    rng = np.random.default_rng(seed)
    order = schedule.order
    n = len(order)
    index = {aid: i for i, aid in enumerate(order)}

    durations = np.empty((n, n_iter))
    for i, aid in enumerate(order):
        a = schedule.activities[aid]
        if a.pessimistic == a.optimistic:
            durations[i] = a.most_likely
        else:
            durations[i] = rng.triangular(a.optimistic, a.most_likely, a.pessimistic, n_iter)

    finish = np.zeros((n, n_iter))
    driver = np.full((n, n_iter), -1, dtype=int)  # which predecessor set each start date
    cols = np.arange(n_iter)
    for i, aid in enumerate(order):
        preds = [index[p] for p in schedule.activities[aid].predecessors]
        if preds:
            stack = finish[preds]
            winner = stack.argmax(axis=0)
            start = stack[winner, cols]
            driver[i] = np.asarray(preds)[winner]
        else:
            start = 0.0
        finish[i] = start + durations[i]

    sinks = np.array([index[a] for a in order if schedule.graph.out_degree(a) == 0])
    sink_finish = finish[sinks]
    last = sink_finish.argmax(axis=0)
    project = sink_finish[last, cols]

    # Trace the critical path backwards in every iteration at once.
    critical = np.zeros((n, n_iter), dtype=bool)
    current = sinks[last]
    while True:
        active = current >= 0
        if not active.any():
            break
        critical[current[active], cols[active]] = True
        nxt = np.full(n_iter, -1, dtype=int)
        nxt[active] = driver[current[active], cols[active]]
        current = nxt

    d = durations - durations.mean(axis=1, keepdims=True)
    f = project - project.mean()
    denom = d.std(axis=1) * f.std()
    corr = np.divide((d * f).mean(axis=1), denom, out=np.zeros(n), where=denom > 0)

    table = pd.DataFrame(
        {
            "id": order,
            "name": [schedule.activities[a].name for a in order],
            "mean_duration": durations.mean(axis=1).round(1),
            "criticality_index": critical.mean(axis=1).round(3),
            "duration_corr": corr.round(3),
        }
    )
    return SimulationResult(finish=project, activities=table)
