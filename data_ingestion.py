"""
Day 1: Data Ingestion & Quality Validation
Bluestock Mutual Fund Capstone Project

Loads all 10 raw CSV datasets, prints .shape, .dtypes, and .head() for each,
detects missing values/duplicates/anomalies, explores fund_master, validates
AMFI scheme codes against nav_history (and other scheme-level tables), and
writes a concise summary to reports/day1_data_quality_summary.md.
"""

from pathlib import Path
from typing import Dict, List
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
REPORTS_DIR = BASE_DIR / "reports"

CSV_FILES: List[str] = [
    "01_fund_master.csv",
    "02_nav_history.csv",
    "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv",
    "05_category_inflows.csv",
    "06_industry_folio_count.csv",
    "07_scheme_performance.csv",
    "08_investor_transactions.csv",
    "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv",
]


def load_all_datasets(raw_dir: Path = RAW_DATA_DIR) -> Dict[str, pd.DataFrame]:
    """Load all 10 provided CSV datasets from raw_dir."""
    datasets: Dict[str, pd.DataFrame] = {}
    for filename in CSV_FILES:
        file_path = raw_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Missing expected dataset: {file_path}")
        df = pd.read_csv(file_path)
        datasets[filename] = df
    return datasets


def inspect_datasets(datasets: Dict[str, pd.DataFrame]) -> List[str]:
    """Print .shape, .dtypes, .head(), and anomaly checks for every dataset."""
    summary_lines: List[str] = []

    print("=" * 80)
    print("DATASET INSPECTION SUMMARY (10 CSVs)")
    print("=" * 80)

    for name, df in datasets.items():
        rows, cols = df.shape
        null_counts = df.isna().sum()
        total_nulls = int(null_counts.sum())
        dup_rows = int(df.duplicated().sum())

        print(f"\n--- {name} ---")
        print(f"Shape: {df.shape}")
        print("\nDtypes:")
        print(df.dtypes.to_string())
        print("\nHead (5 rows):")
        print(df.head().to_string(index=False))

        anomalies: List[str] = []
        if total_nulls > 0:
            cols_with_nulls = null_counts[null_counts > 0].to_dict()
            anomalies.append(f"Missing values: {cols_with_nulls}")
        if dup_rows > 0:
            anomalies.append(f"Duplicate rows: {dup_rows}")

        # Basic numeric sanity checks
        numeric_cols = df.select_dtypes(include="number").columns
        for col in numeric_cols:
            if (df[col] < 0).any() and any(
                k in col.lower() for k in ("nav", "aum", "folio", "amount", "expense", "index", "close", "value")
            ):
                neg_count = int((df[col] < 0).sum())
                anomalies.append(f"Negative values in '{col}': {neg_count}")

        if "nav" in df.columns:
            zero_or_neg_nav = int((df["nav"] <= 0).sum())
            if zero_or_neg_nav > 0:
                anomalies.append(f"Non-positive NAV values: {zero_or_neg_nav}")

        if "date" in df.columns:
            parsed_dates = pd.to_datetime(df["date"], errors="coerce")
            invalid_dates = int(parsed_dates.isna().sum())
            if invalid_dates > 0:
                anomalies.append(f"Invalid/unparseable dates: {invalid_dates}")
            else:
                date_range = f"{parsed_dates.min().date()} to {parsed_dates.max().date()}"
                print(f"\nDate range: {date_range}")

        if anomalies:
            print("\nAnomalies detected:")
            for item in anomalies:
                print(f"  - {item}")
        else:
            print("\nAnomalies detected: None")

        anomaly_str = "; ".join(anomalies) if anomalies else "None"
        summary_lines.append(
            f"| `{name}` | {rows:,} | {cols} | {total_nulls:,} | {dup_rows:,} | {anomaly_str} |"
        )

    return summary_lines


