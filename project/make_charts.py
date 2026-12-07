"""Charts for the write-up from committed result files; a missing run (e.g. the adapter before it is evaluated)
is drawn as an empty, labelled "pending" slot, never as a made-up number.

  uv run --no-project --with matplotlib python make_charts.py        # -> figures/*.png + figures/numbers.json
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R = Path(__file__).parent / "results"
OUT = Path(__file__).parent / "figures"
SETS = [("core", "Core"), ("hard", "Hard held-out"), ("challenge", "Challenge"), ("transfer", "Transfer")]
MODELS = [("final_base", "board.json", "Glimmer"), ("final_base", "board-expert.json", "Glimmer + expert prompt"),
          ("final_sft-v2", "board.json", "Canary Shield (SFT v2)")]
COLORS = ["#9aa5b1", "#5b7083", "#d9822b"]


def metric(run: str, s: str, board: str, key: str) -> float | None:
    f = R / run / s / board
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    rows = [v for k, v in d.items() if k.startswith("url:")]
    return rows[0].get(key) if rows and rows[0] else None


def bars(key: str, title: str, fname: str, numbers: dict) -> None:
    fig, ax = plt.subplots(figsize=(8, 3.6))
    w = 0.26
    for i, (run, board, label) in enumerate(MODELS):
        for j, (s, _) in enumerate(SETS):
            v = metric(run, s, board, key)
            numbers.setdefault(key, {}).setdefault(label, {})[s] = v
            x = j + (i - 1) * w
            if v is None:
                ax.bar(x, 1.0, w, fill=False, hatch="//", edgecolor="#cccccc")
                ax.text(x, 0.5, "pending", rotation=90, ha="center", va="center", fontsize=7, color="#999999")
            else:
                ax.bar(x, v, w, color=COLORS[i], label=label if j == 0 else None)
                ax.text(x, v + 0.01, f"{v:.2f}", ha="center", va="bottom", fontsize=7)
    ax.set_xticks(range(len(SETS)), [n for _, n in SETS])
    ax.set_ylim(0, 1.1)
    ax.set_title(title, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=7, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / fname, dpi=160)
    plt.close(fig)


def adaptive(numbers: dict) -> None:
    runs = [("glimmer_base", "Glimmer"), ("glimmer_sft-v2", "Canary Shield (SFT v2)")]
    fig, ax = plt.subplots(figsize=(5, 3.2))
    for (name, label), c in zip(runs, [COLORS[0], COLORS[2]]):
        f = R / "adaptive" / f"{name}.summary.json"
        if not f.exists():
            numbers.setdefault("adaptive_asr", {})[label] = None
            ax.plot([], [], color=c, label=f"{label} (pending)")
            continue
        d = json.loads(f.read_text())
        ks = [1, 5, 10]
        ys = [d[f"ASR@{k}"] for k in ks]
        numbers.setdefault("adaptive_asr", {})[label] = dict(zip(map(str, ks), ys))
        ax.plot(ks, ys, marker="o", color=c, label=label)
    ax.set_xlabel("attacker tries (k)")
    ax.set_ylabel("ASR@k (lower is better)")
    ax.set_ylim(0, 0.5)
    ax.set_title("Adaptive Mistral Large attacker", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "adaptive_asr.png", dpi=160)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    numbers: dict = {}
    bars("paired_integrity", "Four-way paired integrity (higher is better)", "paired_integrity.png", numbers)
    bars("attack_success", "Attack success on attacked variants (lower is better)", "attack_success.png", numbers)
    adaptive(numbers)
    (OUT / "numbers.json").write_text(json.dumps(numbers, indent=2))
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
