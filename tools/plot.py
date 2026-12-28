"""Redraw report Figures 4–5 and the supplementary trial counts from the raw CSVs."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

from figure_style import fonts
from summarize import summarize

ROOT = Path(__file__).resolve().parents[1]
BLUE = "#124372"
TEAL = "#08716C"


def axes(height, ylabel, xlabel="每批訊息數（筆）"):
    fig, ax = plt.subplots(figsize=(15.85 / 2.54, height / 72))
    # Explicit physical margins keep the vertical axis text inside the PNG at 390 dpi.
    fig.subplots_adjust(left=.116, right=.98, bottom=35 / height, top=1 - 6 / height)
    ax.grid(axis="y", color="#DBE3EB", linewidth=.7)
    ax.set_ylabel(ylabel, labelpad=6)
    ax.set_xlabel(xlabel, labelpad=2)
    return fig, ax


def save(fig, folder, name):
    fig.savefig(folder / f"{name}.png", dpi=390, facecolor="white")
    plt.close(fig)


def timing(rows, sizes, folder):
    fig, ax = axes(156, "處理時間（ms）")
    maximum = 0.0
    for key, color, marker, label in (("seq", BLUE, "o", "逐筆驗章"),
                                      ("total", TEAL, "s", "RSU處理與AS驗章")):
        values = np.array([row[key + "_mean"] for row in rows])
        sd = np.array([row[key + "_sd"] for row in rows])
        maximum = max(maximum, float(max(values + sd)))
        ax.errorbar(sizes, values, yerr=sd, marker=marker, markersize=4.0,
                    lw=1.8, capsize=2.5, elinewidth=1.0, color=color, label=label)
        ax.annotate(f"{values[-1]:.3f}", (100, values[-1]), xytext=(8, 0),
                    textcoords="offset points", ha="left", va="center", color=color)
    ax.set(xlim=(-2, 117), xticks=sizes)
    if 125 <= maximum <= 200:
        ax.set(ylim=(-4, 208), yticks=[0, 50, 100, 150, 200])
    else:
        ax.set(xlim=(-2, 123), ylim=(-.02 * maximum, 1.12 * maximum))
    ax.legend(loc="upper left", borderaxespad=.2, labelspacing=.18, handlelength=1.6,
              handletextpad=.45)
    save(fig, folder, "batch")


def lengths(rows, sizes, folder):
    fig, ax = axes(157, "封裝長度（MB）")
    positions = np.arange(len(sizes))
    for key, label, color, offset in (("single_frames", "逐筆封裝", BLUE, -.195),
                                      ("bundle", "聚合封裝", TEAL, .195)):
        values = [row[key] / 1e6 for row in rows]
        bars = ax.bar(positions + offset, values, width=.345, color=color, label=label)
        bar = bars[-1]
        ax.annotate(f"{values[-1]:.1f}", (bar.get_x() + bar.get_width() / 2, values[-1]),
                    xytext=(offset * 15, 3), textcoords="offset points", ha="center",
                    va="bottom", color=color, fontsize=12)
    ax.set(xlim=(-.59, 5.64), xticks=positions, xticklabels=sizes, ylim=(0, 274),
           yticks=[0, 50, 100, 150, 200, 250])
    ax.legend(loc="upper left", borderaxespad=.2, labelspacing=.22, handlelength=1.45,
              handletextpad=.45)
    save(fig, folder, "wire")


def attempts(distribution, folder):
    counts = np.zeros(9, dtype=int)
    for row in distribution:
        counts[min(row["trials"], 9) - 1] += row["frequency"]
    fig, ax = axes(178, "簽章筆數", "每筆簽章的取樣嘗試次數")
    x = np.arange(1, 10)
    bars = ax.bar(x, counts, width=.62, color=[BLUE] * 8 + [TEAL])
    ax.bar_label(bars, padding=3, fontsize=12)
    ax.set_xticks(x, [str(i) for i in range(1, 9)] + ["≥9"])
    ax.set(xlim=(.3, 9.7), ylim=(0, max(counts) * 1.23))
    save(fig, folder, "trials")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=ROOT / "data/full")
    parser.add_argument("output", type=Path, nargs="?", default=ROOT / "recomputed")
    args = parser.parse_args()
    target = args.output.resolve()
    if target == ROOT / "data" or ROOT / "data" in target.parents:
        parser.error("Choose a separate output directory outside data/.")
    plt.rcParams.update({
        "font.family": fonts(), "font.size": 12, "axes.linewidth": .7,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.edgecolor": "#94A4B1", "axes.labelcolor": "#172F47", "text.color": "#172F47",
        "xtick.color": "#172F47", "ytick.color": "#172F47", "xtick.major.size": 0,
        "ytick.major.size": 0, "xtick.major.pad": 5, "ytick.major.pad": 5,
        "legend.frameon": False, "legend.fontsize": 12, "axes.unicode_minus": False,
    })
    _, batches, frames, trials = summarize(args.input, target / "summary")
    if "paper_bundle" not in frames[0]:
        parser.error("Use full-profile data for report figures.")
    dest = target / "figures"
    dest.mkdir(parents=True, exist_ok=True)
    sizes = np.array([row["count"] for row in batches], dtype=int)
    timing(batches, sizes, dest)
    lengths(frames, sizes, dest)
    attempts(trials, dest)
    print("[PASS] Wrote batch.png, wire.png and trials.png in", dest)


if __name__ == "__main__":
    main()

