"""Box plots of surface temperature by LCZ class, plus IQR / outlier table.

Run from the project root:  python src/boxplots.py
Outputs: reports/figures/boxplots_surface.png and a printed IQR table.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

DATA = "data/agu-cycle1.xlsx"
OUT = "reports/figures/boxplots_surface.png"
ORDER = ["Compact High", "Compact Low", "Compact Mid",
         "Open High", "Open Mid", "Open Low", "Dense Tree"]
SURFACES = ["Paved", "Wall", "Soil"]

INK, INK2, MUTED, SURFACE = "#0b0b0b", "#52514e", "#898781", "#fcfcfb"
# Sequential blue ramp (light -> dark) for time of day
TIME_CMAP = LinearSegmentedColormap.from_list(
    "time", ["#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])


def load():
    days = []
    for i in range(1, 7):
        d = pd.read_excel(DATA, sheet_name="Day %d" % i)
        d.columns = ["Time", "Stop", "StopType", "Paved", "Body", "Wall", "Soil"]
        d["Day"] = i
        days.append(d)
    df = pd.concat(days, ignore_index=True)
    df["StopType"] = df["StopType"].str.strip()
    df["LCZ"] = df["StopType"].str.replace(r"\s*#\d+$", "", regex=True)
    df["Hour"] = df["Time"].apply(lambda t: t.hour + t.minute / 60)
    return df


def ib_quartiles(x):
    """Q1/Q3 as medians of lower/upper halves, excluding the median if n is odd."""
    x = np.sort(np.asarray(x))
    n, h = len(x), len(x) // 2
    lower, upper = x[:h], x[h + (n % 2):]
    return np.median(lower), np.median(x), np.median(upper)


def iqr_table(df):
    rows = []
    for s in SURFACES + ["Body"]:
        for lcz in ORDER:
            x = df.loc[df.LCZ == lcz, s]
            q1, med, q3 = ib_quartiles(x)
            iqr = q3 - q1
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            out = x[(x < lo) | (x > hi)].tolist()
            rows.append([s, lcz, x.min(), q1, med, q3, x.max(),
                         x.max() - x.min(), iqr, lo, hi, out])
    return pd.DataFrame(rows, columns=["Surface", "LCZ", "Min", "Q1", "Median",
                                       "Q3", "Max", "Range", "IQR",
                                       "LowerFence", "UpperFence", "Outliers"])


def plot(df):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, axes = plt.subplots(1, 3, figsize=(18, 6), sharey=True,
                             facecolor=SURFACE)
    norm = plt.Normalize(7.75, 12.5)
    rng = np.random.RandomState(4)
    for ax, s in zip(axes, SURFACES):
        ax.set_facecolor(SURFACE)
        # Box statistics use the IB/GDC quartile method; whiskers stop at
        # the most extreme reading inside the 1.5 x IQR fences.
        stats = []
        for l in ORDER:
            x = df.loc[df.LCZ == l, s].values
            q1, med, q3 = ib_quartiles(x)
            iqr = q3 - q1
            inside = x[(x >= q1 - 1.5 * iqr) & (x <= q3 + 1.5 * iqr)]
            stats.append(dict(med=med, q1=q1, q3=q3, whislo=inside.min(),
                              whishi=inside.max(), fliers=[]))
        ax.bxp(stats, widths=0.55, showfliers=False,
                   medianprops=dict(color=INK, linewidth=2),
                   boxprops=dict(color=INK2, linewidth=1.2),
                   whiskerprops=dict(color=INK2, linewidth=1.2),
                   capprops=dict(color=INK2, linewidth=1.2))
        for i, l in enumerate(ORDER, start=1):
            sub = df[df.LCZ == l]
            xs = i + rng.uniform(-0.18, 0.18, len(sub))
            ax.scatter(xs, sub[s], c=sub.Hour, cmap=TIME_CMAP, norm=norm,
                       s=34, edgecolors=SURFACE, linewidths=1, zorder=3)
        ax.set_title(s + " surface", color=INK, fontsize=13, loc="left")
        ax.set_xticks(range(1, len(ORDER) + 1))
        ax.set_xticklabels(ORDER, rotation=35, ha="right",
                           rotation_mode="anchor", color=INK2, fontsize=10)
        ax.yaxis.grid(True, color="#e6e5e1", linewidth=0.8)
        ax.set_axisbelow(True)
        for sp in ["top", "right"]:
            ax.spines[sp].set_visible(False)
        for sp in ["left", "bottom"]:
            ax.spines[sp].set_color(MUTED)
        ax.tick_params(colors=MUTED)
    axes[0].set_ylabel("Temperature (°C)", color=INK2)
    sm = plt.cm.ScalarMappable(cmap=TIME_CMAP, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, ax=axes, fraction=0.015, pad=0.01)
    cb.set_ticks([8, 9, 10, 11, 12])
    cb.set_ticklabels(["08:00", "09:00", "10:00", "11:00", "12:00"])
    cb.set_label("Time of reading", color=INK2)
    cb.outline.set_visible(False)
    fig.suptitle("Surface temperature by Local Climate Zone, Singapore "
                 "(n = 12 readings per class: 2 stops × 6 days, 07:50–12:20)",
                 x=0.06, ha="left", color=INK, fontsize=14)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=200, bbox_inches="tight", facecolor=SURFACE)


if __name__ == "__main__":
    df = load()
    pd.set_option("display.width", 200)
    print(iqr_table(df).round(2).to_string(index=False))
    plot(df)
    print("saved", OUT)
