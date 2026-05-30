"""
02_toei_pdf_parser.py
──────────────────
P4.1 — Toei Animation deep dive | imDataa
Parses Toei IR "Data Sheets" PDFs and outputs structured CSVs.

Sources:
  Toei IR PDFs (Q4 schedule / annual data sheets) in the current directory,
  ./pdfs/, or ./data/raw/pdfs/. Covers FY2012–FY2025 (each PDF covers 5 FY).

Outputs:
  toei_pnl.csv          ← Net Sales, COGS, Op Income, Ord Income, Net Income
  toei_segments.csv     ← Film / Licensing / Sales of Goods / Others + sub-segments
  toei_geography.csv    ← Domestic / Overseas + US/LatAm/Europe/Asia
  toei_profitability.csv ← Op margin, ROA, ROE, turnover
  toei_balance_sheet.csv ← Main BS items
  toei_efficiency.csv   ← Per-employee, D&A, cash flows, SG&A ratio
  toei_titles.csv       ← Top 4 titles by segment (DL/OF/OL)

When an FY appears in multiple PDFs (overlap), we keep the value
from the most recent PDF (potentially revised figures).

Usage: py -3.12 02_toei_pdf_parser.py
"""

import os
import re
import glob
import pandas as pd
import pdfplumber

# ── Configuration ────────────────────────────────────────────────────────────

# Possible directories for PDFs
PDF_DIRS = ["./data/raw/pdfs", "./pdfs", "./"]  # order matters for overlap resolution

# Label mapping → (section, field, sub-level)
# The sub-level helps disambiguate a total from a sub-segment sharing 
# the same English label (e.g., "Operating Income" total vs. segment).
FIELD_MAP = {
    # P&L (page 1 + page 9)
    "売上高／Net Sales":                                          ("pnl", "net_sales"),
    "売上原価／Cost of Sales":                                     ("pnl", "cogs"),
    "売上総利益／Gross Profit":                                    ("pnl", "gross_profit"),
    "販売費及び一般管理費／Selling, General and Administrative Expenses": ("pnl", "sga"),
    "経常利益／Ordinary Income":                                   ("pnl", "ordinary_income"),
    "当期純利益／Net Income":                                       ("pnl", "net_income"),
    "１株当たり当期純利益（円）／Net Income per Share（¥）":          ("pnl", "eps_jpy"),
    "営業外収益／Non-operating Income":                            ("pnl", "non_op_income"),
    "営業外費用／Non-operating Expenses":                          ("pnl", "non_op_expense"),

    # Main segments (page 1)
    "映像製作・販売事業／Film":           ("segments", "film_rev"),
    "版権事業／Licensing":                ("segments", "licensing_rev"),
    "商品販売事業／Sales of Goods":        ("segments", "goods_rev"),
    "その他事業／Others":                  ("segments", "other_rev"),
    "売上原価率（%）／Cost of Sales to Net Sales(%)":      ("segments", "cogs_ratio_pct"),
    "売上総利益率（%）／Gross Profit to Net Sales（%）":   ("segments", "gross_margin_pct"),

    # Film sub-segments (page 2)
    "劇場アニメ／Movies":               ("segments_film", "movies"),
    "テレビアニメ／TVs":                ("segments_film", "tvs"),
    "コンテンツ事業／Contents":          ("segments_film", "contents"),
    "コンテンツ事業／DVDs":              ("segments_film", "contents"),  # old label
    "海外映像／Overseas Film":           ("segments_film", "overseas_film"),
    "その他／Others":                    ("segments_film", "film_others"),

    # Licensing sub-segments (page 2)
    "国内版権／Domestic Licensing":      ("segments_lic", "domestic_licensing"),
    "海外版権／Overseas Licensing":      ("segments_lic", "overseas_licensing"),

    # Geography (page 3)
    "国内事業／Domestic":                ("geo", "domestic"),
    "海外事業／Overseas":                ("geo", "overseas"),
    "北米地域／U.S.":                    ("geo", "us"),
    "中南米地域／Latin America":         ("geo", "latam"),
    "欧州地域／Europe":                  ("geo", "europe"),
    "アジア地域／Asia":                  ("geo", "asia"),

    # Profitability (page 5)
    "売上高営業利益率／Operating Income to Net Sales":      ("prof", "op_margin_pct"),
    "売上高経常利益率／Ordinary Income to Net Sales":       ("prof", "ord_margin_pct"),
    "売上高当期純利益率／Net Income to Net Sales":          ("prof", "ni_margin_pct"),
    "使用総資産経常利益率／Ordinary Income to Total Assets": ("prof", "roa_ord_pct"),
    "使用総資産当期純利益率／Net Income to Total Assets":   ("prof", "roa_ni_pct"),
    "総資産回転率（回）／Total Assets Turnover（Times)":    ("prof", "asset_turnover"),
    "自己資本当期純利益率／Return on Equity":               ("prof", "roe_pct"),

    # Stability (page 6)
    "流動比率／Current Ratio":                              ("stab", "current_ratio"),
    "当座比率／Quick Ratio":                                ("stab", "quick_ratio"),
    "固定比率／Fixed Ratio":                                ("stab", "fixed_ratio"),
    "固定長期適合率／Fixed Assets-capitalization":          ("stab", "fixed_lt_ratio"),
    "純資産（百万円）／Net Assets（¥ Million）":            ("stab", "net_assets_mjpy"),
    "１株当たり純資産（円）／Net Assets per Share（¥）":    ("stab", "bvps_jpy"),
    "自己資本比率／Shareholders' Equity Ratio":             ("stab", "equity_ratio_pct"),
    "自己資本比率／Shareholders’ Equity Ratio":             ("stab", "equity_ratio_pct"),  # apostrophe variant

    # Efficiency (page 7)
    "１人当たり売上高／Net Sales per Employee":             ("eff", "rev_per_employee"),
    "期末従業員数（名）／Number of Employees at Year-end":  ("eff", "n_employees"),
    "１人当たり経常利益／Ordinary Income per Employee":      ("eff", "ord_per_employee"),
    "１人当たり当期純利益／Net Income per Employee":         ("eff", "ni_per_employee"),
    "減価償却費／Depreciation and Amortization":             ("eff", "da_thousand_jpy"),
    "キャッシュ･フロー／Cash Flows":                         ("eff", "cash_flows_thousand_jpy"),
    "売上高販管費率（%）／SG&A Expenses to Net Sales （%）":  ("eff", "sga_ratio_pct"),

    # Main BS items (page 8)
    "流動資産／Current Assets":                          ("bs", "current_assets"),
    "現金及び預金／Cash and Time Deposits":               ("bs", "cash"),
    "固定資産／Fixed Assets":                            ("bs", "fixed_assets"),
    "投資有価証券／Investment Securities":                ("bs", "investment_securities"),
    "長期預金／Long-term Deposits":                       ("bs", "lt_deposits"),
    "資産合計／Total Assets":                            ("bs", "total_assets"),
    "流動負債／Current Liabilities":                     ("bs", "current_liabilities"),
    "固定負債／Fixed Liabilities":                       ("bs", "fixed_liabilities"),
    "負債合計／Total Liabilities":                       ("bs", "total_liabilities"),
    "純資産合計／Total Net Assets":                      ("bs", "total_net_assets"),
    "利益剰余金／Retained Earnings":                     ("bs", "retained_earnings"),

    # Dividends (page 9)
    "１株当たり配当金／Dividends per Share":              ("div", "dps_jpy"),
    "配当性向（%） ／Payout Ratio (%)":                   ("div", "payout_ratio_pct"),
    "配当性向（%）／Payout Ratio (%)":                    ("div", "payout_ratio_pct"),
    "純資産配当率（%）／Dividend on Equity Ratio (%)":     ("div", "doe_pct"),
}