def explore_fund_master(fund_master: pd.DataFrame) -> Dict[str, List[str]]:
    """Explore unique fund houses, categories, sub-categories, risk grades, and AMFI code structure."""
    print("\n" + "=" * 80)
    print("FUND MASTER EXPLORATION")
    print("=" * 80)

    fund_houses = sorted(fund_master["fund_house"].dropna().unique().tolist())
    categories = sorted(fund_master["category"].dropna().unique().tolist())
    sub_categories = sorted(fund_master["sub_category"].dropna().unique().tolist())
    risk_grades = sorted(fund_master["risk_category"].dropna().unique().tolist())
    plans = sorted(fund_master["plan"].dropna().unique().tolist())
    sebi_codes = sorted(fund_master["sebi_category_code"].dropna().unique().tolist())

    print(f"Total schemes: {len(fund_master)}")
    print(f"\nUnique Fund Houses ({len(fund_houses)}): {fund_houses}")
    print(f"\nUnique Categories ({len(categories)}): {categories}")
    print(f"\nUnique Sub-Categories ({len(sub_categories)}): {sub_categories}")
    print(f"\nUnique Risk Categories ({len(risk_grades)}): {risk_grades}")
    print(f"\nPlans ({len(plans)}): {plans}")
    print(f"\nSEBI Category Codes ({len(sebi_codes)}): {sebi_codes}")

    # AMFI scheme code structure analysis
    amfi_str = fund_master["amfi_code"].astype(str)
    code_lengths = amfi_str.str.len().value_counts().sort_index().to_dict()
    print("\nAMFI Scheme Code Structure:")
    print(f"  - Code lengths: {code_lengths}")
    print(f"  - Min code: {fund_master['amfi_code'].min()} | Max code: {fund_master['amfi_code'].max()}")
    print(f"  - Unique AMFI codes: {fund_master['amfi_code'].nunique()} / {len(fund_master)} rows")

    print("\nScheme counts by Category & Plan:")
    print(pd.crosstab(fund_master["category"], fund_master["plan"]).to_string())

    return {
        "fund_houses": fund_houses,
        "categories": categories,
        "sub_categories": sub_categories,
        "risk_grades": risk_grades,
        "plans": plans,
        "sebi_codes": sebi_codes,
        "code_lengths": code_lengths,
    }


def validate_amfi_codes(
    fund_master: pd.DataFrame,
    nav_history: pd.DataFrame,
    datasets: Dict[str, pd.DataFrame],
) -> Dict[str, object]:
    """Validate AMFI scheme codes across fund_master, nav_history, and other scheme tables."""
    print("\n" + "=" * 80)
    print("AMFI CODE VALIDATION")
    print("=" * 80)

    master_codes = set(fund_master["amfi_code"].dropna().astype(int).unique())
    nav_codes = set(nav_history["amfi_code"].dropna().astype(int).unique())

    missing_in_nav = sorted(master_codes - nav_codes)
    extra_in_nav = sorted(nav_codes - master_codes)

    print(f"Unique AMFI codes in 01_fund_master.csv : {len(master_codes)}")
    print(f"Unique AMFI codes in 02_nav_history.csv : {len(nav_codes)}")
    print(f"In fund_master but MISSING in nav_history: {len(missing_in_nav)} -> {missing_in_nav}")
    print(f"In nav_history but EXTRA (not in master) : {len(extra_in_nav)} -> {extra_in_nav}")

    cross_checks: List[str] = []
    for name, df in datasets.items():
        if name in ("01_fund_master.csv", "02_nav_history.csv"):
            continue
        if "amfi_code" in df.columns:
            codes = set(df["amfi_code"].dropna().astype(int).unique())
            missing = sorted(master_codes - codes)
            extra = sorted(codes - master_codes)
            msg = (
                f"- `{name}`: {len(codes)} unique codes "
                f"(missing from master: {len(missing)}, extra not in master: {len(extra)})"
            )
            print(msg)
            cross_checks.append(msg)

    nav_dates = pd.to_datetime(nav_history["date"], errors="coerce")
    nav_obs_per_scheme = nav_history.groupby("amfi_code").size()
    print(
        f"\nNAV observations per scheme: min={nav_obs_per_scheme.min()}, "
        f"median={int(nav_obs_per_scheme.median())}, max={nav_obs_per_scheme.max()}"
    )
    print(f"NAV history date range: {nav_dates.min().date()} to {nav_dates.max().date()}")

    return {
        "master_count": len(master_codes),
        "nav_count": len(nav_codes),
        "missing_in_nav": missing_in_nav,
        "extra_in_nav": extra_in_nav,
        "cross_checks": cross_checks,
        "nav_date_min": str(nav_dates.min().date()),
        "nav_date_max": str(nav_dates.max().date()),
        "nav_obs_min": int(nav_obs_per_scheme.min()),
        "nav_obs_max": int(nav_obs_per_scheme.max()),
    }


