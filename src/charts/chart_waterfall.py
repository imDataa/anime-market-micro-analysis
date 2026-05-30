"""
chart_waterfall.py
──────────────────
Chart 3 — Growth decomposition of Toei Overseas Licensing (FY2021 → FY2025).
Sequential Laspeyres methodology: FX effect first, then volume by sub-portfolio.

Self-validating: asserts component sum == reported terminal value.
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import matplotlib.pyplot as plt

from _style import (
    apply_editorial_style, add_footer,
    NAVY, RED, GOLD, TEAL, INK, INK_SOFT,
)

# ── Configuration ────────────────────────────────────────────────────────
DATA_RAW    = Path("data/raw")
OUTPUT_DIR  = Path("output")
BASE_FY     = 2021
CURRENT_FY  = 2025
OUTPUT_FILE = OUTPUT_DIR / "03_waterfall_FY2021_FY2025.png"


def compute_decomposition() -> dict:
    """Laspeyres sequential decomposition: FX-first → volume by segment."""
    titles = pd.read_csv(DATA_RAW / "toei_overseas_licensing_titles.csv").set_index("Fiscal_Year")
    fx     = pd.read_csv(DATA_RAW / "usdjpy_fiscal_toei.csv").set_index("Fiscal_Year")

    fx_base = fx.loc[BASE_FY, "usdjpy_fy_avg"]
    fx_curr = fx.loc[CURRENT_FY, "usdjpy_fy_avg"]
    fx_ratio = fx_base / fx_curr   # < 1 when JPY has weakened

    def vol_at_base_rate(jpy_curr: float) -> float:
        """Convert current JPY revenue to a constant-FX equivalent (in base-FY JPY)."""
        return jpy_curr * fx_ratio

    # ── Step 1: total FX effect ─────────────────────────────────────────
    rev_base = titles.loc[BASE_FY, "total_overseas_licensing"]
    rev_curr = titles.loc[CURRENT_FY, "total_overseas_licensing"]
    rev_curr_at_base_fx = vol_at_base_rate(rev_curr)
    fx_effect = rev_curr - rev_curr_at_base_fx

    # ── Step 2: split organic volume by sub-portfolio ───────────────────
    top2_curr_at_base = vol_at_base_rate(titles.loc[CURRENT_FY, "top_2_overseas"])
    others_curr_at_base = vol_at_base_rate(titles.loc[CURRENT_FY, "others_overseas"])

    vol_top2   = top2_curr_at_base   - titles.loc[BASE_FY, "top_2_overseas"]
    vol_others = others_curr_at_base - titles.loc[BASE_FY, "others_overseas"]

    # ── Closure assertion ───────────────────────────────────────────────
    components_sum = rev_base + fx_effect + vol_top2 + vol_others
    closure_err = abs(components_sum - rev_curr)
    assert closure_err < 1e-6, (
        f"Waterfall closure failed: components sum to {components_sum:,.6f}, "
        f"expected {rev_curr:,.6f} (err={closure_err:.6e})"
    )

    return {
        "rev_base":     rev_base,
        "fx_effect":    fx_effect,
        "vol_top2":     vol_top2,
        "vol_others":   vol_others,
        "rev_curr":     rev_curr,
        "fx_base":      fx_base,
        "fx_curr":      fx_curr,
    }


def plot(comp: dict) -> None:
    apply_editorial_style()

    labels = [
        f"FY{BASE_FY}\nBase",
        "FX Effect\n(Weak Yen)",
        "Volume\n(DBZ + One Piece)",
        "Volume\n(Other Titles)",
        f"FY{CURRENT_FY}\nTotal",
    ]
    values = [
        comp["rev_base"], comp["fx_effect"], comp["vol_top2"],
        comp["vol_others"], comp["rev_curr"],
    ]
    colors = [NAVY, RED, GOLD, TEAL, NAVY]

    fig, ax = plt.subplots(figsize=(11, 6.6))

    # ── Compute floor (bottom of each bar) for waterfall layout ─────────
    floors = [0.0]
    running = comp["rev_base"]
    for delta in [comp["fx_effect"], comp["vol_top2"], comp["vol_others"]]:
        floors.append(running)
        running += delta
    floors.append(0.0)   # final total bar

    bar_w = 0.62
    xs = list(range(5))

    # ── Bars ────────────────────────────────────────────────────────────
    for i, (x, val, floor, color) in enumerate(zip(xs, values, floors, colors)):
        ax.bar(
            x, val, width=bar_w, bottom=floor,
            color=color, edgecolor=INK, linewidth=0.6,
            zorder=2,
        )

    # ── Connector lines between bars ────────────────────────────────────
    cumul = [comp["rev_base"]]
    for delta in [comp["fx_effect"], comp["vol_top2"], comp["vol_others"]]:
        cumul.append(cumul[-1] + delta)
    cumul.append(comp["rev_curr"])

    for i in range(4):
        y = cumul[i]
        ax.plot(
            [xs[i] + bar_w / 2, xs[i + 1] - bar_w / 2],
            [y, y],
            color=INK_SOFT, linewidth=0.8, linestyle="--", zorder=1,
        )

    # ── Value labels ────────────────────────────────────────────────────
    for i, (x, val, floor) in enumerate(zip(xs, values, floors)):
        top = floor + val
        if i == 0 or i == 4:
            label = f"{val:,.0f}"
        else:
            sign = "+" if val >= 0 else ""
            label = f"{sign}{val:,.0f}"
        ax.annotate(
            label,
            xy=(x, top),
            xytext=(0, 6), textcoords="offset points",
            ha="center", va="bottom",
            fontsize=10, color=INK, fontweight="bold",
        )

    # ── Share annotations (% of total growth) for the 3 components ──────
    # If the bar is too small to host the label inside, place it next to the value label.
    total_growth = comp["rev_curr"] - comp["rev_base"]
    component_shares = {
        1: comp["fx_effect"]  / total_growth * 100,
        2: comp["vol_top2"]   / total_growth * 100,
        3: comp["vol_others"] / total_growth * 100,
    }
    y_threshold = (max(cumul) * 1.13) * 0.08   # ~8% of plot height
    for i, share in component_shares.items():
        x = xs[i]
        floor = floors[i]
        val = values[i]
        if val < y_threshold:
            # Small bar: append share to the top label, outside the bar
            ax.annotate(
                f"({share:.0f}% of growth)",
                xy=(x, floor + val),
                xytext=(0, 22), textcoords="offset points",
                ha="center", va="bottom",
                fontsize=8.5, color=INK_SOFT, style="italic",
            )
        else:
            mid_y = floor + val / 2
            ax.annotate(
                f"{share:.0f}% of growth",
                xy=(x, mid_y),
                ha="center", va="center",
                fontsize=8.5, color="white", style="italic",
            )

    # ── Titles ──────────────────────────────────────────────────────────
    ax.set_title(
        f"Growth Decomposition — Toei Overseas Licensing (FY{BASE_FY} → FY{CURRENT_FY})",
        loc="left", color=INK, pad=28, fontsize=14.5,
    )
    ax.text(
        0.0, 1.025,
        f"Millions of JPY  ·  Sequential Laspeyres (FX-first)  ·  "
        f"FX FY{BASE_FY}: ¥{comp['fx_base']:.1f}/USD  →  "
        f"FY{CURRENT_FY}: ¥{comp['fx_curr']:.1f}/USD",
        transform=ax.transAxes, fontsize=9.5, color=INK_SOFT, style="italic",
    )

    ax.set_ylabel("Millions of JPY")
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, max(cumul) * 1.13)
    ax.set_xlim(-0.6, 4.6)

    add_footer(
        fig,
        "Source: Toei Animation Keisu Shiryo  ·  FX: yfinance JPY=X (fiscal-year average)  ·  "
        "Methodology: see METHODOLOGY.md  ·  imDataa / P4.1",
    )

    plt.tight_layout(rect=(0, 0.03, 1, 1))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_FILE, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {OUTPUT_FILE}")


if __name__ == "__main__":
    comp = compute_decomposition()
    print(f"\nDecomposition FY{BASE_FY} → FY{CURRENT_FY}:")
    print(f"  Base FY{BASE_FY}    : {comp['rev_base']:>9,.0f} M JPY")
    print(f"  FX Effect       : {comp['fx_effect']:>+9,.0f} M JPY")
    print(f"  Volume Top 2    : {comp['vol_top2']:>+9,.0f} M JPY")
    print(f"  Volume Others   : {comp['vol_others']:>+9,.0f} M JPY")
    print(f"  FY{CURRENT_FY} Total   : {comp['rev_curr']:>9,.0f} M JPY")
    print(f"  ✓ Closure assertion passed\n")
    plot(comp)
