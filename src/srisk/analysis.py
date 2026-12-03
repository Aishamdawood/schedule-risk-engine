"""Combine CPM and Monte Carlo into one risk report."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .cpm import critical_path_method
from .montecarlo import SimulationResult, simulate
from .schedule import Schedule


@dataclass
class RiskReport:
    deadline: float
    deterministic_finish: float
    sim: SimulationResult
    activities: pd.DataFrame  # CPM columns joined with Monte Carlo metrics

    @property
    def p50(self) -> float:
        return self.sim.percentile(50)

    @property
    def p80(self) -> float:
        return self.sim.percentile(80)

    @property
    def p90(self) -> float:
        return self.sim.percentile(90)

    @property
    def p_on_time(self) -> float:
        return self.sim.p_on_time(self.deadline)

    def top_drivers(self, n: int = 8) -> pd.DataFrame:
        cols = ["id", "name", "criticality_index", "duration_corr", "total_float"]
        return self.activities.sort_values(
            ["criticality_index", "duration_corr"], ascending=False
        ).head(n)[cols]


def analyze(schedule: Schedule, deadline: float, n_iter: int = 5000, seed: int = 0) -> RiskReport:
    cpm = critical_path_method(schedule)
    sim = simulate(schedule, n_iter=n_iter, seed=seed)
    merged = cpm.merge(sim.activities[["id", "criticality_index", "duration_corr"]], on="id")
    return RiskReport(
        deadline=deadline,
        deterministic_finish=float(cpm["ef"].max()),
        sim=sim,
        activities=merged,
    )
