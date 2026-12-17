"""Data pipeline for the Costco Financial Analytics project.

Design rule: the analysis notebook runs offline. It reads the committed
sample CSV and, when present, derived history CSVs in ``data/``. Downloading
fresh data from SEC EDGAR is an optional, separate refresh step
(``scripts/refresh_sec_data.py``) -- never a prompt inside the notebook.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLE_CSV = DATA_DIR / "costco_2026_10k_sample.csv"
RAW_SEC_JSON = DATA_DIR / "costco_companyfacts_full.json"
HISTORY_CSV = DATA_DIR / "costco_history.csv"

COSTCO_CIK = "0000909832"
SEC_ENDPOINT = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{COSTCO_CIK}.json"
DOWNLOAD_METADATA = DATA_DIR / "sec_download_metadata.json"

# Balance-sheet (instant) concepts: value at fiscal year-end, no start date.
INSTANT_CONCEPTS = {
    "InventoryNet": "inventory_usd_m",
    "AccountsPayableCurrent": "accounts_payable_usd_m",
    "ReceivablesNetCurrent": "receivables_usd_m",
}

# Flow (duration) concepts: value over the fiscal year, has a start date.
DURATION_CONCEPTS = {
    # Merchandise costs: tag changed with the 2018 taxonomy update; the two
    # concepts overlap in FY2016-17 with identical values, latest-filed wins.
    "CostOfGoodsSold": "merchandise_costs_usd_m",
    "CostOfGoodsAndServicesSold": "merchandise_costs_usd_m",
    "IncreaseDecreaseInInventories": "cf_inventory_change_usd_m",
    "IncreaseDecreaseInAccountsPayable": "cf_payables_change_usd_m",
    # Total revenue (net sales + membership fees; the split itself is not
    # tagged in Company Facts). "Revenues" covers pre-FY2016 filings.
    "Revenues": "total_revenue_usd_m",
    "RevenueFromContractWithCustomerExcludingAssessedTax": "total_revenue_usd_m",
    "OperatingIncomeLoss": "operating_income_usd_m",
    "NetIncomeLoss": "net_income_usd_m",
    # FX translation, used to test the reconciliation-residual hypothesis:
    # foreign-subsidiary balances are translated at year-end rates while
    # cash-flow changes are not, so residuals should track translation.
    "OtherComprehensiveIncomeLossForeignCurrencyTransactionAndTranslationAdjustmentNetOfTax": "oci_fx_translation_usd_m",
    "EffectOfExchangeRateOnCashAndCashEquivalents": "fx_effect_on_cash_usd_m",
    "EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents": "fx_effect_on_cash_usd_m",
}


def load_sample(path: Path = SAMPLE_CSV) -> pd.DataFrame:
    """Load the hand-transcribed FY2024-26 10-K sample (USD millions)."""
    df = pd.read_csv(path, parse_dates=["fiscal_year_end"])
    return df.sort_values("fiscal_year").reset_index(drop=True)


def add_sample_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue identity check plus growth/margin metrics for the sample."""
    df = df.copy()
    df["revenue_reconciliation_gap"] = (
        df["net_sales_usd_m"] + df["membership_fees_usd_m"] - df["total_revenue_usd_m"]
    )
    assert (df["revenue_reconciliation_gap"] == 0).all(), "Revenue identity failed"
    df["net_sales_growth_pct"] = df["net_sales_usd_m"].pct_change() * 100
    df["net_profit_margin_pct"] = df["net_income_usd_m"] / df["total_revenue_usd_m"] * 100
    df["operating_margin_pct"] = df["operating_income_usd_m"] / df["total_revenue_usd_m"] * 100
    return df


def _observations(facts: dict, concept: str) -> list[dict]:
    return facts["facts"]["us-gaap"][concept]["units"]["USD"]


def extract_instant_facts(facts: dict, concepts: dict = INSTANT_CONCEPTS) -> pd.DataFrame:
    """Fiscal year-end balance-sheet values from 10-K filings (USD millions).

    The same year-end appears in several filings as a comparative column;
    keep the latest-filed value for each concept/date.
    """
    records = []
    for concept, column in concepts.items():
        for obs in _observations(facts, concept):
            if obs.get("form") == "10-K" and "start" not in obs:
                records.append(
                    {
                        "metric": column,
                        "fiscal_year_end": obs["end"],
                        "value_usd_m": obs["val"] / 1e6,
                        "filed": obs["filed"],
                    }
                )
    frame = pd.DataFrame(records)
    frame = frame.sort_values("filed").drop_duplicates(
        ["metric", "fiscal_year_end"], keep="last"
    )
    return frame.pivot(
        index="fiscal_year_end", columns="metric", values="value_usd_m"
    ).sort_index()


