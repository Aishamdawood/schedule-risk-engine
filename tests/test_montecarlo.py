import numpy as np
import pytest
from conftest import act

from srisk import Schedule
from srisk.montecarlo import simulate


def test_zero_uncertainty_matches_cpm(diamond):
    result = simulate(diamond, n_iter=200)
    assert np.all(result.finish == 11)
    ci = result.activities.set_index("id")["criticality_index"]
    assert ci["A"] == ci["C"] == ci["D"] == 1.0
    assert ci["B"] == 0.0


def test_serial_chain_is_always_critical():
    chain = Schedule(
        [act("A", 10, opt=5, pess=20), act("B", 10, ["A"], opt=5, pess=20),
         act("C", 10, ["B"], opt=5, pess=20)]
    )  # fmt: skip
    result = simulate(chain, n_iter=500)
    assert (result.activities["criticality_index"] == 1.0).all()


def test_parallel_paths_split_criticality():
    paths = Schedule(
        [act("S", 1), act("X", 20, ["S"], opt=10, pess=40), act("Y", 20, ["S"], opt=10, pess=40),
         act("E", 1, ["X", "Y"])]
    )  # fmt: skip
    ci = simulate(paths, n_iter=4000, seed=3).activities.set_index("id")["criticality_index"]
    assert ci["X"] + ci["Y"] == pytest.approx(1.0, abs=1e-9)
    assert 0.4 < ci["X"] < 0.6


def test_percentiles_and_probability_are_monotonic():
    result = simulate(Schedule.from_json("data/sample_epc_schedule.json"), n_iter=2000)
    assert result.percentile(10) <= result.percentile(50) <= result.percentile(90)
    assert result.p_on_time(450) <= result.p_on_time(550) <= result.p_on_time(700)
    assert result.p_on_time(10_000) == 1.0


def test_seed_reproducibility_and_min_iterations(diamond):
    a = simulate(Schedule.from_json("data/sample_epc_schedule.json"), n_iter=500, seed=9)
    b = simulate(Schedule.from_json("data/sample_epc_schedule.json"), n_iter=500, seed=9)
    assert np.array_equal(a.finish, b.finish)
    with pytest.raises(ValueError):
        simulate(diamond, n_iter=10)


def test_uncertain_activity_drives_project_variance():
    schedule = Schedule(
        [act("A", 10), act("B", 10, ["A"], opt=2, pess=60), act("C", 10, ["B"])]
    )  # fmt: skip
    corr = simulate(schedule, n_iter=2000).activities.set_index("id")["duration_corr"]
    assert corr["B"] > 0.95
    assert corr["A"] == 0.0
