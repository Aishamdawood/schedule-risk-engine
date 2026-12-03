import json

from conftest import act

from srisk import Schedule, analyze, early_warnings

BASE = "data/sample_epc_schedule.json"


def test_sample_update_raises_expected_alerts():
    base = Schedule.from_json(BASE)
    updates = json.load(open("data/sample_status_update.json"))["updates"]
    before = analyze(base, 560, n_iter=3000)
    after = analyze(base.with_updates(updates), 560, n_iter=3000)
    codes = {a.code for a in early_warnings(before, after)}
    assert {"P50_DRIFT", "DEADLINE_RISK", "HIDDEN_CRITICAL", "FLOAT_EROSION"} <= codes


def test_no_alerts_when_nothing_changes():
    base = Schedule.from_json(BASE)
    report = analyze(base, 800, n_iter=1000)
    assert early_warnings(report, report) == []


def test_hidden_critical_detected_in_constructed_network():
    # Path 1 is critical (20d). Path 2 shows 1 day of float but is highly uncertain.
    s = Schedule(
        [act("S", 0), act("P1", 20, ["S"]), act("P2", 19, ["S"], opt=5, pess=50),
         act("E", 0, ["P1", "P2"])]
    )  # fmt: skip
    report = analyze(s, 100, n_iter=3000)
    alerts = early_warnings(report, report)
    assert any(a.code == "HIDDEN_CRITICAL" and "P2" in a.message for a in alerts)


def test_alerts_sorted_by_severity():
    base = Schedule.from_json(BASE)
    updates = json.load(open("data/sample_status_update.json"))["updates"]
    alerts = early_warnings(
        analyze(base, 560, n_iter=2000), analyze(base.with_updates(updates), 560, n_iter=2000)
    )
    levels = [a.level for a in alerts]
    assert levels == sorted(levels, key={"critical": 0, "warning": 1, "info": 2}.get)
