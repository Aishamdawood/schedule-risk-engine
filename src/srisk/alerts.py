"""Early-warning rules that compare a baseline risk report with a status update."""

from __future__ import annotations

from dataclasses import dataclass

from .analysis import RiskReport

HIDDEN_CRITICAL_INDEX = 0.25  # on the critical path this often in simulation...
MIN_FLOAT_DAYS = 0.5  # ...but the deterministic plan shows float
DRIFT_WARNING_DAYS = 10
DRIFT_CRITICAL_DAYS = 30
FLOAT_EROSION_DAYS = 10
LOW_FLOAT_DAYS = 20
_LEVEL_ORDER = {"critical": 0, "warning": 1, "info": 2}


@dataclass(frozen=True)
class Alert:
    level: str  # critical | warning | info
    code: str
    message: str


def early_warnings(baseline: RiskReport, updated: RiskReport) -> list[Alert]:
    alerts: list[Alert] = []

    p = updated.p_on_time
    if p < 0.2:
        alerts.append(
            Alert(
                "critical",
                "DEADLINE_RISK",
                f"Only {p:.0%} chance of finishing by day {updated.deadline:.0f}.",
            )
        )
    elif p < 0.5:
        alerts.append(
            Alert(
                "warning",
                "DEADLINE_RISK",
                f"Only {p:.0%} chance of finishing by day {updated.deadline:.0f}.",
            )
        )

    drift = updated.p50 - baseline.p50
    if drift >= DRIFT_CRITICAL_DAYS:
        alerts.append(
            Alert("critical", "P50_DRIFT", f"Median finish moved {drift:.0f} days later.")
        )
    elif drift >= DRIFT_WARNING_DAYS:
        alerts.append(Alert("warning", "P50_DRIFT", f"Median finish moved {drift:.0f} days later."))

    base = baseline.activities.set_index("id")
    upd = updated.activities.set_index("id")
    for aid, row in upd.iterrows():
        if (
            row["criticality_index"] >= HIDDEN_CRITICAL_INDEX
            and row["total_float"] > MIN_FLOAT_DAYS
        ):
            alerts.append(
                Alert(
                    "warning",
                    "HIDDEN_CRITICAL",
                    f"{aid} ({row['name']}) is on the critical path in "
                    f"{row['criticality_index']:.0%} of simulations but shows "
                    f"{row['total_float']:.0f} days of float in the deterministic plan.",
                )
            )
        if aid in base.index:
            before = base.loc[aid, "total_float"]
            after = row["total_float"]
            if before - after >= FLOAT_EROSION_DAYS and after < LOW_FLOAT_DAYS:
                alerts.append(
                    Alert(
                        "warning",
                        "FLOAT_EROSION",
                        f"{aid} ({row['name']}) float fell from {before:.0f} to {after:.0f} days.",
                    )
                )
            if row["critical"] and not base.loc[aid, "critical"]:
                alerts.append(
                    Alert("info", "PATH_SHIFT", f"{aid} ({row['name']}) is newly critical.")
                )

    return sorted(alerts, key=lambda a: _LEVEL_ORDER[a.level])
