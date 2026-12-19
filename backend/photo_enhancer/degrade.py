import cv2
import numpy as np

from photo_enhancer.features import TO_LINEAR, luma, to_srgb

JPEG_QUALITY = 90

CONDITIONS = {
    "clean": [],
    "dark_1": [("exposure", -1.0)],
    "dark_2": [("exposure", -2.0)],
    "bright_1": [("exposure", 0.7)],
    "bright_2": [("exposure", 1.4)],
    "low_contrast_1": [("contrast", 0.6)],
    "low_contrast_2": [("contrast", 0.4)],
    "warm_1": [("warmth", 0.8)],
    "warm_2": [("warmth", 1.6)],
    "cool_1": [("warmth", -0.8)],
    "cool_2": [("warmth", -1.6)],
    "dark_warm": [("warmth", 1.2), ("exposure", -1.5)],
    "low_contrast_warm": [("warmth", 1.2), ("contrast", 0.5)],
    "blur_1": [("blur", 1.0)],
    "blur_2": [("blur", 2.0)],
}


def true_issues(condition: str) -> set[str]:
    names = {"exposure": ("dark", "bright"), "warmth": ("cool", "warm"),
             "contrast": ("low_contrast", "low_contrast"), "blur": ("blurry", "blurry")}
    return {names[kind][amount > 0] for kind, amount in CONDITIONS[condition]}


def degrade(image: np.ndarray, condition: str) -> np.ndarray:
    for kind, amount in CONDITIONS[condition]:
        if kind == "exposure":
            image = to_srgb(TO_LINEAR[image] * 2 ** amount)
        elif kind == "warmth":
            image = to_srgb(TO_LINEAR[image] * np.array([2 ** (amount / 2), 1, 2 ** (-amount / 2)]))
        elif kind == "blur":
            image = cv2.GaussianBlur(image, (0, 0), amount)
        else:
            mean = luma(image).mean()
            image = np.round(mean + (image - mean) * amount).astype(np.uint8)
    if condition == "clean":
        return image
    _, data = cv2.imencode(".jpg", image[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    return cv2.imdecode(data, cv2.IMREAD_COLOR)[..., ::-1].copy()
