"""
chart_concentration.py
──────────────────────
Chart 2 — Concentration risk in Toei Overseas Licensing portfolio.
Top 2 franchises (Dragon Ball Z + One Piece) vs. rest of catalogue,
expressed in real USD (CPI-U deflated, base FY2016).
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import matplotlib.pyplot as plt

from _style import (
    apply_editorial_style, add_footer,
    GOLD, TEAL, INK, INK_SOFT,
)

# ── Configuration ────────────────────────────────────────────────────────
DATA_PROC   = Path("data/processed")
OUTPUT_DIR  = Path("output")
BASE_YEAR   = 2016
OUTPUT_FILE = OUTPUT_DIR / "02_concentration_risk.png"


def load_data() -> pd.DataFrame:
    master = pd.read_csv(DATA_PROC / "toei_master.csv").set_index("Fiscal_Year")
    df = pd.DataFrame(index=master.index)
    df["top2"]   = master["ol_top_2_overseas_usd_real"]
    df["others"] = master["ol_others_overseas_usd_real"]
    df["total"]  = master["ol_total_overseas_licensing_usd_real"]
    df["top2_share_pct"] = (df["top2"] / df["total"] * 100).round(1)
    return df.dropna()


def plot(df: pd.DataFrame) -> None:
    apply_editorial_style()

    fig, ax = plt.subplots(figsize=(11, 6.2))
    years = df.index.astype(int).to_list()
    bar_w = 0.72

    # ── Stacked bars ────────────────────────────────────────────────────
    bars_top2 = ax.bar(
        years, df["top2"], width=bar_w,
        color=GOLD, edgecolor="white", linewidth=0.8,
        label="Top 2 franchises (Dragon Ball + One Piece)",
        zorder=2,
    )
    bars_oth = ax.bar(
        years, df["others"], width=bar_w, bottom=df["top2"],
        color=TEAL, edgecolor="white", linewidth=0.8,
        label="Rest of catalogue",
        zorder=2,
    )

    # ── Share annotation (Top 2 % of total) on each bar top ─────────────
    for fy, total, share in zip(years, df["total"], df["top2_share_pct"]):
        ax.annotate(
            f"{share:.0f}%",
            xy=(fy, total),
            xytext=(0, 5), textcoords="offset points",
            ha="center", va="bottom",
            fontsize=8.5, color=INK_SOFT, style="italic",
        )

    # ── Titles ──────────────────────────────────────────────────────────
    ax.set_title(
        "Concentration Risk in Overseas Licensing — Top 2 vs. Rest of Catalogue",
        loc="left", color=INK, pad=28, fontsize=14.5,
    )
    ax.text(
        0.0, 1.025,
        f"Real USD millions (CPI-U deflated, FY{BASE_YEAR} base)  ·  Labels: Top 2 share of total",
        transform=ax.transAxes, fontsize=9.5, color=INK_SOFT, style="italic",
    )

    ax.set_xlabel("Fiscal Year")
    ax.set_ylabel("Real USD millions (FY2016 base)")
    ax.legend(loc="upper left", framealpha=0)
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years])
    ax.set_ylim(0, df["total"].max() * 1.18)

    add_footer(
        fig,
        "Source: Toei Animation Keisu Shiryo — Overseas Licensing Top 4 Titles (FY2016–FY2025)  ·  "
        "FX-neutralised  ·  imDataa / P4.1",
    )

    plt.tight_layout(rect=(0, 0.03, 1, 1))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_FILE, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {OUTPUT_FILE}")


if __name__ == "__main__":
    df = load_data()
    plot(df)
