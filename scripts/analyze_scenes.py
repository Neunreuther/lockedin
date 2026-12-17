"""Compare the recorded scenes: which signal separates phone use from work?"""

import csv
import statistics
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "data" / "signals"
SCENES = ("reading", "typing", "phone_visible", "phone_hidden")
WINDOW_S = 8.0
PHONE_SCORE = 0.25


def rolling_medians(rows: list[dict[str, str]], column: str) -> list[float]:
    """Median of one signal over every full window of WINDOW_S seconds."""
    points = [(float(r["time_s"]), float(r[column])) for r in rows if r[column]]
    return [
        statistics.median(v for t, v in points if end - WINDOW_S < t <= end)
        for end, _ in points
        if end >= WINDOW_S
    ]


def spread(values: list[float]) -> str:
    return f"min {min(values):.2f}  médiane {statistics.median(values):.2f}  max {max(values):.2f}"


def main() -> None:
    windows: dict[str, list[float]] = {}
    for scene in SCENES:
        with (FOLDER / f"{scene}.csv").open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        phone = [float(r["phone"]) for r in rows if r["phone"]]
        hits = sum(p >= PHONE_SCORE for p in phone)
        seconds = float(rows[-1]["time_s"])
        windows[scene] = rolling_medians(rows, "blink")
        print(f"\n{scene} : {len(rows)} mesures en {seconds:.0f} s")
        print(f"  téléphone vu        : {hits}/{len(phone)}, score max {max(phone):.2f}")
        print(f"  yeux baissés, 8 s   : {spread(rolling_medians(rows, 'look_down'))}")
        print(f"  paupières, 8 s      : {spread(windows[scene])}")

    print(f"\nFenêtres de {WINDOW_S:.0f} s au-dessus du seuil de paupières :")
    for threshold in (0.22, 0.25, 0.28, 0.31, 0.34):
        shares = (f"{s} {sum(v >= threshold for v in w) / len(w):.0%}" for s, w in windows.items())
        print(f"  {threshold:.2f} : " + ", ".join(shares))


if __name__ == "__main__":
    main()
