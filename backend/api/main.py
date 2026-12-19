import base64

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from photo_enhancer import assess
from photo_enhancer.enhance import selective
from photo_enhancer.features import extract, histogram

MAX_SIDE = 1600

app = FastAPI(title="Food Photo Enhancement")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])
reference = assess.load()


async def read_rgb(upload: UploadFile) -> np.ndarray:
    data = np.frombuffer(await upload.read(), np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise HTTPException(400, f"Cannot read image: {upload.filename}")
    scale = min(1, MAX_SIDE / max(image.shape[:2]))
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def encode(image: np.ndarray) -> str:
    _, data = cv2.imencode(".jpg", image[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    return base64.b64encode(data).decode()


def describe(image: np.ndarray) -> dict:
    return {"image": encode(image), "scores": assess.score(extract(image), reference),
            "histogram": histogram(image).tolist()}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/enhance")
async def enhance(photo: UploadFile = File(...)):
    image = await read_rgb(photo)
    result = selective(image, reference)
    return {"issues": result.issues, "steps": [name for name, _ in result.steps],
            "before": describe(image), "after": describe(result.image)}
