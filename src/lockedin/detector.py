"""Classify a webcam frame with Mirage. The only module that knows about Mirage."""

from typing import Any

import cactus
import numpy as np

from lockedin.session import State

LABELS = {
    "empty chair": State.ABSENT,
    "person holding a phone": State.PHONE,
    "person looking away": State.AWAY,
    "person looking at the screen": State.FOCUSED,
}
FORM = {"activity": {"enum": list(LABELS)}}


class MirageDetector:
    def __init__(self) -> None:
        self._model = cactus.Mirage()

    def raw(self, rgb: np.ndarray, form: dict[str, Any] = FORM) -> dict[str, Any]:
        """Return Mirage's untouched answer for an RGB uint8 frame."""
        return self._model.extract(rgb, form)

    def classify(self, rgb: np.ndarray) -> State:
        """Return the most likely state, even when Mirage abstains."""
        probabilities = self.raw(rgb)["form"]["activity"]["probabilities"]
        return LABELS[max(LABELS, key=lambda label: probabilities[label])]
