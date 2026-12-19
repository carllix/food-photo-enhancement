import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from photo_enhancer.features import Features

REFERENCE_PATH = Path(__file__).with_name("reference.json")
PERCENTILES = (5, 50, 95)


@dataclass(frozen=True)
class Range:
    low: float
    target: float
    high: float


Reference = dict[str, Range]


def calibrate(features: list[Features]) -> Reference:
    rows = [asdict(f) for f in features]
    return {name: Range(*(float(v) for v in np.percentile([r[name] for r in rows], PERCENTILES)))
            for name in rows[0]}


def save(reference: Reference) -> None:
    data = {name: asdict(r) for name, r in reference.items()}
    REFERENCE_PATH.write_text(json.dumps(data, indent=2) + "\n")


def load() -> Reference:
    return {name: Range(**r) for name, r in json.loads(REFERENCE_PATH.read_text()).items()}


def diagnose(f: Features, ref: Reference) -> list[str]:
    issues = []
    if f.warmth > ref["warmth"].high:
        issues.append("warm")
    elif f.warmth < ref["warmth"].low:
        issues.append("cool")
    if f.contrast < ref["contrast"].low:
        issues.append("low_contrast")
    elif f.highlight < ref["highlight"].low:
        issues.append("dark")
    if (f.brightness > ref["brightness"].high
            or f.clipped > ref["clipped"].high):
        issues.append("bright")
    if f.sharpness < ref["sharpness"].low:
        issues.append("blurry")
    return issues


def closeness(value: float, r: Range, upper: bool = True, lower: bool = True) -> float:
    distance = max(r.low - value if lower else 0, value - r.high if upper else 0, 0)
    return 100 * max(0.0, 1 - distance / (r.high - r.low))


def score(features: Features, reference: Reference) -> dict[str, float]:
    scores = {
        "brightness": min(
            closeness(features.highlight, reference["highlight"], upper=False),
            closeness(features.brightness, reference["brightness"], lower=False),
            closeness(features.clipped, reference["clipped"], lower=False)),
        "contrast": closeness(features.contrast, reference["contrast"], upper=False),
        "warmth": closeness(features.warmth, reference["warmth"]),
    }
    return {**scores, "total": sum(scores.values()) / len(scores)}
