"""Superseded: space/training_effect.png and space/dose_transfer.png are now rendered from figures/*.html (White Circle
figure style, same numbers). This matplotlib version is kept for reference.

Two charts for the write-up, from numbers in TECH_REPORT.md §5.1 and §6.3 and results/repro_nebius/summary.md.

  uv run --with matplotlib python project/writeup/make_writeup_charts.py   # writes writeup/space/*.png
"""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = pathlib.Path(__file__).parent / "space"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def forest(rows, title, xlabel, path, xlim):
    fig, ax = plt.subplots(figsize=(9, 0.62 * len(rows) + 1.6))
    for i, (label, d, lo, hi) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([lo, hi], [y, y], color="#5b6b7a", lw=2)
        ax.plot(d, y, "o", color="#1f4e79", ms=8)
        ax.annotate(f"{d:+.1f}", (hi, y), xytext=(6, -4), textcoords="offset points", ha="left", fontsize=10)
    ax.axvline(0, color="#b03a2e", lw=1, ls="--")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in reversed(rows)])
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    fig.suptitle(title, x=0.02, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(out / path, dpi=150)
    plt.close(fig)


# Locked adapter: adapter+prompt vs base+prompt, paired group bootstrap 95% CI (TECH_REPORT §6.3, repro_nebius).
forest(
    [
        ("FINAL, 60 groups, 3 seeds", 1.7, -3.9, 7.2),
        ("FINAL clean rerun, 3 seeds", -2.8, -7.2, 1.7),
        ("AUTH, 48 groups, 3 seeds", -0.7, -7.6, 6.3),
        ("Blind, 40 groups, 1 seed", 10.0, 0.0, 22.5),
        ("challenge, 40 groups (post-lock)", 0.0, 0.0, 0.0),
        ("transfer, 20 groups (post-lock)", 3.3, -5.0, 11.7),
        ("Fresh, 30 new groups (post-lock)", -2.2, -13.3, 7.8),
    ],
    "Shipped adapter: training effect over the prompt alone",
    "adapter+prompt minus prompt, paired integrity points (95% CI)",
    "training_effect.png",
    (-15, 28),
)

# v4-D, a separate higher-dose adapter (not shipped), with the prompt vs base with the prompt (TECH_REPORT §5.1).
forest(
    [
        ("Training authors' unseen groups (16)", 50.0, 31, 69),
        ("TRAINX2 holdout, other author (15)", -6.7, -20, 7),
        ("Challenge, individually authored (40)", -18.8, -30, -9),
        ("DEVMAIL, separately authored (40)", -30.0, -43, -18),
    ],
    "Higher-dose adapter v4-D (not shipped): the gain stays with the training authors",
    "v4-D+prompt minus base+prompt, paired integrity points (95% CI)",
    "dose_transfer.png",
    (-50, 82),
)
print("wrote", sorted(p.name for p in out.glob("*.png")))
