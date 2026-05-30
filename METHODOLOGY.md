# Methodology

This document specifies every methodological choice made in the analysis. It is designed to be auditable: any critique should be addressable by reference to a specific section here.

---

## 1. Source Data

### Toei Animation financial data

All Toei-specific financial data is sourced from the official **Keisu Shiryo** (計数資料 — "Data Sheets") published by Toei Animation at the end of each fiscal year (Q4). The Keisu Shiryo are published alongside the Q4 Kessan Tanshin (決算短信) on Toei's IR website but contain more granular breakdowns than either the Kessan Tanshin (too aggregated) or the Yuho (有価証券報告書, too late in the calendar and structurally different).

- **Top 4 overseas licensing titles** are systematically broken out on **page 4 or 5** of each Keisu Shiryo, under the heading **「海外版権 売上上位4作品」** ("Overseas Licensing — Top 4 Titles").
- Values are reported in millions of yen, with no estimation involved. Toei Animation is a **pure-player** in the animation industry, which means its segment reporting is unusually clean compared to conglomerates such as Kadokawa or Bandai Namco.

The Top 4 typically consists of:
1. Dragon Ball (the franchise as a whole)
2. One Piece
3. Pretty Cure (precure)
4. A rotating fourth slot: Saint Seiya / Digimon / Slam Dunk depending on the fiscal year.

The "Others" residual used in `chart_concentration.py` and `chart_waterfall.py` is computed as `total_overseas_licensing − (DBZ + One Piece)`, i.e. it includes Pretty Cure + the rotating slot + the long tail of ~30 minor titles. The Top 2 specifically refers to DBZ + One Piece, which together represent 65–79% of overseas licensing in every fiscal year covered.

### FX data

USD/JPY rates are downloaded from **Yahoo Finance** (`JPY=X` ticker) via `yfinance`. Daily close prices are aggregated to the **Toei fiscal year** (1 April year N−1 → 31 March year N) using a simple arithmetic mean of daily closes within that window.

The fiscal-year aggregation function is in `src/01_toei_fx_calculator.py`:

```python
def get_jp_fiscal_year(date):
    return date.year + 1 if date.month >= 4 else date.year
```

A daily close from, say, 15 March 2025 is assigned to FY2024 (the fiscal year that ends on 31 March 2025). A daily close from 5 April 2025 is assigned to FY2026.

### Inflation deflator

US inflation is measured using the **BLS CPI-U All Items** index, indexed to make FY2016 = 83.7 (BLS internal index scale). The CPI values per fiscal year are stored as a constant dictionary in `src/03_toei_pipeline.py` and reflect the **fiscal-year-aligned arithmetic mean** of monthly CPI-U values (April N−1 to March N), not calendar-year values.

The base year is **FY2016**. This choice is deliberate:
- FY2016 marks the start of the modern post-Production Committee restructuring cycle in the Japanese animation industry.
- It aligns with the first fiscal year for which the Top 4 overseas licensing breakdown is available in a consistent format.
- It pre-dates the yen depreciation cycle (FY2022 onwards), so the base year is "neutral" with respect to FX noise.

---

## 2. FX Isolation (used in `chart_waterfall.py`)

The waterfall decomposition isolates the FX effect using the following formula:

For any revenue line in JPY:

$$\text{Volume}_{constant\_FX} = \text{JPY}_{current\_FY} \times \frac{\text{Rate}_{base\_FY}}{\text{Rate}_{current\_FY}}$$

Where `Rate` is the fiscal-year average USD/JPY (yen per dollar). When the yen weakens (rate goes up), the ratio `Rate_base / Rate_current` < 1, and the constant-FX volume is mechanically lower than the nominal revenue.

The **FX effect** is the residual:

$$\text{FX Effect} = \text{JPY}_{current\_FY} - \text{Volume}_{constant\_FX}$$

For the FY2021 → FY2025 decomposition:
- Rate FY2021: ¥106.06 / USD
- Rate FY2025: ¥149.30 / USD
- Ratio: 0.7104

Applied to overseas licensing total (¥33,167M in FY2025):
- Constant-FX volume: 33,167 × 0.7104 = **¥23,561M** (expressed in FY2021-equivalent yen)
- FX effect: 33,167 − 23,561 = **+¥9,606M**

This FX effect represents the portion of the FY2021 → FY2025 growth attributable purely to yen depreciation, with no underlying change in unit volume, pricing power, or product mix.

---

## 3. CPI Deflation (used in `chart_illusion.py`, `chart_concentration.py`)

Real USD series are computed in `src/03_toei_pipeline.py` via the following two-step transformation:

