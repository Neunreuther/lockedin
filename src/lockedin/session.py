"""Turn a stream of observed states into distractions."""

from dataclasses import dataclass, replace
from enum import StrEnum

from lockedin import config


class State(StrEnum):
    ABSENT = "absent"
    PHONE = "phone"
    AWAY = "away"
    DOWN = "down"
    FOCUSED = "focused"
    UNKNOWN = "unknown"


THRESHOLDS_S = {
    State.ABSENT: config.ABSENT_S,
    State.PHONE: config.PHONE_S,
    State.AWAY: config.AWAY_S,
    State.DOWN: config.DOWN_S,
}


@dataclass(frozen=True)
class Span:
    start_s: float
    end_s: float


@dataclass(frozen=True)
class Distraction:
    kind: State
    start_s: float
    end_s: float


@dataclass(frozen=True)
class Session:
    duration_s: float
    distractions: tuple[Distraction, ...]
    unknown: tuple[Span, ...]


class SessionTracker:
    """Follow one session live. Times are seconds since the session started."""

    def __init__(self) -> None:
        self._distractions: list[Distraction] = []
        self._unknown: list[Span] = []
        self._state = State.UNKNOWN
        self._since = 0.0
        self._last = 0.0
        self._counted = False  # the current run is already in _distractions

    def observe(self, time_s: float, state: State) -> bool:
        """Record a state. Return True when a new distraction is confirmed: take its photo."""
        self._advance(time_s)
        if state != self._state:
            self._switch(state, time_s)
        threshold = THRESHOLDS_S.get(state)
        if self._counted or threshold is None or time_s - self._since < threshold:
            return False
        self._counted = True
        if self._continues_previous():
            return False
        self._distractions.append(Distraction(state, self._since, time_s))
        return True

    def finish(self, time_s: float) -> Session:
        self._advance(time_s)
        self._switch(State.UNKNOWN, time_s)
        return Session(time_s, tuple(self._distractions), tuple(self._unknown))

    def _advance(self, time_s: float) -> None:
        """Move the clock; a long silence becomes unknown time."""
        if time_s < self._last:
            raise ValueError(f"time went backwards: {time_s} < {self._last}")
        if time_s - self._last > config.MAX_SILENCE_S and self._state != State.UNKNOWN:
            self._switch(State.UNKNOWN, self._last)
        self._last = time_s

    def _switch(self, state: State, time_s: float) -> None:
        """End the current run at time_s and start another."""
        if self._counted:
            self._distractions[-1] = replace(self._distractions[-1], end_s=time_s)
        elif self._state == State.UNKNOWN and time_s > self._since:
            self._unknown.append(Span(self._since, time_s))
        self._state, self._since, self._counted = state, time_s, False

    def _continues_previous(self) -> bool:
        if not self._distractions or self._distractions[-1].kind != self._state:
            return False
        previous_end = self._distractions[-1].end_s
        if self._unknown and self._unknown[-1].end_s > previous_end:
            return False
        return self._since - previous_end < config.MERGE_GAP_S
