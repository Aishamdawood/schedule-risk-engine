import pytest

from srisk import Activity, Schedule


def act(id_, ml, preds=(), opt=None, pess=None):
    return Activity(
        id_, id_, ml if opt is None else opt, ml, ml if pess is None else pess, tuple(preds)
    )


@pytest.fixture
def diamond():
    """A(5) -> B(3) and C(4) -> D(2). Critical path A-C-D = 11 days; B has 1 day of float."""
    return Schedule([act("A", 5), act("B", 3, ["A"]), act("C", 4, ["A"]), act("D", 2, ["B", "C"])])
