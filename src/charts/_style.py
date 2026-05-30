"""
_style.py
─────────
Shared editorial styling for the Toei Animation chart suite.
Palette + typography aligned with the imDataa visual identity
(navy / gold / teal accents on neutral ground).
"""

import matplotlib.pyplot as plt
from matplotlib import rcParams

# ── Palette ──────────────────────────────────────────────────────────────
INK         = "#1F2937"   # near-black, body text
INK_SOFT    = "#4B5563"   # secondary text
PAPER       = "#FAFAF7"   # warm off-white background
GRID        = "#E5E7EB"   # soft grid

NAVY        = "#1E3A5F"   # primary — real/structural series
RED         = "#C8553D"   # nominal / monetary illusion accent
GOLD        = "#D4A53A"   # Top 2 franchises (DBZ + One Piece)
TEAL        = "#3B7A78"   # secondary structural (Others)
SAND        = "#9CA3AF"   # neutral mid-tone
FX_FILL     = "#F2D7D0"   # FX illusion shaded area


def apply_editorial_style():
    """Set rcParams once for the whole script."""
    rcParams.update({
        # Typography
        "font.family":        "serif",
        "font.serif":         ["DejaVu Serif", "Liberation Serif", "FreeSerif"],
        "font.size":          11,
        "axes.titlesize":     14,
        "axes.titleweight":   "normal",
        "axes.labelsize":     10.5,
        "axes.labelcolor":    INK_SOFT,
        "xtick.labelsize":    9.5,
        "ytick.labelsize":    9.5,
        "xtick.color":        INK_SOFT,
        "ytick.color":        INK_SOFT,
        "legend.fontsize":    9.5,
        "legend.frameon":     False,

        # Figure
        "figure.facecolor":   PAPER,
        "axes.facecolor":     PAPER,
        "savefig.facecolor":  PAPER,
        "savefig.dpi":        150,
        "figure.dpi":         100,

        # Axes / grid
        "axes.edgecolor":     INK_SOFT,
        "axes.linewidth":     0.8,
        "axes.spines.top":    False,
        "axes.spines.right":  False,
        "axes.grid":          True,
        "grid.color":         GRID,
        "grid.linewidth":     0.6,
        "grid.alpha":         0.7,
    })


def add_footer(fig, source_text):
    """Editorial-style footer with source / methodology note."""
    fig.text(
        0.012, 0.012, source_text,
        ha="left", va="bottom",
        fontsize=8, color=INK_SOFT, style="italic",
    )
