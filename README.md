# Costco Financial Analytics
### Working Capital, Margins, and the Membership-Fee Engine

**Language:** Python
**Domain:** Financial Analytics | Retail Strategy | Working Capital
**Status:** v1 complete — Costco-only analysis, FY2008–26

## Project Overview

Costco sells at thin merchandise margins and charges members for access. This
project uses audited SEC filing data to investigate how that model shows up in
the financial statements — in particular, how Costco funds its inventory.

The central business question is:

**Who pays for Costco's inventory — Costco, its members, or its suppliers?**

## Headline Findings

- **Cash conversion cycle of 0.90 days in FY2026** (DIO 25.78 + DSO 4.30 −
  DPO 29.18), down from 6.48 days in FY2017 and briefly negative in FY2021.
  Suppliers fund most of the inventory position; members pay almost
  immediately (DSO under 5 days in every year since FY2010).
- **The improvement is inventory discipline, not supplier squeeze.** DIO fell
  from 31.18 to 25.78 days (FY2017→FY2026) while DPO moved only 28.55 → 29.18.
  At FY2026 merchandise costs (~$726M/day), FY2017's DIO would tie up roughly
  **$3.9B more** in average inventory.
- **Supplier financing at year-end:** accounts payable exceeded inventory by
  **$3.27B** at FY2026 year-end (1.08% of revenue), versus a −$1.36B gap in
  FY2016.
- **Margins grind upward:** operating margin 2.72% (FY2008) → 3.85% (FY2026);
  net margin 1.77% → 3.04%. Revenue compounded ~9.8%/yr over FY2016–26 while
  operating income compounded ~12.3%/yr.
- **Membership fees are the profit engine:** in FY2024–26, fees were ~2% of
  revenue but **~51% of operating income**. The warehouse roughly breaks even
  on merchandise after expenses.
- **Reconciliation residuals are mostly FX translation:** balance-sheet vs.
  cash-flow-statement residuals correlate 0.92 (inventory) with the OCI
  foreign-currency translation adjustment; the largest residuals (FY2015,
  FY2022) are the largest negative-translation years. A limitation to
  disclose, not a data error.

![Cash conversion cycle](figures/ccc_days.svg)

*DIO and DPO converge; CCC falls from 6.48 days (FY2017) to 0.90 days (FY2026).*

![Margins](figures/margins.svg)

*Operating and net margin, FY2008–26.*

![FX residuals](figures/fx_residuals.svg)

*Reconciliation residuals track OCI FX translation.*

Full findings, including robustness checks and limitations:
[`docs/step2_findings.md`](docs/step2_findings.md).
Findings-first notebook: [`notebooks/02_costco_analysis.ipynb`](notebooks/02_costco_analysis.ipynb).

## Data and Method

- **Source:** SEC EDGAR Company Facts API, Costco Wholesale Corporation,
  CIK 0000909832 — `https://data.sec.gov/api/xbrl/companyfacts/CIK0000909832.json`
  — plus a hand-transcribed FY2024–26 sample from the FY2026 Form 10-K for the
  net-sales/membership-fee split (not tagged in Company Facts).
- **Pipeline:** `src/costco_data.py` extracts 10-K instant (balance-sheet) and
  duration (flow) facts, keeps the latest-filed value per metric/year-end
  (comparative columns repeat across filings), filters flows to full fiscal
  years (350–380 days, capturing 53-week years), and harmonizes concept
  changes across taxonomy updates (e.g. merchandise costs, total revenue).
- **Derived tables are committed** so the analysis reproduces offline:
  `data/costco_history.csv` (FY2008–26), `data/costco_reconciliation.csv`,
  `data/source_observations.csv` (every value traced to its filing, filed
  date, and accession number), and `data/sec_download_metadata.json`
  (source, endpoint, dates, raw-file hash — no personal contact information).
- **Definitions:** DIO/DPO/DSO use actual fiscal period days (364, or 371 in
  53-week FY2012/FY2017/FY2023) and average year-end balances. DPO is shown
  both as a merchandise-cost proxy and on estimated purchases
  (merchandise costs + Δinventory); the two differ by ~0.2 days on average.
- Fiscal years are Costco's 52/53-week years ending in late August/early
  September, not calendar years. Figures are USD millions unless stated.

## Reproducing the Analysis

No download, API key, or email address is required — everything runs offline
from the committed CSVs.

```bash
python -m pip install -r requirements.txt
jupyter notebook notebooks/02_costco_analysis.ipynb   # findings-first
python scripts/make_figures.py                        # regenerate figures/
```

Optional data refresh (only to regenerate derived tables from fresh SEC data):
SEC fair-access rules ask automated clients to identify themselves with a
contact email, supplied via environment variable and never committed:

```bash
SEC_CONTACT_EMAIL=you@example.com python scripts/refresh_sec_data.py
```

The raw Company Facts JSON (`data/costco_companyfacts_full.json`) is
intentionally gitignored; if you already have it, `python -m src.costco_data`
regenerates the derived CSVs from it with no network access.

## Repository Structure

- `notebooks/02_costco_analysis.ipynb` — findings-first presentation
- `notebooks/01_costco_intro.ipynb` — exploration log: sample checks, SEC
  extraction, working-capital decomposition, reconciliation audit
- `src/costco_data.py` — reusable data pipeline (extraction, metrics,
  reconciliation, provenance, optional SEC refresh)
- `scripts/refresh_sec_data.py` — optional SEC download → derived CSVs
- `scripts/make_figures.py` — regenerate `figures/` from derived CSVs
- `data/` — sample CSV, derived history/reconciliation/provenance CSVs,
  download metadata
- `docs/step2_findings.md` — detailed findings and limitations
- `figures/` — committed charts

## Limitations

- Balances are fiscal year-end averages of two points, not quarterly averages;
  seasonal inventory build is not captured.
- DPO denominator is merchandise costs (or estimated purchases), not actual
  supplier credit purchases; accounts payable may include non-merchandise items.
- Membership-fee split is available only for FY2024–26 in this dataset.
- Single-company observational analysis: no causal claims and no competitor
  benchmark yet.
- FY2011–12 payables reconciliation residuals remain partly unexplained.

## Roadmap

- [x] SEC data pipeline with filing-level provenance
- [x] Working-capital history, DIO/DSO/DPO/CCC (FY2010–26)
- [x] Margin history (FY2008–26) and membership-fee analysis (FY2024–26)
- [x] Balance-sheet vs. cash-flow reconciliation and FX-residual test
- [x] Findings-first notebook, figures, and documentation
- [ ] Competitor comparison (Walmart, BJ's) using the same SEC pipeline
- [ ] Operational forecasting (inventory/payables scenarios)
- [ ] Hypothetical CapEx appraisal: incremental cash flows, WACC, NPV

## Sources

- Costco FY2026 Form 10-K (filed October 7, 2026):
  https://www.sec.gov/Archives/edgar/data/909832/000090983226000093/cost-20260830.htm
- SEC EDGAR APIs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- SEC automated-access guidelines: https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
