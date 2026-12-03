"""Command line: ``srisk analyze`` and ``srisk compare``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .alerts import early_warnings
from .analysis import RiskReport, analyze
from .schedule import Schedule


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="srisk", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    an = sub.add_parser("analyze", help="CPM + Monte Carlo risk analysis of one schedule")
    an.add_argument("--schedule", type=Path, required=True)
    an.add_argument("--deadline", type=float, required=True, help="Target duration in days")
    an.add_argument("--iterations", type=int, default=5000)
    an.add_argument("--seed", type=int, default=0)
    an.add_argument("--json", action="store_true")

    cmp_ = sub.add_parser("compare", help="Compare a baseline with a status update")
    cmp_.add_argument("--baseline", type=Path, required=True)
    cmp_.add_argument("--update", type=Path, required=True, help='JSON: {"updates": {...}}')
    cmp_.add_argument("--deadline", type=float, required=True)
    cmp_.add_argument("--iterations", type=int, default=5000)
    cmp_.add_argument("--seed", type=int, default=0)
    cmp_.add_argument("--json", action="store_true")
    return parser


def format_report(report: RiskReport, title: str = "Schedule risk report") -> str:
    lines = [
        title,
        "=" * len(title),
        f"Deterministic (most-likely) finish: day {report.deterministic_finish:.0f}",
        f"Simulated finish  P50 {report.p50:.0f} | P80 {report.p80:.0f} | P90 {report.p90:.0f}",
        f"Chance of finishing by day {report.deadline:.0f}: {report.p_on_time:.0%}",
        "",
        f"{'Activity':<12}{'Criticality':>12}{'Dur. corr':>11}{'Float (d)':>11}  Name",
    ]
    for _, r in report.top_drivers().iterrows():
        lines.append(
            f"{r['id']:<12}{r['criticality_index']:>12.0%}{r['duration_corr']:>11.2f}"
            f"{r['total_float']:>11.0f}  {r['name']}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "analyze":
        schedule = Schedule.from_json(args.schedule)
        report = analyze(schedule, args.deadline, args.iterations, args.seed)
        if args.json:
            payload = {
                "deterministic_finish": report.deterministic_finish,
                "p50": report.p50,
                "p80": report.p80,
                "p90": report.p90,
                "p_on_time": report.p_on_time,
                "top_drivers": report.top_drivers().to_dict(orient="records"),
            }
            print(json.dumps(payload, indent=2))
        else:
            print(format_report(report))
        return 0

    base = Schedule.from_json(args.baseline)
    updates = json.loads(args.update.read_text())["updates"]
    base_report = analyze(base, args.deadline, args.iterations, args.seed)
    upd_report = analyze(base.with_updates(updates), args.deadline, args.iterations, args.seed)
    alerts = early_warnings(base_report, upd_report)
    if args.json:
        print(json.dumps([a.__dict__ for a in alerts], indent=2))
        return 0
    print(format_report(base_report, "Baseline"))
    print()
    print(format_report(upd_report, "After status update"))
    print()
    print("Early warnings")
    print("==============")
    for alert in alerts or []:
        print(f"[{alert.level.upper():<8}] {alert.code}: {alert.message}")
    if not alerts:
        print("No warnings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
