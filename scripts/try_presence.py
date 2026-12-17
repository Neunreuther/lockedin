"""Measure presence and phone detection using the objects Mirage names in data/samples."""

import statistics
import time
from pathlib import Path

import cactus
import cv2

import lockedin  # noqa: F401  (turns Cactus telemetry off)

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"
PEOPLE = {"man", "woman", "person", "boy", "girl"}
MIN_AREA = 0.2  # share of the image a seated person covers; chosen on data/tryout


def area(box: list[int]) -> float:
    left, top, right, bottom = box
    return (right - left) * (bottom - top) / 1_000_000


def main() -> None:
    model = cactus.Mirage()
    seconds: list[float] = []
    for state in ("focused", "phone", "away", "absent"):
        present = phones = total = 0
        for path in sorted((SAMPLES / state).glob("*.jpg")):
            rgb = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
            start = time.perf_counter()
            objects = model.describe(rgb, sections=["objects"]).get("objects", [])
            seconds.append(time.perf_counter() - start)
            people = [o for o in objects if PEOPLE & set(o["name"].lower().split())]
            present += any(area(o["bbox"]) >= MIN_AREA for o in people)
            phones += any("phone" in o["name"].lower() for o in objects)
            total += 1
        print(f"{state:<8} présent {present}/{total}, téléphone {phones}/{total}")
    print(f"temps : {statistics.median(seconds):.2f} s médian, {max(seconds):.2f} s maximum")


if __name__ == "__main__":
    main()
