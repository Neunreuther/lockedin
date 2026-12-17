"""On-device focus tracker for deep work sessions."""

import os

# Must run before cactus is imported: nothing about a session may leave this PC.
os.environ["CACTUS_TELEMETRY"] = "0"
