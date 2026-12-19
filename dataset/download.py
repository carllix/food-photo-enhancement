import csv
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = ("https://datasets-server.huggingface.co/rows?dataset=ethz/food101"
       "&config=default&split=validation&offset={}&length={}")
CLASSES, PER_CLASS_ROWS, PER_CLASS = 101, 250, 3


def fetch(url: str) -> bytes:
    for attempt in range(8):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and exc.code < 500:
                raise
            time.sleep(int(exc.headers.get("Retry-After") or 90))
        except OSError:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Giving up on {url.split('?')[0]}")


def read_page(index: int) -> dict:
    cached = ROOT / "images" / ".pages" / f"{index}.json"
    if cached.exists():
        page = json.loads(cached.read_text())
        names = page["features"][1]["type"]["names"]
        if all((ROOT / "images" / f"{names[item['row']['label']]}_{n}.jpg").exists()
               for n, item in enumerate(page["rows"])):
            return page
    page = json.loads(fetch(API.format(index * PER_CLASS_ROWS, PER_CLASS)))
    cached.parent.mkdir(exist_ok=True)
    cached.write_text(json.dumps(page))
    time.sleep(3)
    return page


def fetch_class(index: int) -> list[dict]:
    page = read_page(index)
    names = page["features"][1]["type"]["names"]
    rows = []
    for n, item in enumerate(page["rows"]):
        label = names[item["row"]["label"]]
        path = ROOT / "images" / f"{label}_{n}.jpg"
        if not path.exists():
            path.write_bytes(fetch(item["row"]["image"]["src"]))
        rows.append({"filename": path.name, "label": label, "source_row": item["row_idx"],
                     "split": "test", "keep": ""})
    return rows


if __name__ == "__main__":
    with ThreadPoolExecutor(1) as pool:
        rows = [row for group in pool.map(fetch_class, range(CLASSES)) for row in group]
    table = ROOT / "photos.csv"
    if table.exists():
        with table.open() as f:
            known = {row["filename"]: row for row in csv.DictReader(f)}
        for row in rows:
            if row["filename"] in known:
                row.update({k: known[row["filename"]][k] for k in ("split", "keep")})
    with table.open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["filename"]))
    print(f"{len(rows)} photos, {len({r['label'] for r in rows})} classes")
