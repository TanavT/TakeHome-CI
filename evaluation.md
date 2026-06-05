# Evaluation Results

The extracted financial dataset contains 9 annual 10-K rows and 3 quarterly 10-Q rows across AEO, ANF, and GAP.

## Results

For annual 10-K data, revenue, operating income, net income, total assets, shareholders' equity, and cash from operations were successfully retrieved for all 9 company-year rows. Gross profit was missing for 2 of 9 annual rows, both for ANF, and total debt was missing for 1 of 9 annual rows.

For quarterly 10-Q data, AEO and GAP Q1 2026 values were successfully retrieved. ANF Q1 2026 values were missing because ANF had not released that filing at the time of development.

## Interpretation

The SEC Company Facts API provided reliable standardized data for most major financial metrics, especially revenue, operating income, net income, assets, equity, and cash flow. The main weakness was incomplete coverage for certain tags, especially ANF gross profit and debt. This shows why the dashboard should surface missing values instead of silently filling or guessing them.

The quarterly results also show an important limitation: not every company had the same filing available at the same time. Rather than inventing ANF Q1 2026 data, the system leaves those fields blank. This behavior is preferable for a financial dashboard because missing data is safer than inaccurate data.

Overall, the extracted data is useful for comparing major trends across companies, but I would not treat it as executive-ready without additional validation against the original filings. The first improvement would be adding fallback tag logic and manual spot-checking for missing or company-specific XBRL tags.
