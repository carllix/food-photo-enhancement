import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon
from skimage.color import deltaE_ciede2000, rgb2lab
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from photo_enhancer import assess
from photo_enhancer.degrade import CONDITIONS, degrade, true_issues
from photo_enhancer.enhance import (adjust_exposure, adjust_gamma, apply_all, generic,
                                    neutral_balance, selective, shift_warmth)
from photo_enhancer.features import extract

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "experiments" / "results"
FIGURES = ROOT / "paper" / "figures"
ISSUES = ["dark", "bright", "low_contrast", "warm", "cool", "blurry"]
CORRECTABLE = ISSUES[:-1]
EXPOSURE_CONDITIONS = ["dark_1", "dark_2", "bright_1", "bright_2"]
WB_CONDITIONS = ["clean", "warm_1", "warm_2", "cool_1", "cool_2"]


def read(name: str) -> np.ndarray:
    return cv2.imread(str(ROOT / "dataset" / "images" / name))[..., ::-1].copy()


def quality(original: np.ndarray, image: np.ndarray) -> dict:
    half = [cv2.resize(i, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            for i in (original, image)]
    return {
        "psnr": min(peak_signal_noise_ratio(original, image), 60.0)
        if not np.array_equal(original, image) else 60.0,
        "ssim": structural_similarity(original, image, channel_axis=2),
        "delta_e": float(deltaE_ciede2000(rgb2lab(half[0]), rgb2lab(half[1])).mean()),
    }


def evaluate(name: str) -> tuple[list, list, list, list]:
    reference = assess.load()
    original = read(name)
    diagnosis, methods, balance, exposure = [], [], [], []
    for condition in CONDITIONS:
        image = degrade(original, condition)
        result = selective(image, reference)
        truth = true_issues(condition)
        diagnosis.append({"filename": name, "condition": condition,
                          "score": assess.score(extract(image), reference)["total"],
                          **{f"true_{i}": i in truth for i in ISSUES},
                          **{f"pred_{i}": i in result.issues for i in ISSUES}})
        if condition.startswith("blur"):
            continue
        outputs = {"none": image, "generic": generic(image),
                   "all": apply_all(image, reference), "selective": result.image}
        methods += [{"filename": name, "condition": condition, "method": method,
                     **quality(original, out)} for method, out in outputs.items()]
        if condition in WB_CONDITIONS:
            outputs = {"none": image, "gray_world": neutral_balance(image, 1),
                       "shades_of_gray": neutral_balance(image, 6),
                       "food_reference": shift_warmth(image, reference["warmth"].target)}
            warm_food = extract(original).warmth > reference["warmth"].target
            balance += [{"filename": name, "condition": condition, "method": method,
                         "warm_food": warm_food, **quality(original, out)}
                        for method, out in outputs.items()]
        if condition in EXPOSURE_CONDITIONS:
            outputs = {"none": image,
                       "gamma": adjust_gamma(image, reference["brightness"].target),
                       "light_scaling": adjust_exposure(image, reference)}
            exposure += [{"filename": name, "condition": condition, "method": method,
                          **quality(original, out)} for method, out in outputs.items()]
    return diagnosis, methods, balance, exposure


def detection_table(rows: pd.DataFrame) -> pd.DataFrame:
    table = []
    sharp = rows[~rows["condition"].str.startswith("blur")]
    for issue in ISSUES:
        subset = rows if issue == "blurry" else sharp
        true, pred = subset[f"true_{issue}"], subset[f"pred_{issue}"]
        hit = (true & pred).sum()
        precision, recall = hit / max(pred.sum(), 1), hit / max(true.sum(), 1)
        table.append({"issue": issue, "precision": precision, "recall": recall,
                      "f1": 2 * precision * recall / max(precision + recall, 1e-9)})
    return pd.DataFrame(table)


def paired_tests(methods: pd.DataFrame) -> pd.DataFrame:
    metrics = ["psnr", "ssim", "delta_e"]
    per_photo = methods.groupby(["filename", "method"])[metrics].mean().unstack("method")
    rows = []
    for other in ["all", "none", "generic"]:
        for metric in metrics:
            a, b = per_photo[metric]["selective"], per_photo[metric][other]
            better = (a > b) if metric != "delta_e" else (a < b)
            rows.append({"scope": "overall", "versus": other, "metric": metric,
                         "selective": a.mean(), "other": b.mean(), "selective_better": better.mean(),
                         "p": wilcoxon(a, b).pvalue})
    for condition, group in methods.groupby("condition", sort=False):
        pair = group.pivot(index="filename", columns="method", values="delta_e")
        a, b = pair["selective"], pair["all"]
        rows.append({"scope": condition, "versus": "all", "metric": "delta_e",
                     "selective": a.mean(), "other": b.mean(), "selective_better": (a < b).mean(),
                     "p": wilcoxon(a, b).pvalue if (a != b).any() else 1.0})
    return pd.DataFrame(rows)


def score_correlation(diagnosis: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for issue in CORRECTABLE:
        levels = {"clean": 0, f"{issue}_1": 1, f"{issue}_2": 2}
        group = diagnosis[diagnosis["condition"].isin(levels)]
        test = spearmanr(group["condition"].map(levels), group["score"])
        rows.append({"issue": issue, "rho": test.statistic, "p": test.pvalue})
    return pd.DataFrame(rows)


def main():
    photos = pd.read_csv(ROOT / "dataset" / "photos.csv", keep_default_na=False)
    photos = photos[photos["keep"] == "yes"]
    calibration = photos[photos["split"] == "calibration"]["filename"]
    split = sys.argv[1] if len(sys.argv) > 1 else "test"
    test = photos[photos["split"] == split]["filename"].tolist()
    assess.save(assess.calibrate([extract(read(name)) for name in calibration]))
    print(f"calibration {len(calibration)}, {split} {len(test)}")

    with Pool(6) as pool:
        parts = list(pool.imap(evaluate, test))
    diagnosis, methods, balance, exposure = (pd.DataFrame([row for part in parts for row in part[i]])
                                             for i in range(4))
    diagnosis.to_csv(RESULTS / "diagnosis_raw.csv", index=False)
    methods.to_csv(RESULTS / "methods_raw.csv", index=False)

    metrics = ["psnr", "ssim", "delta_e"]
    tables = {
        "e1_diagnosis": detection_table(diagnosis),
        "e2_methods": methods.groupby(["condition", "method"], sort=False)[metrics].mean().reset_index(),
        "e2_overall": methods.groupby("method", sort=False)[metrics].mean().reset_index(),
        "e3_white_balance": balance.groupby(["condition", "warm_food", "method"],
                                            sort=False)[metrics].mean().reset_index(),
        "e2_exposure": exposure.groupby(["condition", "method"],
                                        sort=False)[metrics].mean().reset_index(),
        "e4_score": diagnosis.groupby("condition", sort=False)["score"].agg(["mean", "std"]).reset_index(),
        "e2_tests": paired_tests(methods),
        "e4_correlation": score_correlation(diagnosis),
    }
    for name, table in tables.items():
        if "p" in table:
            table.to_csv(RESULTS / f"{name}.csv", index=False, float_format="%.4g")
        else:
            table.round(4).to_csv(RESULTS / f"{name}.csv", index=False)
        print(f"\n{name}\n{table.round(3).to_string(index=False)}")
    clean = diagnosis[diagnosis["condition"] == "clean"]
    touched = clean[[f"pred_{i}" for i in CORRECTABLE]].any(axis=1).mean()
    print(f"\nclean photos changed by the selective method: {touched:.1%}")
    blurred = diagnosis[diagnosis["condition"].str.startswith("blur")]
    print("\nrecall of blur per level and other issues found on blurred photos")
    print(blurred.groupby("condition")[[f"pred_{i}" for i in ISSUES]].mean().round(3).to_string())
    print("\nblur flagged per condition")
    print(diagnosis.groupby("condition", sort=False)["pred_blurry"].mean().round(3).to_string())


if __name__ == "__main__":
    main()
