"""
test_waterfall_closure.py
─────────────────────────
Validates that the Laspeyres sequential decomposition of overseas licensing
revenue closes exactly: Base + FX + Volume_Top2 + Volume_Others == FY2025.

This test must pass before any chart can be considered analytically valid.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "src" / "charts"))

import os
os.chdir(REPO_ROOT)

from chart_waterfall import compute_decomposition, BASE_FY, CURRENT_FY


CLOSURE_TOLERANCE = 1e-6


def test_decomposition_closes():
    """Sum of components must equal terminal revenue within 1e-6."""
    comp = compute_decomposition()
    components_sum = (
        comp["rev_base"]
        + comp["fx_effect"]
        + comp["vol_top2"]
        + comp["vol_others"]
    )
    error = abs(components_sum - comp["rev_curr"])
    assert error < CLOSURE_TOLERANCE, (
        f"Closure failed: components sum to {components_sum:,.6f}, "
        f"expected {comp['rev_curr']:,.6f} (error = {error:.6e})"
    )


def test_fx_effect_is_positive():
    """FY2025 yen was materially weaker than FY2021 → FX effect must be positive."""
    comp = compute_decomposition()
    assert comp["fx_effect"] > 0, (
        f"FX effect should be positive (yen weakened), got {comp['fx_effect']:,.0f}"
    )


def test_fx_effect_share_is_dominant():
    """FX effect should be the largest single contributor to FY2021→FY2025 growth."""
    comp = compute_decomposition()
    total_growth = comp["rev_curr"] - comp["rev_base"]
    fx_share = comp["fx_effect"] / total_growth
    top2_share = comp["vol_top2"] / total_growth
    others_share = comp["vol_others"] / total_growth

    assert fx_share > top2_share, (
        f"FX share ({fx_share:.1%}) should exceed Top 2 volume share ({top2_share:.1%}) "
        "— this is the central thesis of the analysis."
    )
    assert fx_share > others_share, (
        f"FX share ({fx_share:.1%}) should exceed Others volume share ({others_share:.1%})"
    )


def test_base_and_current_fy_match_data():
    """Sanity: base and current FY values should match the raw CSV."""
    import pandas as pd
    titles = pd.read_csv(REPO_ROOT / "data/raw/toei_overseas_licensing_titles.csv").set_index("Fiscal_Year")
    comp = compute_decomposition()
    assert comp["rev_base"] == titles.loc[BASE_FY, "total_overseas_licensing"]
    assert comp["rev_curr"] == titles.loc[CURRENT_FY, "total_overseas_licensing"]
