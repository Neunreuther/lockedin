"""Tunable durations. First guesses, to adjust after real sessions."""

# How long a state must last before it counts as a distraction.
ABSENT_S = 15.0
PHONE_S = 4.0
AWAY_S = 10.0
DOWN_S = 8.0

MERGE_GAP_S = 5.0  # same distraction again within this time: still the same one
MAX_SILENCE_S = 5.0  # no measurement for longer than this: the time is unknown

MIN_FOCUS_PERIOD_S = 5 * 60.0
HISTORY_SESSIONS = 10
BREAK_MARGIN_S = 5 * 60.0
MIN_BREAK_S = 15 * 60.0
