"""Print what YOLOX (person, phone) and YuNet (face direction) see on labelled photos."""

import argparse
import time
from pathlib import Path

import cv2
import numpy as np

MODELS = Path(__file__).resolve().parent.parent / "models"
SIZE = 640
PERSON, PHONE = 0, 67  # COCO class ids


class YoloX:
    def __init__(self) -> None:
        self._net = cv2.dnn.readNet(str(MODELS / "yolox.onnx"))
        grids, strides = [], []
        for stride in (8, 16, 32):
            n = SIZE // stride
            xs, ys = np.meshgrid(np.arange(n), np.arange(n))
            grids.append(np.stack((xs, ys), 2).reshape(-1, 2))
            strides.append(np.full((n * n, 1), stride))
        self._grid, self._stride = np.concatenate(grids), np.concatenate(strides)

    def best(self, bgr: np.ndarray, class_id: int) -> tuple[float, float]:
        """Return the score and image share of the most confident box of one class."""
        height, width = bgr.shape[:2]
        ratio = SIZE / max(height, width)
        resized = cv2.resize(bgr, (round(width * ratio), round(height * ratio)))
        canvas = np.full((SIZE, SIZE, 3), 114, np.float32)
        canvas[: resized.shape[0], : resized.shape[1]] = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        self._net.setInput(canvas.transpose(2, 0, 1)[None])
        self._out = self._net.forward(self._net.getUnconnectedOutLayersNames())[0][0]
        self._image_area = resized.shape[0] * resized.shape[1]
        return self.again(class_id)

    def again(self, class_id: int) -> tuple[float, float]:
        """Same as best(), reusing the last image."""
        scores = self._out[:, 4] * self._out[:, 5 + class_id]
        i = int(scores.argmax())
        w, h = np.exp(self._out[i, 2:4]) * self._stride[i]
        return float(scores[i]), float(w * h / self._image_area)


def face(yunet: cv2.FaceDetectorYN, bgr: np.ndarray) -> tuple[float, float, float] | None:
    """Return score, yaw and pitch hints of the largest face, or None."""
    yunet.setInputSize((bgr.shape[1], bgr.shape[0]))
    faces = yunet.detect(bgr)[1]
    if faces is None:
        return None
    f = max(faces, key=lambda row: row[2] * row[3])
    eyes, nose, mouth = (f[4:6] + f[6:8]) / 2, f[8:10], (f[10:12] + f[12:14]) / 2
    face_height = max(float(np.linalg.norm(mouth - eyes)), 1.0)
    yaw = float(nose[0] - eyes[0]) / face_height
    pitch = float(nose[1] - eyes[1]) / face_height
    return float(f[14]), yaw, pitch


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder: Path = parser.parse_args().folder
    yolox = YoloX()
    yunet = cv2.FaceDetectorYN.create(str(MODELS / "yunet.onnx"), "", (640, 480), 0.5)
    for state in ("focused", "phone", "away", "absent"):
        for path in sorted((folder / state).glob("*.jpg")):
            bgr = cv2.imread(str(path))
            start = time.perf_counter()
            person, area = yolox.best(bgr, PERSON)
            phone, _ = yolox.again(PHONE)
            middle = time.perf_counter()
            found = face(yunet, bgr)
            end = time.perf_counter()
            text = "aucun" if found is None else "{:.2f} yaw {:+.2f} pitch {:.2f}".format(*found)
            print(
                f"{state:<8}{path.stem}  personne {person:.2f} (taille {area:.2f})  "
                f"téléphone {phone:.3f}  visage {text}  "
                f"[{middle - start:.2f} s + {end - middle:.3f} s]"
            )


if __name__ == "__main__":
    main()
