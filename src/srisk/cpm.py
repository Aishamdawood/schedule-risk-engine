"""Deterministic critical path method (CPM) on most-likely durations."""

from __future__ import annotations

import pandas as pd

from .schedule import Schedule


def critical_path_method(schedule: Schedule) -> pd.DataFrame:
    """Return early/late dates, total float and a critical flag for every activity."""
    es: dict[str, float] = {}
    ef: dict[str, float] = {}
    for aid in schedule.order:
        act = schedule.activities[aid]
        es[aid] = max((ef[p] for p in act.predecessors), default=0.0)
        ef[aid] = es[aid] + act.most_likely
    end = max(ef.values())

    ls: dict[str, float] = {}
    lf: dict[str, float] = {}
    for aid in reversed(schedule.order):
        successors = list(schedule.graph.successors(aid))
        lf[aid] = min((ls[s] for s in successors), default=end)
        ls[aid] = lf[aid] - schedule.activities[aid].most_likely

    rows = []
    for aid in schedule.order:
        total_float = ls[aid] - es[aid]
        rows.append(
            {
                "id": aid,
                "name": schedule.activities[aid].name,
                "es": es[aid],
                "ef": ef[aid],
                "ls": ls[aid],
                "lf": lf[aid],
                "total_float": round(total_float, 6),
                "critical": abs(total_float) < 1e-9,
            }
        )
    return pd.DataFrame(rows)