def write_summary_report(
    table_rows: List[str],
    fm_info: Dict[str, object],
    validation: Dict[str, object],
) -> Path:
    """Write a concise Day 1 data quality summary Markdown report."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / "day1_data_quality_summary.md"

    all_matched = len(validation["missing_in_nav"]) == 0
    status_text = (
        "PASS — every AMFI code in `01_fund_master.csv` exists in `02_nav_history.csv`."
        if all_matched
        else f"WARNING — {len(validation['missing_in_nav'])} code(s) missing from `02_nav_history.csv`: {validation['missing_in_nav']}"
    )

    cross_check_md = "\n".join(validation["cross_checks"]) or "- No additional tables contain `amfi_code`."

    content = f"""# Day 1 — Data Quality & Ingestion Summary

## 1. Dataset Inventory (10 CSV Files)

| Dataset | Rows | Columns | Missing Values | Duplicate Rows | Anomalies |
| --- | ---: | ---: | ---: | ---: | --- |
{chr(10).join(table_rows)}

## 2. Fund Master Exploration (`01_fund_master.csv`)

- **Fund Houses ({len(fm_info['fund_houses'])}):** {', '.join(fm_info['fund_houses'])}
- **Categories ({len(fm_info['categories'])}):** {', '.join(fm_info['categories'])}
- **Sub-Categories ({len(fm_info['sub_categories'])}):** {', '.join(fm_info['sub_categories'])}
- **Risk Categories ({len(fm_info['risk_grades'])}):** {', '.join(fm_info['risk_grades'])}
- **Plans ({len(fm_info['plans'])}):** {', '.join(fm_info['plans'])}
- **SEBI Category Codes ({len(fm_info['sebi_codes'])}):** {', '.join(fm_info['sebi_codes'])}
- **AMFI Code Lengths:** `{fm_info['code_lengths']}` (6-digit numeric AMFI scheme identifiers uniquely identifying each scheme-plan-option combination)

## 3. AMFI Code Validation

- **Status:** {status_text}
- **Unique AMFI codes in `01_fund_master.csv`:** {validation['master_count']}
- **Unique AMFI codes in `02_nav_history.csv`:** {validation['nav_count']}
- **Missing in `02_nav_history.csv`:** {validation['missing_in_nav']}
- **Extra in `02_nav_history.csv` (not in master):** {validation['extra_in_nav']}
- **NAV Date Range:** `{validation['nav_date_min']}` to `{validation['nav_date_max']}`
- **NAV Observations per Scheme:** min `{validation['nav_obs_min']}`, max `{validation['nav_obs_max']}`

### Cross-Table AMFI Code Checks
{cross_check_md}
"""
    report_path.write_text(content, encoding="utf-8")
    print(f"\nSaved data quality summary report to: {report_path}")
    return report_path


def main() -> None:
    datasets = load_all_datasets()
    table_rows = inspect_datasets(datasets)
    fm_info = explore_fund_master(datasets["01_fund_master.csv"])
    validation = validate_amfi_codes(
        datasets["01_fund_master.csv"],
        datasets["02_nav_history.csv"],
        datasets,
    )
    write_summary_report(table_rows, fm_info, validation)


if __name__ == "__main__":
    main()
