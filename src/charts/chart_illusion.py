"""
chart_illusion.py
─────────────────
Chart 1 — Toei Overseas Licensing: nominal vs. real growth (FY2012 = base).
Visualises the monetary illusion driven by JPY depreciation post-FY2021.
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import matplotlib.pyplot as plt

from _style import (
    apply_editorial_style, add_footer,
    NAVY, RED, FX_FILL, INK, INK_SOFT,
)

# ── Configuration ────────────────────────────────────────────────────────
DATA_RAW    = Path("data/raw")
DATA_PROC   = Path("data/processed")
OUTPUT_DIR  = Path("output")
BASE_YEAR   = 2016                # Base 100 for indexation
OUTPUT_FILE = OUTPUT_DIR / "01_monetary_illusion.png"


def load_data() -> pd.DataFrame:
    """Load nominal JPY series + real USD series (already deflated, base FY2016)."""
    lic = pd.read_csv(DATA_RAW / "toei_segments_licensing.csv").set_index("Fiscal_Year")
    master = pd.read_csv(DATA_PROC / "toei_master.csv").set_index("Fiscal_Year")

    df = pd.DataFrame(index=lic.index)
    df["nominal_jpy"] = lic["overseas_licensing"]
    df["real_usd"]    = master["lic_overseas_licensing_usd_real"]
    return df.sort_index()


def index_to_base(series: pd.Series, base_year: int) -> pd.Series:
    """Convert a level series to an index series (base_year = 100)."""
    base_val = series.loc[base_year]
    return series / base_val * 100


def plot(df: pd.DataFrame) -> None:
    apply_editorial_style()

    nominal_idx = index_to_base(df["nominal_jpy"].dropna(), BASE_YEAR)
    real_idx    = index_to_base(df["real_usd"].dropna(), BASE_YEAR)

    fig, ax = plt.subplots(figsize=(11, 6.2))

    # ── Monetary illusion = shaded area between nominal and real ─────────
    common_idx = nominal_idx.index.intersection(real_idx.index)
    ax.fill_between(
        common_idx, real_idx.loc[common_idx], nominal_idx.loc[common_idx],
        where=(nominal_idx.loc[common_idx] > real_idx.loc[common_idx]),
        color=FX_FILL, alpha=0.85, zorder=1,
        label="Monetary illusion (FX tailwind)",
    )

    # ── Nominal series ──────────────────────────────────────────────────
    ax.plot(
        nominal_idx.index, nominal_idx.values,
        color=RED, linewidth=2.2, marker="o", markersize=5.5,
        markerfacecolor=RED, markeredgecolor="white", markeredgewidth=1.0,
        label="Nominal growth (JPY)", zorder=3,
    )

    # ── Real series ─────────────────────────────────────────────────────
    ax.plot(
        real_idx.index, real_idx.values,
        color=NAVY, linewidth=2.0, linestyle="--",
        marker="s", markersize=5.0,
        markerfacecolor=NAVY, markeredgecolor="white", markeredgewidth=1.0,
        label="Real growth (USD constant, FY2016 base)", zorder=2,
    )

    # ── Reference line at 100 ───────────────────────────────────────────
    ax.axhline(100, color=INK_SOFT, linewidth=0.6, linestyle=":", alpha=0.6)

    # ── Annotations on terminal values ──────────────────────────────────
    last_fy = nominal_idx.index.max()
    ax.annotate(
        f"{nominal_idx.loc[last_fy]:.0f}",
        xy=(last_fy, nominal_idx.loc[last_fy]),
        xytext=(8, 4), textcoords="offset points",
        fontsize=10, color=RED, fontweight="bold",
    )
    ax.annotate(
        f"{real_idx.loc[last_fy]:.0f}",
        xy=(last_fy, real_idx.loc[last_fy]),
        xytext=(8, -14), textcoords="offset points",
        fontsize=10, color=NAVY, fontweight="bold",
    )

    # ── Labels & title ──────────────────────────────────────────────────
    ax.set_title(
        "Toei Overseas Licensing — Real Growth vs. Monetary Illusion",
        loc="left", color=INK, pad=28,
        fontsize=14.5, fontweight="normal",
    )
    ax.text(
        0.0, 1.025,
        f"Index (Base 100 = FY{BASE_YEAR})  ·  Fiscal years apr–mar  ·  Real series deflated by CPI-U",
        transform=ax.transAxes, fontsize=9.5, color=INK_SOFT, style="italic",
    )

    ax.set_xlabel("Fiscal Year")
    ax.set_ylabel("Growth Index")
    ax.legend(loc="upper left", framealpha=0)

    # ── X-axis: integer fiscal years ────────────────────────────────────
    years = sorted(set(nominal_idx.index) | set(real_idx.index))
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years], rotation=0)
    ax.set_xlim(min(years) - 0.3, max(years) + 0.5)

    add_footer(
        fig,
        "Source: Toei Animation Keisu Shiryo (FY2012–FY2025)  ·  "
        "FX: yfinance JPY=X, fiscal-year average  ·  Deflator: BLS CPI-U  ·  "
        "imDataa / P4.1",
    )

    plt.tight_layout(rect=(0, 0.03, 1, 1))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_FILE, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {OUTPUT_FILE}")


if __name__ == "__main__":
    df = load_data()
    plot(df)
