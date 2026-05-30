"""
03_toei_pipeline.py
────────────────
P4.1 — Toei Animation deep dive | imDataa
FX-neutralized analysis pipeline integrating all data sources.
"""

import os
import sys
import pandas as pd
import numpy as np

# ── Configuration ────────────────────────────────────────────────────────────

INPUTS = {
    "pnl":         "data/raw/toei_pnl.csv",
    "segments":    "data/raw/toei_segments_main.csv",
    "lic":         "data/raw/toei_segments_licensing.csv",
    "film":        "data/raw/toei_segments_film.csv",
    "geo":         "data/raw/toei_geography.csv",
    "prof":        "data/raw/toei_profitability.csv",
    "stab":        "data/raw/toei_stability.csv",
    "bs":          "data/raw/toei_balance_sheet.csv",
    "titles":      "data/raw/toei_overseas_licensing_titles.csv",
    "fx":          "data/raw/usdjpy_fiscal_toei.csv",
}

BASE_YEAR_REAL = 2016

CPI_US = {
    2012: 80.0, 2013: 81.1, 2014: 82.5, 2015: 82.6, 2016: 83.7,
    2017: 85.5, 2018: 87.5, 2019: 89.1, 2020: 90.2, 2021: 94.4,
    2022: 101.9, 2023: 106.0, 2024: 109.2, 2025: 112.1, 2026: 114.6,
}
CPI_BASE = CPI_US[BASE_YEAR_REAL]

# ── Loading ───────────────────────────────────────────────────────────────

def load_csv(key: str) -> pd.DataFrame:
    path = INPUTS[key]
    if not os.path.exists(path):
        print(f"  [WARN] {path} not found — ignored.")
        return pd.DataFrame()
    df = pd.read_csv(path)
    if "Fiscal_Year" in df.columns:
        df = df.set_index("Fiscal_Year")
    return df

def load_all_sources() -> dict[str, pd.DataFrame]:
    print("1. Loading sources...")
    dfs = {}
    for key in INPUTS:
        df = load_csv(key)
        if not df.empty:
            dfs[key] = df
            print(f"  ✓ {key:10s} : {len(df)} FY × {len(df.columns)} cols")
        else:
            print(f"  ✗ {key:10s} : missing")
    return dfs

# ── Building the master dataset ───────────────────────────────────────────

def build_master(dfs: dict) -> pd.DataFrame:
    print("\n2. Building master dataset...")
    prefix_map = {
        "pnl": "", "segments": "seg_", "lic": "lic_", "film": "film_",
        "geo": "geo_", "prof": "prof_", "stab": "stab_", "bs": "bs_",
        "titles": "ol_"
    }

    master = None
    for key, df in dfs.items():
        if key == "fx":
            continue
        prefix = prefix_map.get(key, f"{key}_")
        df_pref = df.add_prefix(prefix) if prefix else df
        if master is None:
            master = df_pref.copy()
        else:
            master = master.join(df_pref, how="outer")

    if "fx" in dfs and not dfs["fx"].empty:
        master = master.join(dfs["fx"][["usdjpy_fy_avg"]], how="left")

    master.index.name = "Fiscal_Year"
    master = master.sort_index()
    print(f"  → Master : {len(master)} FY × {len(master.columns)} cols")
    return master

# ── FX Conversion ────────────────────────────────────────────────────────

NON_CONVERTIBLE_PATTERNS = [
    "ratio", "margin", "pct", "_pct", "share", "eps", "bvps", "turnover",
    "n_employees", "shares",
]

def is_convertible(col: str) -> bool:
    col_lower = col.lower()
    for pat in NON_CONVERTIBLE_PATTERNS:
        if pat in col_lower:
            return False
    return True

def add_usd_columns(master: pd.DataFrame) -> pd.DataFrame:
    print("\n3. JPY → nominal & real USD conversion...")

    if "usdjpy_fy_avg" not in master.columns:
        print("  [ERROR] No FX rate — aborting.")
        return master

    master["usdjpy_fy_avg"] = master["usdjpy_fy_avg"].interpolate(method="index")
    master["cpi_us"] = master.index.map(CPI_US)
    master["cpi_deflator"] = CPI_BASE / master["cpi_us"]

    cols_converted = 0
    new_cols = {}
    original_columns = list(master.columns)
    
    for col in original_columns:
        if not is_convertible(col): continue
        if col in ["usdjpy_fy_avg", "cpi_us", "cpi_deflator"]: continue

        usd_nominal = (master[col] / master["usdjpy_fy_avg"]).round(2)
        usd_real    = (usd_nominal * master["cpi_deflator"]).round(2)
        
        new_cols[f"{col}_usd"]      = usd_nominal
        new_cols[f"{col}_usd_real"] = usd_real
        cols_converted += 1

    if new_cols:
        master = pd.concat([master, pd.DataFrame(new_cols, index=master.index)], axis=1)

    print(f"  → {cols_converted} columns converted to nominal + real USD")
    return master

# ── FX Impact Analysis ──────────────────────────────────────────────────────

