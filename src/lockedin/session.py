"""Turn a stream of observed states into distractions."""

from enum import StrEnum


class State(StrEnum):
    ABSENT = "absent"
    PHONE = "phone"
    AWAY = "away"
    FOCUSED = "focused"
    UNKNOWN = "unknown"
