import pytest

from lockedin.scoring import average_focus_s, break_advice_s, focus_periods, focus_score
from lockedin.session import Distraction, Session, Span, State

MIN = 60


def session(duration, distractions=(), unknown=()):
    return Session(
        duration * MIN,
        tuple(Distraction(State.PHONE, a * MIN, b * MIN) for a, b in distractions),
        tuple(Span(a * MIN, b * MIN) for a, b in unknown),
    )


def test_score_example_from_the_spec():
    assert focus_score(session(60, [(10, 16), (30, 33)])) == 85


def test_score_bounds():
    assert focus_score(session(60)) == 100
    assert focus_score(session(60, [(0, 60)])) == 0


def test_unknown_time_is_left_out_of_the_score():
    assert focus_score(session(60, [(0, 15)], [(30, 60)])) == 50


@pytest.mark.parametrize("empty", [session(0), session(10, unknown=[(0, 10)])])
def test_no_score_without_observed_time(empty):
    assert focus_score(empty) is None


def test_focus_periods_include_start_and_end_and_skip_short_ones():
    s = session(60, [(20, 22), (25, 30)])
    assert focus_periods(s) == [20 * MIN, 30 * MIN]


def test_five_minutes_exactly_counts():
    assert focus_periods(session(5)) == [5 * MIN]


def test_long_unknown_time_splits_a_period_but_a_glitch_does_not():
    assert focus_periods(session(60, unknown=[(20, 40)])) == [20 * MIN, 20 * MIN]
    glitch = Session(60 * MIN, (), (Span(100, 101),))
    assert focus_periods(glitch) == [60 * MIN]


def test_average_uses_the_last_ten_sessions():
    old, recent = session(100), session(30)
    assert average_focus_s([old] + [recent] * 10) == 30 * MIN


def test_average_pools_periods():
    assert average_focus_s([session(60, [(20, 30)]), session(10)]) == 20 * MIN


def test_no_average_without_a_long_enough_period():
    assert average_focus_s([]) is None
    assert average_focus_s([session(4)]) is None


def test_break_advice():
    assert break_advice_s(35 * MIN) == 30 * MIN
    assert break_advice_s(12 * MIN) == 15 * MIN
