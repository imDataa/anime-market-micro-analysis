# Toei Animation — Overseas Licensing Analysis (FY2012–FY2025)

> **TL;DR — 55% of Toei Animation's overseas licensing growth between FY2021 and FY2025 is monetary illusion, not value creation. Of the real organic growth, 84% comes from just two franchises: Dragon Ball and One Piece.**

An FX-neutralised, CPI-deflated decomposition of Toei Animation's overseas licensing revenue, sourced directly from the company's official Keisu Shiryo (計数資料) quarterly data sheets. This case study extends the macro analysis of the Japanese animation industry published in [`anime-market-macro-analysis`](https://github.com/imDataa/anime-market-macro-analysis) by applying the same monetary-illusion framework at the firm level.

---

## Headline Findings

**1. The monetary illusion is real and material.** In nominal yen, Toei's overseas licensing grew 6.7× from FY2016 to FY2025 (index 100 → 674). In real USD (CPI-U deflated, fiscal-aligned), it grew 4.0× (index 100 → 405). The 269-point gap by FY2025 is pure FX tailwind from yen depreciation.

![Monetary Illusion](output/01_monetary_illusion.png)

**2. Catalogue concentration is structurally high.** Dragon Ball + One Piece represented 71% of overseas licensing in FY2025 — peaking at 79% in FY2020. The rest of the catalogue (Pretty Cure, Saint Seiya, Digimon, Slam Dunk and ~30 other titles) has never exceeded 41% of FX-neutral revenue over the decade.

![Concentration Risk](output/02_concentration_risk.png)

**3. Diversification has not worked.** Of the +¥17.4B growth between FY2021 and FY2025, only +¥1.2B (7%) came from titles outside the Top 2. Weak yen contributed +¥9.6B (55%); the Top 2 contributed +¥6.5B (38%). The diversified catalogue is statistically a rounding error in the growth story.

![Waterfall Decomposition](output/03_waterfall_FY2021_FY2025.png)

**4. Real-terms contraction in FY2024.** The real USD index fell to 308 in FY2024 (vs. its FY2022 peak of 376), reflecting both a soft year for Top 2 IP and US CPI rebasing. FY2025 rebounded to 405 — a recovery, not a sustained acceleration.

---

## Reproduce

```bash
git clone https://github.com/imDataa/toei-licensing-analysis
cd toei-licensing-analysis
pip install -r requirements.txt

# Run the full pipeline end-to-end
python run_all.py
```

Or step by step, all commands from the repository root:

```bash
# 1. Download FX rates from Yahoo Finance (writes data/raw/usdjpy_fiscal_toei.csv)
python src/01_toei_fx_calculator.py

# 2. Parse Keisu Shiryo PDFs into structured CSVs (requires PDFs in data/raw/pdfs/)
python src/02_toei_pdf_parser.py

# 3. Build the master FX-converted, CPI-deflated dataset (writes data/processed/)
python src/03_toei_pipeline.py

# 4. Regenerate the three charts (writes output/)
python src/charts/chart_illusion.py
python src/charts/chart_concentration.py
python src/charts/chart_waterfall.py

# 5. Validate waterfall closure
pytest tests/
```

The raw extracted CSVs are committed under `data/raw/`, so steps 1–3 can be skipped if you only want to regenerate the charts from existing data.

---

## Repository Structure

```
toei-licensing-analysis/
├── README.md                 — this file
├── METHODOLOGY.md            — full methodological notes (FX, CPI, Laspeyres)
├── LICENSE                   — MIT
├── requirements.txt          — Python dependencies
├── run_all.py                — orchestration script (cross-platform)
│
├── data/
│   ├── raw/                  — inputs: extracted CSVs + Yahoo FX
│   │   ├── toei_pnl.csv
│   │   ├── toei_segments_main.csv
│   │   ├── toei_segments_licensing.csv
│   │   ├── toei_segments_film.csv
│   │   ├── toei_geography.csv
│   │   ├── toei_overseas_licensing_titles.csv   ← the analytical core
│   │   ├── toei_profitability.csv
│   │   ├── toei_stability.csv
│   │   ├── toei_balance_sheet.csv
│   │   ├── toei_efficiency.csv
│   │   ├── toei_dividends.csv
│   │   ├── usdjpy_fiscal_toei.csv               ← from yfinance
│   │   └── toei_reports
│   └── processed/            — pipeline outputs
│       ├── toei_master.csv                       ← all series joined + USD nominal/real
│       ├── toei_segments_fx.csv                  ← segment-level FX-impact decomposition
│       ├── toei_geography_fx.csv                 ← geography-level FX-impact decomposition
│       └── toei_titles_fx.csv                    ← title-level FX-impact decomposition
│
├── src/
│   ├── 01_toei_fx_calculator.py  — Yahoo Finance JPY=X, fiscal-year averaging
│   ├── 02_toei_pdf_parser.py     — Keisu Shiryo PDF → CSV extraction
│   ├── 03_toei_pipeline.py       — master dataset construction (FX + CPI)
│   └── charts/
│       ├── _style.py             — shared editorial palette / typography
│       ├── chart_illusion.py     — Chart 1: nominal vs. real growth
│       ├── chart_concentration.py — Chart 2: Top 2 vs. catalogue
│       └── chart_waterfall.py    — Chart 3: FY2021→FY2025 decomposition
│
├── output/                   — generated PNG charts
│   ├── 01_monetary_illusion.png
│   ├── 02_concentration_risk.png
│   └── 03_waterfall_FY2021_FY2025.png
│
└── tests/
    └── test_waterfall_closure.py — asserts decomposition closes to 1e-6
```

---

## Data Sources

| Source | Coverage | Notes |
|---|---|---|
| Toei Animation Keisu Shiryo (計数資料) | FY2012–FY2025 | Q4 official data sheets, pages 4–5. Top 4 overseas licensing titles broken out at million-yen precision. Not estimation. |
| Yahoo Finance `JPY=X` | FY2016–FY2025 | Daily close, averaged over fiscal year (apr–mar). |
| BLS CPI-U All Items | 2012–2026 | Fiscal-aligned monthly averaging. Used as US inflation deflator. |

See [METHODOLOGY.md](METHODOLOGY.md) for the FX isolation formula, Laspeyres decomposition ordering, and DBZ/OP allocation rules.

---

## Author

**Théodore Laurent** ([@imDataa](https://github.com/imDataa)) — 2026

This case study is part of a broader project tracking the structural economics of the Japanese animation industry.

## License

MIT — see [LICENSE](LICENSE).

## Citation

If you use this data or methodology, please cite as:

> Laurent, T. (2026). *Toei Animation — Overseas Licensing Analysis (FY2012–FY2025): An FX-Neutralised Decomposition.* GitHub repository, imDataa/toei-licensing-analysis.