def extract_duration_facts(facts: dict, concepts: dict = DURATION_CONCEPTS) -> pd.DataFrame:
    """Full-fiscal-year flow values from 10-K filings (USD millions).

    Keeps only ~52/53-week observations (350-380 days) so quarterly and
    year-to-date figures that share an end date are excluded.
    """
    records = []
    for concept, column in concepts.items():
        for obs in _observations(facts, concept):
            if obs.get("form") != "10-K" or not obs.get("start"):
                continue
            days = (pd.Timestamp(obs["end"]) - pd.Timestamp(obs["start"])).days + 1
            if 350 <= days <= 380:
                records.append(
                    {
                        "metric": column,
                        "fiscal_year_end": obs["end"],
                        "value_usd_m": obs["val"] / 1e6,
                        "filed": obs["filed"],
                        "period_days": days,
                    }
                )
    frame = pd.DataFrame(records)
    frame = frame.sort_values("filed").drop_duplicates(
        ["metric", "fiscal_year_end"], keep="last"
    )
    wide = frame.pivot(
        index="fiscal_year_end", columns="metric", values="value_usd_m"
    ).sort_index()
    # 53-week years (371 days) matter for DIO/DPO and growth comparisons.
    wide["period_days"] = frame.groupby("fiscal_year_end")["period_days"].max()
    return wide


def build_history(facts: dict) -> pd.DataFrame:
    """One row per fiscal year-end: balances, flows, and working-capital days."""
    history = extract_instant_facts(facts).join(
        extract_duration_facts(facts), how="outer"
    )
    history.index = pd.to_datetime(history.index)
    history = history.sort_index()

    for balance, average in [
        ("inventory_usd_m", "avg_inventory_usd_m"),
        ("accounts_payable_usd_m", "avg_payables_usd_m"),
        ("receivables_usd_m", "avg_receivables_usd_m"),
    ]:
        if balance in history:
            history[average] = (history[balance] + history[balance].shift(1)) / 2

    days = history.get("period_days", 365)
    history["dio_days"] = days * history["avg_inventory_usd_m"] / history["merchandise_costs_usd_m"]
    history["dpo_proxy_days"] = (
        days * history["avg_payables_usd_m"] / history["merchandise_costs_usd_m"]
    )
    # Purchases approximation: merchandise costs + inventory build.
    purchases = history["merchandise_costs_usd_m"] + history["inventory_usd_m"].diff()
    history["dpo_purchases_days"] = days * history["avg_payables_usd_m"] / purchases
    if "avg_receivables_usd_m" in history and "total_revenue_usd_m" in history:
        history["dso_days"] = (
            days * history["avg_receivables_usd_m"] / history["total_revenue_usd_m"]
        )
        history["ccc_days"] = history["dio_days"] + history["dso_days"] - history["dpo_proxy_days"]
    if "total_revenue_usd_m" in history:
        history["revenue_growth_pct"] = history["total_revenue_usd_m"].pct_change() * 100
        history["operating_margin_pct"] = (
            history["operating_income_usd_m"] / history["total_revenue_usd_m"] * 100
        )
        history["net_margin_pct"] = (
            history["net_income_usd_m"] / history["total_revenue_usd_m"] * 100
        )
    history["dpo_minus_dio_days"] = history["dpo_proxy_days"] - history["dio_days"]
    history["ap_minus_inventory_usd_m"] = (
        history["accounts_payable_usd_m"] - history["inventory_usd_m"]
    )
    return history


def reconciliation(history: pd.DataFrame) -> pd.DataFrame:
    """Balance-sheet change vs. cash-flow-statement change, per component."""
    recon = pd.DataFrame(index=history.index)
    recon["ap_residual_usd_m"] = (
        history["accounts_payable_usd_m"].diff() - history["cf_payables_change_usd_m"]
    )
    recon["inventory_residual_usd_m"] = (
        history["inventory_usd_m"].diff() - history["cf_inventory_change_usd_m"]
    )
    recon["net_residual_usd_m"] = (
        recon["ap_residual_usd_m"] - recon["inventory_residual_usd_m"]
    )
    recon["gross_residual_usd_m"] = (
        recon["ap_residual_usd_m"].abs() + recon["inventory_residual_usd_m"].abs()
    )
    return recon


