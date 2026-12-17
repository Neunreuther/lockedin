"""Measure Mirage on labelled photos against the thresholds in SPEC.md."""

import argparse
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import cv2

from lockedin.detector import MirageDetector
from lockedin.session import State

STATES = [State.FOCUSED, State.PHONE, State.AWAY, State.ABSENT]
MIN_RECALL = 0.8
MAX_FALSE_ALARMS = 0.1
MAX_SECONDS = 2.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="dossier avec un sous-dossier par état")
    folder: Path = parser.parse_args().folder

    detector = MirageDetector()
    results: dict[State, Counter[State]] = {state: Counter() for state in STATES}
    seconds: list[float] = []
    errors: list[str] = []
    for expected in STATES:
        for path in sorted((folder / expected).glob("*.jpg")):
            image = cv2.imread(str(path))
            if image is None:
                print(f"Photo illisible : {path}")
                return 1
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            start = time.perf_counter()
            found = detector.classify(rgb)
            seconds.append(time.perf_counter() - start)
            results[expected][found] += 1
            if found != expected:
                errors.append(f"  {expected}/{path.name} -> {found}")
        if not results[expected]:
            print(f"Aucune photo dans {folder / expected}")
            return 1

    print("\nattendu \\ trouvé " + "".join(f"{state:>9}" for state in STATES))
    for expected in STATES:
        print(f"{expected:<17}" + "".join(f"{results[expected][found]:>9}" for found in STATES))
    if errors:
        print("\nErreurs :", *errors, sep="\n")

    print()
    passed = True
    for state in STATES:
        rate = results[state][state] / results[state].total()
        ok = rate >= (1 - MAX_FALSE_ALARMS if state == State.FOCUSED else MIN_RECALL)
        passed &= ok
        print(f"{'OK  ' if ok else 'RATÉ'} {state} : {rate:.0%} reconnues")
    slowest = max(seconds)
    ok = slowest < MAX_SECONDS
    passed &= ok
    median = statistics.median(seconds)
    print(f"{'OK  ' if ok else 'RATÉ'} temps : {median:.2f} s médian, {slowest:.2f} s maximum")
    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