1. Convert nominal JPY to **nominal USD**:

$$\text{USD}_{nominal} = \frac{\text{JPY}_{nominal}}{\text{Rate}_{FY}}$$

2. Deflate to **real USD** using FY2016 as the base:

$$\text{USD}_{real} = \text{USD}_{nominal} \times \frac{\text{CPI}_{FY2016}}{\text{CPI}_{current\_FY}}$$

The resulting `_usd_real` columns in `data/processed/toei_master.csv` are denominated in **FY2016 USD**, meaning one dollar in the series has the purchasing power of one US dollar in fiscal year 2016.

---

## 4. Waterfall Decomposition (Laspeyres, FX-First Sequential)

The FY2021 → FY2025 waterfall decomposition follows a **Laspeyres sequential** approach:

1. **Base FY2021 revenue** — anchor point.
2. **FX effect** — computed first, with all volumes held at their FY2025 levels (see Section 2).
3. **Volume effect (DBZ + One Piece)** — at FY2021 FX, the difference between FY2025 Top 2 volume and FY2021 Top 2 volume.
4. **Volume effect (Other titles)** — at FY2021 FX, the difference between FY2025 Others volume and FY2021 Others volume.
5. **Terminal FY2025 revenue** — should equal Base + FX + Vol_Top2 + Vol_Others by construction.

### Why FX-first

This ordering is consistent with standard practice in Japanese corporate IR (Sony, Toyota, Konami all publish FX-first waterfalls). It assigns the full FX impact to the FX bucket without contaminating it with cross-term effects, which is the most conservative attribution from the perspective of "how much of the growth is real."

The decomposition is **not symmetric**: a Paasche-style decomposition (volume-first) would attribute a slightly different (typically smaller) amount to FX, because the cross-term `ΔRate × ΔVolume` would be partially absorbed by the volume buckets. The FX-first choice should be disclosed when comparing to other decompositions.

### Closure assertion

Decomposition closure is enforced programmatically in `src/charts/chart_waterfall.py`:

```python
assert abs(components_sum - rev_curr) < 1e-6, (
    f"Waterfall closure failed: ..."
)
```

This is also tested in `tests/test_waterfall_closure.py`. Any future change to the data or the methodology that breaks closure will fail CI before the chart can be regenerated.

---

## 5. DBZ / One Piece Allocation

There is **no estimation** in the franchise-level allocation. Toei Animation is a pure-player and publishes the revenue attributable to each of its Top 4 overseas licensing titles in millions of yen, every fiscal year, in the Keisu Shiryo. The values are extracted directly from the PDFs by `src/02_toei_pdf_parser.py`.

For context on why this is methodologically important: most attempts to estimate franchise-level contribution at Japanese IP holders rely on indirect inference (press releases, gross sales mentioned in interviews, etc.) because conglomerates like Kadokawa or Bandai Namco bundle their IP under a "Content" or "IP-Axis" segment. Toei's reporting granularity is the exception. This is what makes a firm-level monetary-illusion decomposition possible in the first place.

---

## Known Limitations

1. **CPI-U fiscal alignment is a 12-month arithmetic mean.** A weighted mean using actual monthly weights would be more rigorous but introduces negligible difference (<0.5 pp) at the indexation horizon used here.
2. **The FX series begins in FY2016**, not FY2012. The current `01_toei_fx_calculator.py` defaults to `start_fy=2016`. Extending coverage to FY2012 is trivial (change the default argument) but the analysis pre-FY2016 is limited by the absence of franchise-level breakdowns, so the indexation in Chart 1 (which uses total overseas licensing) is the only series that benefits from earlier data.
3. **"Others" is a residual, not a directly reported aggregate.** Pretty Cure and the rotating fourth slot (Saint Seiya / Digimon / Slam Dunk) are reported individually in the Keisu Shiryo but are folded into "Others" for clarity of the concentration argument. The raw breakouts are available in `data/raw/toei_overseas_licensing_titles.csv` for users who want to analyse them separately.
4. **No survivorship-bias adjustment.** The Top 2 framing implicitly takes today's DBZ + One Piece as the structural pillars; if these franchises were to decline materially, the concentration finding would mechanically reverse. The point of the analysis is precisely that this risk is currently latent in the P&L.

---

## Reproducibility Note

All chart numbers should match the values reported in the README to ±¥1M / ±0.1 index point. If a future commit changes a number, either:
- The data source has been updated (a new fiscal year added, or a Toei restatement), in which case the README findings should be revised, or
- A methodological choice has changed, in which case this document must be updated first.
