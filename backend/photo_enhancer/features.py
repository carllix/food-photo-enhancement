from dataclasses import dataclass

import cv2
import numpy as np

MINKOWSKI_P = 6
CLIP_LEVEL = 0.98
SHARPNESS_SIDE = 512

_levels = np.arange(256) / 255
TO_LINEAR = np.where(_levels <= 0.04045, _levels / 12.92,
                     ((_levels + 0.055) / 1.055) ** 2.4).astype(np.float32)


@dataclass(frozen=True)
class Features:
    brightness: float
    highlight: float
    clipped: float
    contrast: float
    warmth: float
    sharpness: float


def to_srgb(linear: np.ndarray) -> np.ndarray:
    x = np.clip(linear, 0, 1)
    out = np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
    return np.round(out * 255).astype(np.uint8)


def luma(image: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)


def histogram(image: np.ndarray, bins: int = 64) -> np.ndarray:
    counts = np.bincount(luma(image).ravel().astype(int) * bins // 256, minlength=bins)
    return counts / counts.sum()


def illuminant(image: np.ndarray, p: int = MINKOWSKI_P) -> np.ndarray:
    pixels = image.reshape(-1, 3)
    peak = pixels.max(axis=1)
    usable = (peak < 250) & (peak > 5)
    if usable.mean() > 0.01:
        pixels = pixels[usable]
    linear = TO_LINEAR[pixels].astype(np.float64)
    return np.maximum((linear ** p).mean(axis=0) ** (1 / p), 1e-4)


def sharpness(image: np.ndarray) -> float:
    gray = luma(image)
    scale = SHARPNESS_SIDE / max(gray.shape)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = gray.astype(np.float32) / 255
    return float(cv2.Laplacian(gray, cv2.CV_32F).var() / max(gray.var(), 1e-6))


def extract(image: np.ndarray) -> Features:
    gray = luma(image) / 255
    shadow, highlight = np.percentile(gray, (5, 99))
    red, _, blue = illuminant(image)
    return Features(
        brightness=float(gray.mean()),
        highlight=float(highlight),
        clipped=float((gray > CLIP_LEVEL).mean()),
        contrast=float((highlight - shadow)
                       / max(highlight, 1 / 255)),
        warmth=float(np.log2(red / blue)),
        sharpness=sharpness(image))
