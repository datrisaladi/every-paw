"""Shared chart style."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, MUTED = "#257de0", "#f47230", "#c9ced6"
INK, SOFT = "#191919", "#666666"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": SOFT,
        "xtick.color": SOFT,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#d9d9d9",
        "figure.dpi": 100,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    }
)
