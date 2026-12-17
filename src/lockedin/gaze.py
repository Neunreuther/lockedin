"""Read gaze and head direction from a frame with OpenCV only.

This runs Google's Face Landmarker model files without the MediaPipe library, because
that library sends usage metrics to Google.
"""

import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

MODELS = Path(__file__).resolve().parents[2] / "models"
INPUT = 256
# Landmarks the blendshape model expects, from MediaPipe's face_blendshapes_graph.cc.
SUBSET = np.array(
    """
0 1 4 5 6 7 8 10 13 14 17 21 33 37 39 40 46 52 53 54 55 58 61 63 65 66 67 70 78 80 81 82
84 87 88 91 93 95 103 105 107 109 127 132 133 136 144 145 146 148 149 150 152 153 154 155
157 158 159 160 161 162 163 168 172 173 176 178 181 185 191 195 197 234 246 249 251 263
267 269 270 276 282 283 284 285 288 291 293 295 296 297 300 308 310 311 312 314 317 318
321 323 324 332 334 336 338 356 361 362 365 373 374 375 377 378 379 380 381 382 384 385
386 387 388 389 390 397 398 400 402 405 409 415 454 466 468 469 470 471 472 473 474 475
476 477
""".split(),
    dtype=int,
)
RIGHT_EYE, LEFT_EYE = 33, 263  # outer eye corners
BLINK, LOOK_DOWN = slice(9, 11), slice(11, 13)  # left and right scores


@dataclass(frozen=True)
class Gaze:
    look_down: float  # 0 to 1
    blink: float  # 0 to 1
    yaw: float  # degrees; 0 faces the camera
    size: float  # face height as a share of the image height


class FaceReader:
    def __init__(self) -> None:
        self._faces = cv2.FaceDetectorYN.create(str(MODELS / "yunet.onnx"), "", (640, 480), 0.6)
        self._mesh = cv2.dnn.readNetFromTFLite(str(MODELS / "face_landmarks_detector.tflite"))
        self._shapes = cv2.dnn.readNetFromTFLite(str(MODELS / "face_blendshapes.tflite"))

    def read(self, bgr: np.ndarray) -> Gaze | None:
        """Return where the largest face is looking, or None without a face."""
        self._faces.setInputSize((bgr.shape[1], bgr.shape[0]))
        faces = self._faces.detect(bgr)[1]
        if faces is None:
            return None
        x, y, w, h = max(faces, key=lambda face: face[2] * face[3])[:4]
        points = self._landmarks(bgr, np.array([x + w / 2, y + h / 2]), 1.5 * max(w, h), 0.0)
        # A second pass, framed by the first one, is what MediaPipe does between video frames.
        low, high = points[:, :2].min(0), points[:, :2].max(0)
        eyes = points[LEFT_EYE] - points[RIGHT_EYE]
        roll = math.atan2(eyes[1], eyes[0])
        points = self._landmarks(bgr, (low + high) / 2, 1.5 * float((high - low).max()), roll)

        self._shapes.setInput(points[SUBSET, :2][None].astype(np.float32))
        scores = self._shapes.forward().ravel()
        eyes = points[LEFT_EYE] - points[RIGHT_EYE]
        return Gaze(
            look_down=float(scores[LOOK_DOWN].mean()),
            blink=float(scores[BLINK].mean()),
            yaw=math.degrees(math.atan2(eyes[2], math.hypot(eyes[0], eyes[1]))),
            size=float(h / bgr.shape[0]),
        )

    def _landmarks(
        self, bgr: np.ndarray, center: np.ndarray, size: float, roll: float
    ) -> np.ndarray:
        """Return 478 points (x, y, z) in image pixels from a rotated square crop."""
        scale = size / INPUT
        cos, sin = math.cos(roll) * scale, math.sin(roll) * scale
        half = INPUT / 2
        to_image = np.array(
            [
                [cos, -sin, center[0] - cos * half + sin * half],
                [sin, cos, center[1] - sin * half - cos * half],
            ]
        )
        crop = cv2.warpAffine(
            bgr, to_image, (INPUT, INPUT), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP
        )
        self._mesh.setInput(cv2.dnn.blobFromImage(crop, 1 / 255, swapRB=True))
        outputs = self._mesh.forward(self._mesh.getUnconnectedOutLayersNames())
        raw = next(out for out in outputs if out.size == 1434).reshape(478, 3)
        flat = np.column_stack([raw[:, :2], np.ones(478)]) @ to_image.T
        return np.column_stack([flat, raw[:, 2] * scale])
