# Day 1 — Data Quality & Ingestion Summary

## 1. Dataset Inventory (10 CSV Files)

| Dataset | Rows | Columns | Missing Values | Duplicate Rows | Anomalies |
| --- | ---: | ---: | ---: | ---: | --- |
| `01_fund_master.csv` | 40 | 15 | 0 | 0 | None |
| `02_nav_history.csv` | 46,000 | 3 | 0 | 0 | None |
| `03_aum_by_fund_house.csv` | 90 | 5 | 0 | 0 | None |
| `04_monthly_sip_inflows.csv` | 48 | 6 | 12 | 0 | Missing values: {'yoy_growth_pct': 12} |
| `05_category_inflows.csv` | 144 | 3 | 0 | 0 | None |
| `06_industry_folio_count.csv` | 21 | 6 | 0 | 0 | None |
| `07_scheme_performance.csv` | 40 | 19 | 0 | 0 | None |
| `08_investor_transactions.csv` | 32,778 | 13 | 0 | 0 | None |
| `09_portfolio_holdings.csv` | 322 | 8 | 0 | 0 | None |
| `10_benchmark_indices.csv` | 8,050 | 3 | 0 | 0 | None |

## 2. Fund Master Exploration (`01_fund_master.csv`)

- **Fund Houses (10):** Aditya Birla Sun Life MF, Axis Mutual Fund, DSP Mutual Fund, HDFC Mutual Fund, ICICI Prudential MF, Kotak Mahindra MF, Mirae Asset MF, Nippon India MF, SBI Mutual Fund, UTI Mutual Fund
- **Categories (2):** Debt, Equity
- **Sub-Categories (12):** ELSS, Flexi Cap, Gilt, Index, Index/ETF, Large & Mid Cap, Large Cap, Liquid, Mid Cap, Short Duration, Small Cap, Value
- **Risk Categories (5):** High, Low, Moderate, Moderately High, Very High
- **Plans (2):** Direct, Regular
- **SEBI Category Codes (9):** DC01, DC02, EC01, EC02, EC03, EC04, EC05, EC06, EI01
- **AMFI Code Lengths:** `{6: 40}` (6-digit numeric AMFI scheme identifiers uniquely identifying each scheme-plan-option combination)

## 3. AMFI Code Validation

- **Status:** PASS — every AMFI code in `01_fund_master.csv` exists in `02_nav_history.csv`.
- **Unique AMFI codes in `01_fund_master.csv`:** 40
- **Unique AMFI codes in `02_nav_history.csv`:** 40
- **Missing in `02_nav_history.csv`:** []
- **Extra in `02_nav_history.csv` (not in master):** []
- **NAV Date Range:** `2022-01-03` to `2026-05-29`
- **NAV Observations per Scheme:** min `1150`, max `1150`

### Cross-Table AMFI Code Checks
- `07_scheme_performance.csv`: 40 unique codes (missing from master: 0, extra not in master: 0)
- `08_investor_transactions.csv`: 40 unique codes (missing from master: 0, extra not in master: 0)
- `09_portfolio_holdings.csv`: 34 unique codes (missing from master: 6, extra not in master: 0) — the 6 absent schemes are the 6 Debt funds, which is expected for equity-stock portfolio holdings.

## 4. Live NAV Fetch Verification (`mfapi.in`)

| AMFI Code | Label in Capstone Brief | Live Scheme Name Returned by `mfapi.in` | Records | Date Range | Latest NAV |
| --- | --- | --- | ---: | --- | ---: |
| `125497` | HDFC Top 100 Direct | SBI SMALL CAP FUND - Direct Plan - Growth | 3,230 | 2013-11-18 to 2026-12-18 | 214.3935 |
| `119551` | SBI Bluechip | Aditya Birla Sun Life Banking & PSU Debt Fund - Direct Plan - IDCW-Re-investment | 3,373 | 2013-01-02 to 2026-12-18 | 107.5600 |
| `120503` | ICICI Bluechip | Axis ELSS- Tax Saver Fund - Direct Plan - Growth Option | 3,445 | 2013-01-02 to 2026-12-18 | 120.0649 |
| `118632` | Nippon Large Cap | Nippon India Large Cap Fund - Direct Plan - Growth Option | 3,436 | 2013-01-02 to 2026-12-18 | 108.0458 |
| `119092` | Axis Bluechip | HDFC Money Market Fund - Direct Plan - Growth Option | 3,702 | 2012-12-31 to 2026-12-18 | 6402.4197 |
| `120841` | Kotak Bluechip | Quant Mid Cap Fund - Direct Plan - Growth Option | 3,439 | 2013-01-07 to 2026-12-18 | 243.6177 |

> **Key Data Quality Finding:** Only `118632` (*Nippon India Large Cap Fund - Direct Plan - Growth Option*) matches the scheme name listed in the capstone brief on live `mfapi.in`. The other 5 AMFI codes map to different real-world schemes on `mfapi.in`, indicating that the provided capstone CSV dataset uses synthetic/re-labeled historical series. All live CSVs are preserved separately as `data/raw/live_nav_*.csv` (20,625 combined rows in `data/raw/live_nav_key_schemes_combined.csv`).

## 5. Additional Anomaly Notes

- `04_monthly_sip_inflows.csv` has 12 missing values in `yoy_growth_pct` — these correspond to the first 12 months (`2022-01` to `2022-12`), which is expected because prior-year baseline data is unavailable for YoY calculation.
- No duplicate rows, negative NAVs, or unparseable dates were found in any of the 10 raw CSV datasets.

