import json

from srisk.cli import main

SCHEDULE = "data/sample_epc_schedule.json"
UPDATE = "data/sample_status_update.json"


def test_analyze_text_and_json(capsys):
    assert (
        main(["analyze", "--schedule", SCHEDULE, "--deadline", "560", "--iterations", "500"]) == 0
    )
    assert "Chance of finishing by day 560" in capsys.readouterr().out
    assert main(["analyze", "--schedule", SCHEDULE, "--deadline", "560", "--iterations", "500",
                 "--json"]) == 0  # fmt: skip
    payload = json.loads(capsys.readouterr().out)
    assert payload["p50"] <= payload["p80"] <= payload["p90"]


def test_compare_prints_warnings(capsys):
    args = ["compare", "--baseline", SCHEDULE, "--update", UPDATE, "--deadline", "560",
            "--iterations", "1500"]  # fmt: skip
    assert main(args) == 0
    out = capsys.readouterr().out
    assert "Early warnings" in out and "P50_DRIFT" in out
