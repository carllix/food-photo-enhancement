<div align="center">
    <img src="frontend/public/logo.png" width="140" alt="Menu Photo Check logo"/>
    <h1>Menu Photo Check</h1>
    <p><em>Automatic quality assessment and selective enhancement of food menu photos using histogram, color cast, and sharpness analysis</em></p>
    <p>
        <img src="https://img.shields.io/badge/Python-3.11-3776AB" alt="Python 3.11"/>
        <img src="https://img.shields.io/badge/uv-package%20manager-DE5FE9" alt="uv"/>
        <img src="https://img.shields.io/badge/OpenCV-5.1-5C3EE8" alt="OpenCV 5.1"/>
        <img src="https://img.shields.io/badge/FastAPI-0.168-009688" alt="FastAPI"/>
        <img src="https://img.shields.io/badge/React-19-61DAFB" alt="React 19"/>
    </p>
    <p><a href="paper.pdf">Paper</a> · <a href="https://youtu.be/nd4U0vEdBzk">Video presentation</a></p>
    <img src="docs/ui.jpg" width="1000" alt="Menu Photo Check web app"/>
</div>

---

## Description

Sellers on food delivery apps take their own menu photos with a phone, and these photos often come out dark, dull, or yellowish. Applying the same automatic edit to every photo can fix them, but it also changes photos that are already good. Menu Photo Check first checks what is wrong with a photo and then applies only the corrections it needs.

1. **Features**: six numbers are computed from each photo: mean luma, the share of near-white pixels, the 99th luma percentile, contrast relative to the bright area, the warmth of the estimated light (Shades of Gray), and sharpness (variance of the Laplacian over the luma variance).
2. **Diagnosis**: each feature is compared with a normal range taken from 45 food photos with no visible problems. The 5th and 95th percentiles are the bounds, and the median is the correction target.
3. **Selective enhancement**: white balance, contrast stretching and exposure correction run in that order, and the photo is checked again after every step. A good photo is left unchanged. Blurry photos are only flagged, because blur cannot be fixed with histogram operations.

The web app runs this flow on many photos at once and labels each one **Fixed**, **Good** or **Retake**.

---

## Results

Evaluated on 60 test photos from Food-101 under 15 conditions: the original and 14 synthetic degradations. Every result is compared with the original photo.

| Method | ΔE<sub>00</sub> | PSNR | SSIM |
| --- | --- | --- | --- |
| No correction | 11.05 | 21.63 dB | 0.867 |
| Gray World + CLAHE | 14.78 | 16.85 dB | 0.795 |
| All corrections | 6.37 | 25.42 dB | 0.921 |
| **Selective** | **6.30** | **27.02 dB** | **0.928** |

Means over the 780 inputs without blur. Lower ΔE<sub>00</sub> is better.

The overall ΔE<sub>00</sub> of selective correction is not significantly different from applying all corrections (Wilcoxon p = 0.86). The difference is on photos that are already good: selective correction gives 2.72 against 4.54 and leaves 39 of the 60 originals untouched. Diagnosis F1 ranges from 0.66 for cool color casts to 0.86 for dark photos, and blur is found with a recall of 0.99 and no false detections. The full analysis is in the [paper](paper.pdf).

---

## Features

- **Batch upload**: drop or choose many photos at once. Two photos are checked at a time.
- **Labels**: every photo is tagged **Fixed**, **Good** or **Retake**, with a short reason.
- **Before and after**: the original and the corrected photo side by side, each with its luma histogram.
- **Scores**: brightness, contrast and color scores out of 100 before and after, plus a sharpness check.
- **Shooting tips**: a tip for the next photo based on the problem that was found.
- **Download**: save one photo, or **Download all** as a ZIP archive.
- **Guide**: a short usage guide behind the **Guide** button in the top bar.

---

## Project Structure

```
.
├── backend/
│   ├── api/
│   │   └── main.py
│   ├── photo_enhancer/
│   │   ├── features.py
│   │   ├── assess.py
│   │   ├── enhance.py
│   │   ├── degrade.py
│   │   └── reference.json
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
├── dataset/
│   ├── download.py
│   ├── make_sheets.py
│   ├── photos.csv
│   └── images/
├── experiments/
│   ├── run_experiments.py
│   ├── make_figures.py
│   └── results/
└── docs/
```

`backend/photo_enhancer` holds the feature, diagnosis, correction and degradation code, and both the API and the experiment scripts import it. `reference.json` stores the normal ranges from the calibration photos.

---

## Dependencies

- Python 3.11
- [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- Backend libraries (exact versions in `backend/uv.lock`):

| Library | Version | Used for |
| --- | --- | --- |
| `opencv-python-headless` | 5.1 | Color conversion, Laplacian, CLAHE, Gaussian blur |
| `numpy` | 2.4 | Histograms and array operations |
| `scikit-image` | 0.26 | ΔE<sub>00</sub>, PSNR and SSIM |
| `fastapi` | 0.168 | API |
| `pandas`, `scipy`, `matplotlib` | | Experiments, Wilcoxon and Spearman tests, figures |

- Frontend: React 19, TypeScript, Vite, lucide-react.

---

## Dataset

The experiments use photos from [Food-101](https://huggingface.co/datasets/ethz/food101). The first three photos of each of the 101 categories were taken from the validation split, and the photos that looked dark, blurry, filtered or color cast were removed by eye. The 189 photos left are split by category: 45 `calibration`, 84 `development` and 60 `test` from 33 categories not used in the other splits. `dataset/photos.csv` lists the split of every photo, and `keep = yes` marks the photos used.

The photos are not in the repo, so download them first:

```bash
python3 dataset/download.py
```

The script needs no extra libraries and can be stopped and run again; it continues where it left off.

---

## How to Run

### Web app

1. Clone the repository

   ```bash
   git clone https://github.com/carllix/food-photo-enhancement.git
   cd food-photo-enhancement
   ```

2. Start the backend on port 8000

   ```bash
   cd backend
   uv sync
   uv run fastapi dev api/main.py
   ```

   Without uv, run `pip install -r requirements.txt` and then `fastapi dev api/main.py`.

3. Start the frontend in another terminal. Vite forwards `/api` requests to the backend.

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. Open the URL shown by Vite, usually `http://localhost:5173`. Click **Guide** in the top bar to see how to use the app.

### Experiments

Run these from the repository root after downloading the dataset.

```bash
uv run --project backend python experiments/run_experiments.py
```

The script first sets the normal ranges from the calibration photos and overwrites `backend/photo_enhancer/reference.json`, so restart the backend afterwards. It then evaluates the test split by default; pass `development` to evaluate the other split. The CSV results go to `experiments/results/`.

To redraw the paper figures from those results:

```bash
uv run --project backend python experiments/make_figures.py
```

The figures go to `paper/figures/`, which is created if it does not exist.

---

## Author

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/carllix">
        <img src="https://avatars.githubusercontent.com/carllix" width="100" style="border-radius: 50%;" /><br />
        <span><b>Carlo Angkisan</b></span><br/>
        <p>13523091</p>
      </a>
    </td>
  </tr>
</table>
