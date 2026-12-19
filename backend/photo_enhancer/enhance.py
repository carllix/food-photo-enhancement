from dataclasses import dataclass, field

import cv2
import numpy as np

from photo_enhancer.assess import Reference, diagnose
from photo_enhancer.features import TO_LINEAR, extract, illuminant, luma, to_srgb

GAMMA_LIMITS = (0.35, 2.8)
MAX_GAIN = 3.0
MAX_EXPOSURE = 8.0
LUMA = np.array([0.2126, 0.7152, 0.0722])

STEPS = {
    "white_balance": ("warm", "cool"),
    "contrast": ("low_contrast",),
    "exposure": ("dark", "bright"),
}


@dataclass
class Result:
    image: np.ndarray
    issues: list[str] = field(default_factory=list)
    steps: list[tuple[str, np.ndarray]] = field(default_factory=list)


def apply_gains(image: np.ndarray, gains: np.ndarray) -> np.ndarray:
    linear = TO_LINEAR[image]
    out = linear * gains
    out *= (linear @ LUMA).mean() / max((out @ LUMA).mean(), 1e-6)
    return to_srgb(out)


def shift_warmth(image: np.ndarray, target: float) -> np.ndarray:
    shift = (target - extract(image).warmth) / 2
    return apply_gains(image, np.array([2 ** shift, 1, 2 ** -shift]))


def neutral_balance(image: np.ndarray, p: int) -> np.ndarray:
    light = illuminant(image, p)
    return apply_gains(image, light[1] / light)


def adjust_gamma(image: np.ndarray, target: float) -> np.ndarray:
    mean = np.clip(luma(image).mean() / 255, 0.01, 0.99)
    gamma = np.clip(np.log(target) / np.log(mean), *GAMMA_LIMITS)
    table = np.round(255 * (np.arange(256) / 255) ** gamma).astype(np.uint8)
    return cv2.LUT(image, table)


def scale_light(image: np.ndarray, level: float, target: float) -> np.ndarray:
    target, level = np.interp((target, max(level, 0.05)), np.arange(256) / 255, TO_LINEAR)
    return to_srgb(TO_LINEAR[image] * min(target / level, MAX_EXPOSURE))


def stretch_contrast(image: np.ndarray, target: float) -> np.ndarray:
    gray = luma(image)
    shadow, highlight = np.percentile(gray, (5, 99))
    mean = gray.mean()
    # solve 1 - p5/p99 = target after stretching both percentiles around the mean
    above, below = highlight - mean, mean - shadow
    gain = mean * target / max(below + above * (1 - target), 1e-3)
    gain = np.clip(gain, 1, MAX_GAIN)
    table = np.clip(np.round(mean + (np.arange(256) - mean) * gain), 0, 255).astype(np.uint8)
    return cv2.LUT(image, table)


def adjust_exposure(image: np.ndarray, reference: Reference) -> np.ndarray:
    features = extract(image)
    if features.highlight < reference["highlight"].target:
        return scale_light(image, features.highlight, reference["highlight"].target)
    if features.brightness > reference["brightness"].target:
        return scale_light(image, features.brightness, reference["brightness"].target)
    return image


def apply_step(step: str, image: np.ndarray, reference: Reference) -> np.ndarray:
    if step == "white_balance":
        return shift_warmth(image, reference["warmth"].target)
    if step == "exposure":
        return adjust_exposure(image, reference)
    return stretch_contrast(image, reference["contrast"].target)


def selective(image: np.ndarray, reference: Reference) -> Result:
    result = Result(image)
    if "blurry" in diagnose(extract(image), reference):
        result.issues.append("blurry")
    for step, handled in STEPS.items():
        found = [i for i in diagnose(extract(result.image), reference) if i in handled]
        if found:
            result.issues += found
            result.image = apply_step(step, result.image, reference)
            result.steps.append((step, result.image))
    return result


def apply_all(image: np.ndarray, reference: Reference) -> np.ndarray:
    for step in STEPS:
        image = apply_step(step, image, reference)
    return image


def generic(image: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(neutral_balance(image, 1), cv2.COLOR_RGB2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
