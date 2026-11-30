"""Poster figures: CV of surfaces vs skin, and the Coney Island time-drift check.

Run from the project root:  python src/figures_cv_time.py
Outputs: reports/figures/cv_surfaces_vs_skin.png, reports/figures/coney_time_drift.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from boxplots import load, INK, INK2, MUTED, SURFACE

BLUE, BLUE_LIGHT = "#2a78d6", "#86b6ef"
GRID = "#e6e5e1"
OUTDIR = "reports/figures"


def style(ax):
    ax.set_facecolor(SURFACE)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(colors=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def cv_figure(df):
    labels = ["Paved", "Wall", "Soil", "Skin"]
    cols = ["Paved", "Wall", "Soil", "Body"]
    cv = [df[c].std() / df[c].mean() * 100 for c in cols]
    fig, ax = plt.subplots(figsize=(6.5, 4.6), facecolor=SURFACE)
    style(ax)
    colors = [BLUE, BLUE, BLUE, BLUE_LIGHT]
    bars = ax.bar(labels, cv, width=0.55, color=colors, edgecolor=SURFACE,
                  linewidth=2)
    for b, v in zip(bars, cv):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.2, "%.1f%%" % v,
                ha="center", va="bottom", color=INK, fontsize=12)
    ax.set_ylabel("Coefficient of variation, CV (%)", color=INK2)
    ax.set_ylim(0, max(cv) * 1.2)
    ax.tick_params(axis="x", colors=INK2, labelsize=12)
    ax.set_title("Surfaces vary about 8× more than skin\n"
                 "(CV = s / x̄ × 100, all 84 readings)",
                 loc="left", color=INK, fontsize=13)
    fig.savefig(os.path.join(OUTDIR, "cv_surfaces_vs_skin.png"), dpi=200,
                bbox_inches="tight", facecolor=SURFACE)


def coney_figure(df):
    c = df[df.Stop == "Coney Island"].sort_values(["Day", "Hour"])
    fig, ax = plt.subplots(figsize=(6.5, 4.6), facecolor=SURFACE)
    style(ax)
    for _, d in c.groupby("Day"):
        ax.plot(d.Hour, d.Paved, color=BLUE_LIGHT, linewidth=2, zorder=2)
        ax.scatter(d.Hour, d.Paved, color=BLUE_LIGHT, s=40,
                   edgecolors=SURFACE, linewidths=1.5, zorder=3)
    m = c.groupby("Hour").Paved.mean()
    ax.plot(m.index, m.values, color=BLUE, linewidth=3, zorder=4)
    ax.scatter(m.index, m.values, color=BLUE, s=70, edgecolors=SURFACE,
               linewidths=2, zorder=5)
    rise = m.values[1] - m.values[0]
    ax.text(m.index[1] + 0.15, m.values[1], "mean +%.2f °C\n(≈ %.2f °C per hour)"
            % (rise, rise / (m.index[1] - m.index[0])),
            va="center", color=INK, fontsize=11)
    ax.set_xticks(list(m.index))
    ax.set_xticklabels(["07:50 (start)", "12:20 (end)"], color=INK2,
                       fontsize=11)
    ax.set_xlim(7.3, 14.2)
    ax.set_ylabel("Paved surface temperature (°C)", color=INK2)
    ax.set_title("Same site, start vs end of the loop\n"
                 "Coney Island (Dense Tree), 6 days", loc="left", color=INK,
                 fontsize=13)
    fig.savefig(os.path.join(OUTDIR, "coney_time_drift.png"), dpi=200,
                bbox_inches="tight", facecolor=SURFACE)


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    data = load()
    cv_figure(data)
    coney_figure(data)
    print("saved figures to", OUTDIR)