def compute_fx_impact(master: pd.DataFrame, target_cols: list[str]) -> pd.DataFrame:
    rows = []
    for col in target_cols:
        if col not in master.columns:
            continue
        usd_col = f"{col}_usd"
        if usd_col not in master.columns:
            continue

        for fy in master.index:
            try:
                if pd.isna(master.at[fy, col]) or pd.isna(master.at[fy, usd_col]):
                    continue
                prev_fy = fy - 1
                if prev_fy not in master.index:
                    continue
                
                val_jpy = float(master.at[fy, col])
                prev_jpy = float(master.at[prev_fy, col])
                val_usd = float(master.at[fy, usd_col])
                prev_usd = float(master.at[prev_fy, usd_col])

                if pd.isna(prev_jpy) or prev_jpy == 0 or pd.isna(prev_usd) or prev_usd == 0:
                    continue

                g_jpy = (val_jpy / prev_jpy - 1) * 100
                g_usd = (val_usd / prev_usd - 1) * 100

                rows.append({
                    "Fiscal_Year": fy,
                    "metric": col,
                    "value_jpy_m": round(val_jpy, 2),
                    "value_usd_m": round(val_usd, 2),
                    "growth_jpy_pct": round(g_jpy, 2),
                    "growth_usd_pct": round(g_usd, 2),
                    "fx_tailwind_pct": round(g_jpy - g_usd, 2),
                })
            except Exception:
                continue

    return pd.DataFrame(rows)

def compute_segment_fx_impact(master: pd.DataFrame) -> pd.DataFrame:
    targets = [
        "net_sales", "seg_film_rev", "seg_licensing_rev",
        "lic_domestic_licensing", "lic_overseas_licensing",
        "film_overseas_film", "film_movies", "film_tvs",
    ]
    return compute_fx_impact(master, targets)

def compute_geography_fx_impact(master: pd.DataFrame) -> pd.DataFrame:
    targets = ["geo_domestic", "geo_overseas", "geo_us", "geo_latam", "geo_europe", "geo_asia"]
    return compute_fx_impact(master, targets)

def compute_titles_fx_impact(master: pd.DataFrame) -> pd.DataFrame:
    targets = [
        "ol_total_overseas_licensing", "ol_dbz_overseas", "ol_op_overseas",
        "ol_top_2_overseas", "ol_others_overseas"
    ]
    return compute_fx_impact(master, targets)

# ── Summary ───────────────────────────────────────────────────────

def print_summary(master: pd.DataFrame) -> None:
    print("\n══════════════════════════════════════════════════════════════════")
    print("  TOEI ANIMATION — Analytical Summary (FY2012–FY2025)")
    print("══════════════════════════════════════════════════════════════════")

    def cagr(start_val, end_val, n_years):
        if pd.isna(start_val) or pd.isna(end_val) or start_val <= 0: return None
        return ((end_val / start_val) ** (1 / n_years) - 1) * 100

    def show_line(label, col_jpy, col_usd_real):
        if col_jpy not in master.columns: return
        series_jpy = master[col_jpy].dropna()
        if series_jpy.empty: return
        fy_first = series_jpy.index.min()
        fy_last  = series_jpy.index.max()

        s_jpy_start = master.at[fy_first, col_jpy]
        s_jpy_end   = master.at[fy_last, col_jpy]
        s_usd_start = master.at[fy_first, col_usd_real] if col_usd_real in master.columns else None
        s_usd_end   = master.at[fy_last, col_usd_real]   if col_usd_real in master.columns else None

        n = fy_last - fy_first
        cagr_jpy = cagr(s_jpy_start, s_jpy_end, n) if n > 0 else None
        cagr_usd = cagr(s_usd_start, s_usd_end, n) if n > 0 else None

        print(f"\n  {label}")
        print(f"    FY{fy_first}  : {s_jpy_start:>12,.0f} M JPY  /  {s_usd_start:>8,.1f} M real USD (base FY{BASE_YEAR_REAL})")
        print(f"    FY{fy_last}  : {s_jpy_end:>12,.0f} M JPY  /  {s_usd_end:>8,.1f} M real USD")
        if cagr_jpy is not None and cagr_usd is not None:
            print(f"    CAGR  : {cagr_jpy:>5.1f}% nominal JPY  /  {cagr_usd:>5.1f}% real USD")

    show_line("Net Sales (consolidated)",   "net_sales",           "net_sales_usd_real")
    show_line("Overseas total",           "geo_overseas",        "geo_overseas_usd_real")
    show_line("Overseas Licensing",       "lic_overseas_licensing", "lic_overseas_licensing_usd_real")
    show_line("Dragon Ball overseas",     "ol_dbz_overseas",     "ol_dbz_overseas_usd_real")
    show_line("One Piece overseas",       "ol_op_overseas",      "ol_op_overseas_usd_real")

# ── Main ───────────────────────────────────────────────────────

def main():
    print("\n=== TOEI ANIMATION — FX Analysis Pipeline ===\n")

    dfs = load_all_sources()
    if "pnl" not in dfs:
        print("\n[ERROR] No P&L data — run 02_toei_pdf_parser.py first")
        sys.exit(1)

    master = build_master(dfs)
    master = add_usd_columns(master)

    os.makedirs("data/processed", exist_ok=True)
    master.to_csv("data/processed/toei_master.csv")
    print(f"\n✓ data/processed/toei_master.csv ({len(master)} FY × {len(master.columns)} cols)")

    print("\n4. Calculating FX impacts...")
    df_fx_seg = compute_segment_fx_impact(master)
    df_fx_geo = compute_geography_fx_impact(master)
    df_fx_titles = compute_titles_fx_impact(master)

    if not df_fx_seg.empty: df_fx_seg.to_csv("data/processed/toei_segments_fx.csv", index=False)
    if not df_fx_geo.empty: df_fx_geo.to_csv("data/processed/toei_geography_fx.csv", index=False)
    if not df_fx_titles.empty: df_fx_titles.to_csv("data/processed/toei_titles_fx.csv", index=False)

    print(f"  ✓ data/processed/toei_segments_fx.csv  ({len(df_fx_seg)} rows)")
    print(f"  ✓ data/processed/toei_geography_fx.csv ({len(df_fx_geo)} rows)")
    print(f"  ✓ data/processed/toei_titles_fx.csv    ({len(df_fx_titles)} rows)")

    print_summary(master)

if __name__ == "__main__":
    main()