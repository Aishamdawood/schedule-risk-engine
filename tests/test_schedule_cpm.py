import pytest
from conftest import act

from srisk import Activity, Schedule
from srisk.cpm import critical_path_method


def test_cpm_known_network(diamond):
    table = critical_path_method(diamond).set_index("id")
    assert table["ef"].max() == 11
    assert list(table.index[table["critical"]]) == ["A", "C", "D"]
    assert table.loc["B", "total_float"] == 1


def test_validation_errors():
    with pytest.raises(ValueError, match="Duplicate"):
        Schedule([act("A", 1), act("A", 2)])
    with pytest.raises(ValueError, match="unknown predecessor"):
        Schedule([act("A", 1, ["Z"])])
    with pytest.raises(ValueError, match="cycle"):
        Schedule([act("A", 1, ["B"]), act("B", 1, ["A"])])
    with pytest.raises(ValueError, match="optimistic"):
        Activity("A", "A", 5, 3, 9)


def test_with_updates(diamond):
    revised = diamond.with_updates({"B": {"optimistic": 8, "most_likely": 8, "pessimistic": 8}})
    table = critical_path_method(revised).set_index("id")
    assert table.loc["B", "critical"]
    assert table["ef"].max() == 15
    with pytest.raises(ValueError, match="unknown"):
        diamond.with_updates({"Z": {}})


def test_json_roundtrip():
    schedule = Schedule.from_json("data/sample_epc_schedule.json")
    assert len(schedule.order) == 15
    assert critical_path_method(schedule)["ef"].max() == 465