# Operating Income lines to disambiguate: 1st occurrence (page 1) is
# the consolidated total; subsequent ones (page 2) are by segment.
OP_INCOME_LABEL = "営業利益／Operating Income"


# ── Utilities ──────────────────────────────────────────────────────────────

def find_pdfs() -> list[str]:
    """Finds Toei PDFs in known directories."""
    pdfs = []
    for d in PDF_DIRS:
        if os.path.exists(d):
            pdfs.extend(glob.glob(os.path.join(d, "*.pdf")))
    # Filter to keep only Toei PDFs (by content, to be verified later)
    return sorted(set(pdfs))


def parse_number(s: str) -> float | None:
    """Converts '12,345' / '△ 1,234' / '12.5' / '-' to float."""
    if not isinstance(s, str):
        return None
    s = s.strip().replace(",", "").replace("△", "-").replace(" ", "")
    if s in ("", "-", "—", "N/A"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def extract_fy_columns(text: str) -> list[int] | None:
    """
    Finds the row containing fiscal year headers:
    e.g., '決算期／Fiscal Year Ended 2021/3 2022/3 2023/3 2024/3 2025/3 増減%'
    Returns [2021, 2022, 2023, 2024, 2025] or None if not found.
    """
    for line in text.split("\n"):
        if "Fiscal Year Ended" in line or "決算期" in line:
            years = re.findall(r"(\d{4})/3", line)
            if len(years) >= 4:
                return [int(y) for y in years]
    return None


# Regex for financial numbers: △? + digits + commas + decimals
# Ex: '12,345', '△ 1,234', '12.5', '△12.5', '-123'
NUM_RE = re.compile(r"△\s*\d[\d,]*(?:\.\d+)?|-?\d[\d,]*(?:\.\d+)?")


def parse_values_after_label(line: str, label: str, n_years: int) -> list[float | None] | None:
    """
    Finds `label` in `line` and extracts the first n_years numbers that follow.
    More robust than naive tokenizer — handles '△ 0.2', commas, decimals.
    """
    idx = line.find(label)
    if idx == -1:
        return None

    rest = line[idx + len(label):]
    matches = NUM_RE.findall(rest)

    values = [parse_number(m) for m in matches]
    if len(values) < n_years - 1:  # tolerance: 1 missing value OK
        return None

    # Pad if necessary
    while len(values) < n_years:
        values.append(None)

    return values[:n_years]


# ── PDF Parsing ─────────────────────────────────────────────────────────

def parse_pdf(pdf_path: str) -> dict:
    """
    Parses a Toei PDF and returns a dict {(section, field, fy): value}.
    """
    with pdfplumber.open(pdf_path) as pdf:
        all_text = "\n\n".join(page.extract_text() or "" for page in pdf.pages)

    # Detect FYs covered by this PDF
    fy_cols = extract_fy_columns(all_text)
    if not fy_cols:
        print(f"  [WARN] {os.path.basename(pdf_path)} : FYs not detected, skipping")
        return {}

    n_years = len(fy_cols)
    data = {}
    op_income_count = 0  # to disambiguate Operating Income (total vs segments)

    for line in all_text.split("\n"):
        line = line.strip()
        if not line:
            continue

        # Test each known label
        for label, (section, field) in FIELD_MAP.items():
            if label not in line:
                continue

            # Special case: Operating Income — 1st occurrence = consolidated total,
            # subsequent ones = by segment. Here we do not map segments explicitly
            # (ignored to keep it simple).
            if label == OP_INCOME_LABEL:
                op_income_count += 1
                if op_income_count > 1:
                    continue  # ignore sub-segments
                section, field = ("pnl", "operating_income")

            parsed = parse_values_after_label(line, label, n_years)
            if parsed is None:
                continue

            for fy, val in zip(fy_cols, parsed):
                data[(section, field, fy)] = val
            break  # only one label per line

    return data


# ── CSV Assembly ───────────────────────────────────────────────────────

def build_dataframes(all_data: dict) -> dict[str, pd.DataFrame]:
    """
    Converts the global dict {(section, field, fy): val} into DataFrames by section.
    """
    # Group by section
    by_section = {}
    for (section, field, fy), val in all_data.items():
        by_section.setdefault(section, {}).setdefault(fy, {})[field] = val

    dfs = {}
    for section, fy_data in by_section.items():
        df = pd.DataFrame.from_dict(fy_data, orient="index")
        df.index.name = "Fiscal_Year"
        df = df.sort_index()
        dfs[section] = df

    return dfs


# ── Main entry point ────────────────────────────────────────────────────────

def main():
    print("\n=== TOEI ANIMATION — PDF IR Parser ===\n")

    pdfs = find_pdfs()
    if not pdfs:
        print("[ERROR] No PDFs found in configured directories.")
        print(f"  Searched in: {PDF_DIRS}")
        return

    print(f"PDFs found: {len(pdfs)}")
    for p in pdfs:
        print(f"  · {os.path.basename(p)}")

    # Combine data: if overlap, the most recent PDF (modification date or
    # alphabetical) overwrites older ones (revised figures).
    all_data = {}
    for pdf_path in pdfs:
        print(f"\nParsing {os.path.basename(pdf_path)}...")
        data = parse_pdf(pdf_path)
        print(f"  → {len(data)} fields extracted")
        all_data.update(data)  # newest overwrites

    # Build DataFrames
    dfs = build_dataframes(all_data)

    # Save to CSVs
    print("\n── Saving CSVs ─────────────────────────────────────────────")
    section_to_filename = {
        "pnl":           "data/toei_pnl.csv",
        "segments":      "data/toei_segments_main.csv",
        "segments_film": "data/toei_segments_film.csv",
        "segments_lic":  "data/toei_segments_licensing.csv",
        "geo":           "data/toei_geography.csv",
        "prof":          "data/toei_profitability.csv",
        "stab":          "data/toei_stability.csv",
        "eff":           "data/toei_efficiency.csv",
        "bs":            "data/toei_balance_sheet.csv",
        "div":           "data/toei_dividends.csv",
    }

    for section, df in dfs.items():
        filename = section_to_filename.get(section, f"toei_{section}.csv")
        df.to_csv(filename)
        print(f"  ✓ {filename}  ({len(df)} FY × {len(df.columns)} cols)")

    # Previews
    print("\n── P&L Preview ──────────────────────────────────────────────")
    if "pnl" in dfs:
        cols_show = [c for c in ["net_sales", "operating_income", "net_income"] if c in dfs["pnl"].columns]
        print(dfs["pnl"][cols_show].to_string())

    print("\n── Geography Preview ───────────────────────────────────────")
    if "geo" in dfs:
        cols_show = [c for c in ["domestic", "overseas", "us", "asia"] if c in dfs["geo"].columns]
        print(dfs["geo"][cols_show].to_string())

    print("\n── Licensing Preview (Domestic vs Overseas) ────────────────")
    if "segments_lic" in dfs:
        print(dfs["segments_lic"].to_string())


if __name__ == "__main__":
    main()