"""Score a session and suggest when to take a break."""

from collections.abc import Sequence

from lockedin import config
from lockedin.session import Session


def focus_score(session: Session) -> int | None:
    """Return the share of observed time spent focused, from 0 to 100."""
    observed_s = session.duration_s - sum(u.end_s - u.start_s for u in session.unknown)
    if observed_s <= 0:
        return None
    distracted_s = sum(d.end_s - d.start_s for d in session.distractions)
    return round(100 * (observed_s - distracted_s) / observed_s)


def focus_periods(session: Session) -> list[float]:
    """Return the lengths of the focus periods long enough to count, in order."""
    long_unknown = [u for u in session.unknown if u.end_s - u.start_s >= config.MAX_SILENCE_S]
    breaks = sorted((b.start_s, b.end_s) for b in (*session.distractions, *long_unknown))
    periods, cursor = [], 0.0
    for start_s, end_s in [*breaks, (session.duration_s, session.duration_s)]:
        periods.append(start_s - cursor)
        cursor = end_s
    return [p for p in periods if p >= config.MIN_FOCUS_PERIOD_S]


def average_focus_s(sessions: Sequence[Session]) -> float | None:
    """Average focus period over the most recent sessions, given oldest first."""
    recent = sessions[-config.HISTORY_SESSIONS :]
    periods = [p for session in recent for p in focus_periods(session)]
    return sum(periods) / len(periods) if periods else None


def break_advice_s(average_s: float) -> float:
    """Return how long to work before the next break."""
    return max(config.MIN_BREAK_S, average_s - config.BREAK_MARGIN_S)
