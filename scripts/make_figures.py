"""Generate the committed figures from the derived CSVs (offline).

    python scripts/make_figures.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "figures"
FIGURES.mkdir(exist_ok=True)

history = pd.read_csv(
    ROOT / "data" / "costco_history.csv", parse_dates=["fiscal_year_end"]
).set_index("fiscal_year_end")
# Fiscal years end in Aug/Sep; label by fiscal year, not calendar tick.
history.index = history.index.year
recon = pd.read_csv(
    ROOT / "data" / "costco_reconciliation.csv", parse_dates=["fiscal_year_end"]
).set_index("fiscal_year_end")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, dpi=160)
    plt.close(fig)
    print("Wrote", FIGURES / name)


# 1. Cash conversion cycle components
fig, ax = plt.subplots(figsize=(10, 5))
history[["dio_days", "dpo_proxy_days", "ccc_days"]].dropna().plot(
    ax=ax, marker="o", linewidth=2
)
ax.axhline(0, color="gray", linestyle="--", linewidth=1)
ax.set(
    title="Costco cash conversion cycle: inventory and payables days converge",
    xlabel="Fiscal year",
    ylabel="Days",
)
ax.legend(["DIO (inventory)", "DPO proxy (payables)", "CCC = DIO + DSO - DPO"])
ax.grid(alpha=0.3)
save(fig, "ccc_days.svg")

# 2. Margins over the full history
fig, ax = plt.subplots(figsize=(10, 5))
history[["operating_margin_pct", "net_margin_pct"]].dropna().plot(
    ax=ax, marker="o", linewidth=2
)
ax.set(
    title="Costco margins: a two-decade grind upward",
    xlabel="Fiscal year",
    ylabel="% of total revenue",
)
ax.legend(["Operating margin", "Net margin"])
ax.grid(alpha=0.3)
save(fig, "margins.svg")

# 3. Supplier financing gap in dollars
fig, ax = plt.subplots(figsize=(10, 5))
gap_b = history["ap_minus_inventory_usd_m"].dropna() / 1000
colors = ["#2e7d32" if v >= 0 else "#c62828" for v in gap_b]
ax.bar(gap_b.index, gap_b.values, color=colors)
ax.axhline(0, color="gray", linewidth=1)
ax.set(
    title="Accounts payable minus inventory at fiscal year-end (USD billions)",
    xlabel="Fiscal year",
    ylabel="USD billions",
)
ax.grid(axis="y", alpha=0.3)
save(fig, "ap_inventory_gap.svg")

# 4. FX translation vs reconciliation residuals
recon.index = recon.index.year
test = recon.join(history[["oci_fx_translation_usd_m"]]).dropna()
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.scatter(
    test["oci_fx_translation_usd_m"],
    test["inventory_residual_usd_m"],
    label="Inventory residual",
)
ax.scatter(
    test["oci_fx_translation_usd_m"], test["ap_residual_usd_m"], label="Payables residual"
)
for date in [2015, 2022]:
    row = test.loc[date]
    ax.annotate(
        str(date),
        (row["oci_fx_translation_usd_m"], row["inventory_residual_usd_m"]),
        textcoords="offset points",
        xytext=(6, 6),
    )
ax.axhline(0, color="gray", linewidth=1)
ax.axvline(0, color="gray", linewidth=1)
ax.set(
    title="Reconciliation residuals track FX translation (OCI)",
    xlabel="OCI foreign-currency translation adjustment (USD millions)",
    ylabel="Balance-sheet change minus cash-flow change (USD millions)",
)
ax.legend()
ax.grid(alpha=0.3)
save(fig, "fx_residuals.svg")
