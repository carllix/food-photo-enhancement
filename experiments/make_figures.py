import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from run_experiments import FIGURES, RESULTS, quality, read

from photo_enhancer import assess
from photo_enhancer.degrade import degrade
from photo_enhancer.enhance import apply_all, generic, selective
from photo_enhancer.features import histogram, luma

plt.rcParams.update({"font.family": "serif", "font.size": 8, "pdf.fonttype": 42})
ROWS = ["clean", "dark_2", "low_contrast_2", "low_contrast_warm"]
TEXT = {"hist": ["Original", "Dark", "Low contrast"], "luma": "Luma", "share": "Share of pixels",
        "cols": ["Original", "Input", "Gray World + CLAHE", "All corrections", "Selective"],
        "rows": ["Good photo", "Dark 2", "Low contrast 2", "Low contrast\n+ warm"]}


def typical(table: pd.DataFrame, condition: str, used: set) -> str:
    rows = table[(table["condition"] == condition) & (table["method"] == "selective")]
    rows = rows[~rows["filename"].isin(used)]
    return rows.iloc[(rows["delta_e"] - rows["delta_e"].median()).abs().argsort()]["filename"].iloc[0]


def histograms(name: str):
    original = read(name)
    images = [original, degrade(original, "dark_2"), degrade(original, "low_contrast_2")]
    fig, axes = plt.subplots(2, 3, figsize=(3.5, 2.6), height_ratios=[1.4, 1])
    for i, (image, title) in enumerate(zip(images, TEXT["hist"])):
        axes[0, i].imshow(image)
        axes[0, i].set_title(f"({'abc'[i]}) {title}", fontsize=8)
        axes[0, i].axis("off")
        shadow, highlight = np.percentile(luma(image) / 255, (5, 99))
        ax = axes[1, i]
        ax.bar(np.arange(64) / 64, histogram(image), width=1 / 64, align="edge", color="0.45")
        for value in (shadow, highlight):
            ax.axvline(value, color="#c0392b", lw=0.9, ls="--")
        ax.set(xlim=(0, 1), yticks=[], xlabel=TEXT["luma"])
        ax.set_xticks([0, 0.5, 1], ["0", "0.5", "1"], fontsize=7)
        ax.set_title(f"$c = {(highlight - shadow) / highlight:.2f}$", fontsize=7, pad=3)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1, 0].set_ylabel(TEXT["share"], fontsize=7)
    fig.tight_layout(pad=0.3, h_pad=1.2, w_pad=1.2)
    fig.savefig(FIGURES / "histograms.pdf", dpi=200)
    plt.close(fig)


def examples(names: list[str]):
    reference = assess.load()
    fig, axes = plt.subplots(len(ROWS), 5, figsize=(7.1, 6.1))
    for r, (condition, name) in enumerate(zip(ROWS, names)):
        original = read(name)
        image = degrade(original, condition)
        outputs = [original, image, generic(image), apply_all(image, reference),
                   selective(image, reference).image]
        for c, out in enumerate(outputs):
            side = min(out.shape[:2])
            y, x = (out.shape[0] - side) // 2, (out.shape[1] - side) // 2
            ax = axes[r, c]
            ax.imshow(out[y:y + side, x:x + side])
            ax.set(xticks=[], yticks=[])
            if r == 0:
                ax.set_title(TEXT["cols"][c], fontsize=8)
            if c:
                ax.set_xlabel(f"$\\Delta E_{{00}}$ = {quality(original, out)['delta_e']:.2f}",
                              fontsize=7, labelpad=2)
        axes[r, 0].set_ylabel(TEXT["rows"][r], fontsize=8)
    fig.tight_layout(pad=0.4, h_pad=0.5, w_pad=0.3)
    fig.savefig(FIGURES / "examples.pdf", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    FIGURES.mkdir(parents=True, exist_ok=True)
    table = pd.read_csv(RESULTS / "methods_raw.csv")
    names = []
    for condition in ROWS:
        names.append(typical(table, condition, set(names)))
    print(dict(zip(ROWS, names)))
    histograms(names[1])
    examples(names)