def source_observations(facts: dict) -> pd.DataFrame:
    """Long-form provenance for every value used: concept, period, filing.

    One row per selected observation (latest-filed per metric/year-end),
    preserving the source form, filed date, and accession number so any
    number in the derived tables can be traced back to its 10-K.
    """
    records = []
    for concepts, is_duration in [(INSTANT_CONCEPTS, False), (DURATION_CONCEPTS, True)]:
        for concept, column in concepts.items():
            for obs in _observations(facts, concept):
                if obs.get("form") != "10-K":
                    continue
                if is_duration:
                    if not obs.get("start"):
                        continue
                    days = (pd.Timestamp(obs["end"]) - pd.Timestamp(obs["start"])).days + 1
                    if not 350 <= days <= 380:
                        continue
                elif "start" in obs:
                    continue
                records.append(
                    {
                        "metric": column,
                        "xbrl_concept": concept,
                        "period_start": obs.get("start"),
                        "fiscal_year_end": obs["end"],
                        "value_usd_m": obs["val"] / 1e6,
                        "form": obs.get("form"),
                        "filed": obs.get("filed"),
                        "accession_number": obs.get("accn"),
                        "fiscal_period": obs.get("fp"),
                        "frame": obs.get("frame"),
                    }
                )
    frame = pd.DataFrame(records)
    return (
        frame.sort_values("filed")
        .drop_duplicates(["metric", "fiscal_year_end"], keep="last")
        .sort_values(["fiscal_year_end", "metric"])
        .reset_index(drop=True)
    )


def _write_download_metadata(downloaded_at: str | None) -> Path:
    """Record where the raw data came from -- never who downloaded it."""
    metadata = {
        "source": "SEC EDGAR Company Facts API",
        "endpoint": SEC_ENDPOINT,
        "cik": COSTCO_CIK,
        "company": "Costco Wholesale Corporation",
        "downloaded_at_utc": downloaded_at,
        "derived_tables_generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_file": RAW_SEC_JSON.name,
        "raw_file_committed": False,
        "note": (
            "Raw JSON is gitignored; derived CSVs and source_observations.csv "
            "are committed so the analysis reproduces offline. Contact "
            "information used for SEC fair access is never stored here."
        ),
    }
    if RAW_SEC_JSON.exists():
        raw = RAW_SEC_JSON.read_bytes()
        metadata["raw_file_bytes"] = len(raw)
        metadata["raw_file_sha256"] = hashlib.sha256(raw).hexdigest()
        if downloaded_at is None:
            metadata["raw_file_modified_at_utc"] = datetime.fromtimestamp(
                RAW_SEC_JSON.stat().st_mtime, tz=timezone.utc
            ).isoformat()
    DOWNLOAD_METADATA.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return DOWNLOAD_METADATA


def load_history(path: Path = HISTORY_CSV) -> pd.DataFrame | None:
    """Derived history CSV if it has been generated, else None (offline-safe)."""
    if not path.exists():
        return None
    return pd.read_csv(path, parse_dates=["fiscal_year_end"], index_col="fiscal_year_end")


def refresh_sec_facts(contact_email: str | None = None) -> dict:
    """Optional: download Costco's Company Facts JSON from SEC EDGAR.

    SEC fair-access rules ask automated clients to identify themselves with
    a contact email in the User-Agent. That email is read from the
    SEC_CONTACT_EMAIL environment variable -- it is never prompted for in
    the notebook and never committed to the repo. Anyone re-running the
    refresh supplies their own; the committed CSVs make it unnecessary for
    simply reproducing the analysis.
    """
    import requests

    email = contact_email or os.environ.get("SEC_CONTACT_EMAIL", "").strip()
    if not email:
        raise RuntimeError(
            "Set SEC_CONTACT_EMAIL to your own contact email before refreshing "
            "from SEC EDGAR, or skip the refresh and use the committed CSVs."
        )
    response = requests.get(
        SEC_ENDPOINT,
        headers={"User-Agent": f"Costco Financial Analytics portfolio project {email}"},
        timeout=40,
    )
    response.raise_for_status()
    RAW_SEC_JSON.write_text(response.text, encoding="utf-8")
    _write_download_metadata(datetime.now(timezone.utc).isoformat())
    return response.json()


def write_derived_csvs(facts: dict, downloaded_at: str | None = None) -> list[Path]:
    """Generate the committed derived tables from a Company Facts payload.

    Writes the analysis tables plus source_observations.csv (filing-level
    provenance) and sec_download_metadata.json (source, CIK, download and
    generation dates, raw-file hash -- no personal contact information).
    """
    history = build_history(facts)
    recon = reconciliation(history)
    history_out = DATA_DIR / "costco_history.csv"
    recon_out = DATA_DIR / "costco_reconciliation.csv"
    sources_out = DATA_DIR / "source_observations.csv"
    history.to_csv(history_out, index_label="fiscal_year_end")
    recon.to_csv(recon_out, index_label="fiscal_year_end")
    source_observations(facts).to_csv(sources_out, index=False)
    metadata_out = _write_download_metadata(downloaded_at)
    return [history_out, recon_out, sources_out, metadata_out]


if __name__ == "__main__":
    if RAW_SEC_JSON.exists():
        facts = json.loads(RAW_SEC_JSON.read_text(encoding="utf-8"))
        for path in write_derived_csvs(facts):
            print("Wrote", path)
    else:
        print(f"No {RAW_SEC_JSON.name} found; run scripts/refresh_sec_data.py first,")
        print("or place a previously downloaded Company Facts JSON there.")
