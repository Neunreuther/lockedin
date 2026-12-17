import pytest

from lockedin.session import Distraction, SessionTracker, Span, State

F, P, A, D, X, U = (
    State.FOCUSED,
    State.PHONE,
    State.AWAY,
    State.DOWN,
    State.ABSENT,
    State.UNKNOWN,
)


def run(*parts: tuple[State, float], step: float = 0.5):
    """Feed consecutive (state, duration) parts; return the session and photo times."""
    tracker, photos, now = SessionTracker(), [], 0.0
    for state, duration in parts:
        for i in range(round(duration / step)):
            if tracker.observe(now + i * step, state):
                photos.append(now + i * step)
        now += duration
    return tracker.finish(now), photos


def test_focused_session_has_no_distraction():
    session, photos = run((F, 60))
    assert session.duration_s == 60
    assert session.distractions == () and session.unknown == () and photos == []


def test_empty_session_is_all_unknown_when_nothing_was_seen():
    session = SessionTracker().finish(30)
    assert session.unknown == (Span(0, 30),)


def test_zero_length_session():
    session = SessionTracker().finish(0)
    assert session.duration_s == 0 and session.unknown == ()


def test_distraction_starts_at_first_frame_and_photo_at_threshold():
    session, photos = run((F, 10), (P, 20), (F, 10))
    assert session.distractions == (Distraction(P, 10, 30),)
    assert photos == [14]


@pytest.mark.parametrize(("state", "threshold"), [(P, 4), (D, 8), (A, 10), (X, 15)])
def test_threshold_is_inclusive_for_each_state(state, threshold):
    below, _ = run((F, 10), (state, threshold), (F, 10))  # last seen half a second short
    exact, photos = run((F, 10), (state, threshold + 0.5), (F, 10))
    assert below.distractions == ()
    assert len(exact.distractions) == len(photos) == 1


def test_same_kind_close_together_is_merged_with_one_photo():
    session, photos = run((F, 10), (P, 10), (F, 4), (P, 10), (F, 10))
    assert session.distractions == (Distraction(P, 10, 34),)
    assert len(photos) == 1


def test_same_kind_five_seconds_apart_is_not_merged():
    session, photos = run((F, 10), (P, 10), (F, 5), (P, 10), (F, 10))
    assert len(session.distractions) == len(photos) == 2


def test_other_kinds_are_not_merged():
    session, photos = run((P, 10), (A, 20), (P, 10))
    assert [d.kind for d in session.distractions] == [P, A, P]
    assert len(photos) == 3


def test_no_merge_across_unknown_time():
    session, _ = run((P, 10), (U, 3), (P, 10))
    assert len(session.distractions) == 2
    assert session.unknown == (Span(10, 13),)


def test_distraction_still_open_at_the_end():
    session, _ = run((F, 10), (P, 20))
    assert session.distractions == (Distraction(P, 10, 30),)


def test_sleep_gap_is_unknown_and_not_a_distraction():
    tracker = SessionTracker()
    for t in range(0, 11):
        tracker.observe(t, P)
    tracker.observe(3600, P)
    session = tracker.finish(3601)
    assert session.distractions == (Distraction(P, 0, 10),)
    assert session.unknown == (Span(10, 3600),)


def test_gap_before_stop_is_unknown():
    tracker = SessionTracker()
    tracker.observe(0, F)
    assert tracker.finish(100).unknown == (Span(0, 100),)


def test_time_cannot_go_backwards():
    tracker = SessionTracker()
    tracker.observe(5, F)
    with pytest.raises(ValueError):
        tracker.observe(4, F)
    with pytest.raises(ValueError):
        tracker.finish(4)
