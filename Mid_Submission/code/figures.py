"""
figures.py -- Generate the figure used in the mid-semester report and deck.

    python3 figures.py

Requires matplotlib (optional; the committed PNG in ../results/ is the same
file). Everything else in this submission runs on the standard library alone.
"""

from __future__ import annotations

from pathlib import Path

from cost_model import ECLAS_CORRECTED, T3, ms

RESULTS = Path(__file__).resolve().parent.parent / "results"


def main() -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed. Install it with:")
        print("    pip3 install matplotlib")
        print("The committed figure in ../results/ is unaffected.")
        return

    RESULTS.mkdir(parents=True, exist_ok=True)
    phases = ["Message signing", "Individual verify"]
    paper = [0.8841, 0.8841]
    actual = [ms(ECLAS_CORRECTED[p][0]) for p in phases]
    kamil = [ms({"Te_m": 3, "Te_a": 2, "Th": 3}),
             ms({"Te_m": 2, "Te_a": 1, "Th": 1})]

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    x = range(len(phases))
    w = 0.26
    ax.bar([i - w for i in x], paper, w, color="#d98c3f",
           label="ECLAS as claimed (Table 4)")
    ax.bar(list(x), actual, w, color="#b0413e",
           label="ECLAS recounted (this work)")
    ax.bar([i + w for i in x], kamil, w, color="#2f6f9f",
           label="Kamil et al. [23], as printed")
    ax.set_xticks(list(x))
    ax.set_xticklabels(phases)
    ax.set_ylabel("time (ms), analytical, Table 3 constants")
    ax.set_title("The paper's efficiency claim, recounted")
    ax.grid(axis="y", alpha=.3)
    ax.legend(fontsize=8)
    for i, vals in enumerate(zip(paper, actual, kamil)):
        for dx, v in zip((-w, 0, w), vals):
            ax.text(i + dx, v + .02, f"{v:.3f}", ha="center", fontsize=7)
    fig.tight_layout()
    out = RESULTS / "fig_cost_model_corrected.png"
    fig.savefig(out, dpi=160)
    print(f"wrote {out}")

    print()
    print("Corrected against claimed, using the paper's own Table 3 constants:")
    for p, a, c, k in zip(phases, paper, actual, kamil):
        print(f"  {p:<20} claimed {a:.4f} ms   actual {c:.4f} ms   "
              f"Kamil et al. [23] {k:.4f} ms")
    print(f"\n  ECLAS individual verify is "
          f"{actual[1] / kamil[1]:.2f}x the cost of Kamil et al. [23], "
          f"not less than it.")


if __name__ == "__main__":
    main()
