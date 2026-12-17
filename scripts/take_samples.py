"""Take labelled webcam photos to test Mirage. Photos stay in data/, which Git ignores."""

import sys
import time
import winsound
from pathlib import Path

import cv2

DATA = Path(__file__).resolve().parent.parent / "data"
WINDOW = "lockedin - photos de test"
SETS = {"tryout": 2, "samples": 10}
COUNTDOWN_S = 5
INTERVAL_S = 3
# Window text has no accents: OpenCV cannot draw them.
INSTRUCTIONS = {
    "focused": "CONCENTRE : regarde ton ecran, tape, lis",
    "phone": "TELEPHONE : en main, change de position",
    "away": "REGARD AILLEURS : gauche, droite, plafond, derriere",
    "absent": "ABSENT : quitte le champ de la camera",
}


class Cancelled(Exception):
    pass


def show(camera: cv2.VideoCapture, lines: list[str]) -> tuple[cv2.typing.MatLike, int]:
    """Display one live frame with text on top; return the clean frame and the key pressed."""
    ok, frame = camera.read()
    if not ok:
        raise RuntimeError("La webcam ne renvoie plus d'image.")
    preview = frame.copy()
    for i, line in enumerate(lines):
        position = (15, 35 + 32 * i)
        cv2.putText(preview, line, position, cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 0), 5)
        cv2.putText(preview, line, position, cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
    cv2.imshow(WINDOW, preview)
    key = cv2.waitKey(15) & 0xFF
    if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
        raise Cancelled
    return frame, key


def wait(camera: cv2.VideoCapture, seconds: float, label: str) -> cv2.typing.MatLike:
    """Show a countdown and return the last frame."""
    end = time.monotonic() + seconds
    while True:
        left = end - time.monotonic()
        frame, _ = show(camera, [label, f"Photo dans {max(0, left):.0f} s"])
        if left <= 0:
            return frame


def take_series(camera: cv2.VideoCapture, set_name: str, state: str, count: int) -> None:
    folder = DATA / set_name / state
    folder.mkdir(parents=True, exist_ok=True)
    missing = [p for i in range(1, count + 1) if not (p := folder / f"{i:02}.jpg").exists()]
    if not missing:
        return
    label = INSTRUCTIONS[state]
    while True:
        _, key = show(camera, [label, f"{len(missing)} photos. ESPACE = lancer, ECHAP = quitter"])
        if key == ord(" "):
            break
    for i, path in enumerate(missing):
        frame = wait(camera, INTERVAL_S if i else COUNTDOWN_S, f"{label} ({i + 1}/{len(missing)})")
        if not cv2.imwrite(str(path), frame):
            raise RuntimeError(f"Impossible d'enregistrer {path}")
        winsound.Beep(1000, 120)
    winsound.Beep(600, 500)


def main() -> int:
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        print("Webcam introuvable ou déjà utilisée par une autre application.")
        return 1
    try:
        for set_name, count in SETS.items():
            for state in INSTRUCTIONS:
                take_series(camera, set_name, state, count)
    except Cancelled:
        print("Arrêté. Relance le script pour prendre les photos manquantes.")
        return 1
    finally:
        camera.release()
        cv2.destroyAllWindows()
    print(f"Terminé. Photos dans {DATA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
