"""Record gaze and phone signals during four one-minute scenes. Saves numbers, never images."""

import csv
import sys
import time
import winsound
from pathlib import Path

import cv2
from try_specialists import PHONE, YoloX

from lockedin.gaze import FaceReader

FOLDER = Path(__file__).resolve().parent.parent / "data" / "signals"
WINDOW = "lockedin - scenes"
SCENE_S = 60
COUNTDOWN_S = 8
FRAME_S = 0.25
PHONE_EVERY_S = 1.0
# Window text has no accents: OpenCV cannot draw them.
SCENES = {
    "reading": "1/4 LECTURE : lis une page a l'ecran, sans taper",
    "typing": "2/4 CLAVIER : ecris un vrai texte, comme d'habitude",
    "phone_visible": "3/4 TELEPHONE VISIBLE : scrolle, tel devant la camera",
    "phone_hidden": "4/4 TELEPHONE CACHE : scrolle, tel sous le bureau",
}


def prepare(camera: cv2.VideoCapture, text: str) -> bool:
    """Wait for SPACE, count down, then hide the window. Return False if the user quits."""
    end: float | None = None
    while end is None or time.monotonic() < end:
        ok, frame = camera.read()
        if not ok:
            raise RuntimeError("La webcam ne renvoie plus d'image.")
        hint = (
            "ESPACE = lancer, ECHAP = quitter"
            if end is None
            else f"Debut dans {end - time.monotonic():.0f} s, la fenetre va se fermer"
        )
        for i, line in enumerate((text, hint)):
            for color, width in (((0, 0, 0), 6), ((255, 255, 255), 2)):
                place = (20, 45 + 42 * i)
                cv2.putText(frame, line, place, cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, width)
        cv2.imshow(WINDOW, frame)
        key = cv2.waitKey(15) & 0xFF
        if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            return False
        if key == ord(" ") and end is None:
            end = time.monotonic() + COUNTDOWN_S
    cv2.destroyAllWindows()
    return True


def record(
    camera: cv2.VideoCapture, reader: FaceReader, yolox: YoloX, path: Path, seconds: float
) -> int:
    """Write one row per analysed frame and return the number of rows."""
    rows: list[list[float | str]] = []
    start = time.monotonic()
    next_phone = 0.0
    while (now := time.monotonic() - start) < seconds:
        ok, frame = camera.read()
        if not ok:
            raise RuntimeError("La webcam ne renvoie plus d'image.")
        gaze = reader.read(frame)
        values = ["", "", "", ""]
        if gaze is not None:
            values = [f"{v:.3f}" for v in (gaze.look_down, gaze.blink, gaze.yaw, gaze.size)]
        phone = ""
        if now >= next_phone:
            phone = f"{yolox.best(frame, PHONE)[0]:.3f}"
            next_phone = now + PHONE_EVERY_S
        rows.append([f"{now:.2f}", *values, phone])
        # Keep reading so the next analysed frame is fresh, not a buffered one.
        while time.monotonic() - start < now + FRAME_S:
            camera.grab()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["time_s", "look_down", "blink", "yaw", "size", "phone"])
        writer.writerows(rows)
    return len(rows)


def open_camera() -> cv2.VideoCapture:
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    return camera


def main() -> int:
    reader, yolox = FaceReader(), YoloX()
    camera = open_camera()
    if not camera.isOpened():
        print("Webcam introuvable ou déjà utilisée par une autre application.")
        return 1
    try:
        for name, text in SCENES.items():
            path = FOLDER / f"{name}.csv"
            if path.exists():
                continue
            if not prepare(camera, text):
                print("Arrêté. Relance le script pour faire les scènes manquantes.")
                return 1
            winsound.Beep(1000, 200)
            count = record(camera, reader, yolox, path, SCENE_S)
            winsound.Beep(600, 700)
            print(f"{name} : {count} mesures")
    finally:
        camera.release()
        cv2.destroyAllWindows()
    print(f"Terminé. Seulement des chiffres, dans {FOLDER}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
