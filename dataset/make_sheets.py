import csv
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
COLS, ROWS, CELL = 8, 6, 200

with (ROOT / "photos.csv").open() as f:
    photos = [p for p in csv.DictReader(f) if not p["keep"] or "--all" in sys.argv]
(ROOT / "sheets").mkdir(exist_ok=True)
for start in range(0, len(photos), COLS * ROWS):
    sheet = np.full((ROWS * (CELL + 20), COLS * CELL, 3), 255, np.uint8)
    for i, photo in enumerate(photos[start:start + COLS * ROWS]):
        image = cv2.imread(str(ROOT / "images" / photo["filename"]))
        scale = (CELL - 6) / max(image.shape[:2])
        thumb = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        y, x = i // COLS * (CELL + 20), i % COLS * CELL
        sheet[y + 20:y + 20 + thumb.shape[0], x:x + thumb.shape[1]] = thumb
        color = (0, 0, 200) if photo["keep"] == "no" else (0, 0, 0)
        cv2.putText(sheet, f"{start + i} {photo['filename'][:-4]}"[:26], (x + 2, y + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)
    cv2.imwrite(str(ROOT / "sheets" / f"sheet_{start // (COLS * ROWS) + 1}.jpg"), sheet)
