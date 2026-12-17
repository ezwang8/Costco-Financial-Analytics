# Step 2 findings — closing the analytical threads

All figures from `data/costco_history.csv` / `data/costco_reconciliation.csv`
(SEC Company Facts, CIK 0000909832; see `data/source_observations.csv` for
filing-level provenance). DIO/DPO/DSO use actual fiscal period days
(364, or 371 in 53-week FY2012/FY2017/FY2023) and average year-end balances.

## 1. Cash conversion cycle: ~1 day, and the direction is the story

FY2026: DIO 25.78 + DSO 4.30 − DPO 29.18 = **CCC 0.90 days**. Costco collects
from members almost immediately (DSO under 5 days in every year since FY2010),
holds inventory ~26 days, and pays suppliers at ~29 days — so suppliers, not
Costco's own cash, fund most of the inventory position.

The trend matters more than the level: CCC was 6.48 days in FY2017, briefly
negative in FY2021 (−1.14), and has stayed under 3 days since FY2023. The
improvement came mostly from inventory discipline (DIO 31.18 → 25.78 days,
FY2017→FY2026) rather than stretching payables (DPO 28.55 → 29.18). At
FY2026 merchandise costs (~$726M/day), running at FY2017's DIO would tie up
roughly **$3.9B more** in average inventory; the DPO change accounts for only
~$0.5B. This is an efficiency story, not a supplier-squeeze story.

At fiscal year-end FY2026, accounts payable exceeded inventory by **$3.27B**
(1.08% of revenue), versus a −$1.36B gap in FY2016.

## 2. DPO definition check: proxy vs. purchases

DPO using merchandise costs (proxy) vs. estimated purchases
(merchandise costs + Δinventory) differ by 0.18 days on average
(range −0.18 to +0.57) over FY2010–26; FY2026: 29.18 vs. 29.05 days.
The proxy is not driving any conclusion.

## 3. Margins: slow, steady expansion; membership fees are the cushion

Operating margin rose from 2.72% (FY2008) to 3.85% (FY2026); net margin
1.77% → 3.04%. Revenue compounded ~9.8%/yr FY2016–26 while inventory grew
8.0%/yr and operating income 12.3%/yr — operating leverage, not just growth.

For the sample years where the split is available (FY2024–26, hand-transcribed
10-K; the split is not tagged in Company Facts): merchandise margin on net
sales was ~11.1%, implied operating expenses ~9.0% of revenue, and membership
fees were 1.95% of revenue but **~51% of operating income** in FY2026.
Interpretation: the warehouse operation roughly breaks even on merchandise
after expenses; membership fees are the profit engine. Any margin forecast
that ignores the fee/member dynamic is missing the business model.

## 4. Reconciliation residuals: FX translation hypothesis supported

Balance-sheet changes minus cash-flow-statement changes (the residuals from
Sessions 3–4) track the OCI foreign-currency translation adjustment:

- Inventory residual vs. OCI FX translation: **correlation 0.92** (n=17,
  FY2010–26); regression slope ≈ 0.46, R² = 0.84.
- Payables residual vs. OCI FX translation: correlation 0.52 (0.73 excluding
  FY2011–12).
- The two largest gross residuals are exactly the two largest negative
  translation years: FY2015 (OCI −$1,063M; residuals −360/−438) and FY2022
  (OCI −$721M; residuals −321/−311). Sign and magnitude are consistent with
  foreign-subsidiary inventory/payables being translated at weaker year-end
  rates while cash-flow changes are recorded at transaction/average rates.
- Recent years reconcile tightly (FY2026 net residual −$2M), so this is not a
  data-pull error — Session 4's audit already showed the FY2015 values are
  consistent across filings.

Conclusion: residuals are predominantly a translation artifact, not missing
cash or misstatement. They should be disclosed as a limitation when using
balance-sheet changes as a cash-flow proxy, especially in strong-dollar years.
FY2011–12 payables residuals remain partly unexplained and are flagged rather
than forced into the story.

## 5. Limitations

- Balances are fiscal year-end (late Aug/early Sep) averages of two points,
  not quarterly averages; seasonal inventory build is not captured.
- DPO denominator is merchandise costs (or estimated purchases), not actual
  supplier credit purchases; accounts payable may include non-merchandise items.
- CCC near zero does not mean zero working-capital risk: it depends on
  supplier terms holding and inventory continuing to turn.
- Membership-fee split is only available for FY2024–26 in this dataset.
- Observational, single-company analysis: no causal claims, no competitor
  benchmark yet (Phase 2).
