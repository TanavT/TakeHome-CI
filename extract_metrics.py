import time
import requests
import pandas as pd


SEC_HEADERS = {
    "User-Agent": "Tanav Thota tanavthota@gmail.com"
}

COMPANIES = {
    "AEO": "0000919012",
    "ANF": "0001018840",
    "GAP": "0000039911"
}

ANNUAL_TARGETS = [
    {"year": 2023, "form": "10-K", "fp": "FY"},
    {"year": 2024, "form": "10-K", "fp": "FY"},
    {"year": 2025, "form": "10-K", "fp": "FY"}
]

QUARTERLY_TARGETS = [
    {"year": 2026, "form": "10-Q", "fp": "Q1"}
]

METRIC_TAGS = {
    "Revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
        "Revenues"
    ],
    "Gross Profit": [
        "GrossProfit"
    ],
    "Operating Income": [
        "OperatingIncomeLoss"
    ],
    "Net Income": [
        "NetIncomeLoss",
        "ProfitLoss"
    ],
    "Total Assets": [
        "Assets"
    ],
    "Shareholders Equity": [
        "StockholdersEquity",
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
    ],
    "Cash From Operations": [
        "NetCashProvidedByUsedInOperatingActivities"
    ]
}

DEBT_TAGS = [
    "DebtCurrent",
    "LongTermDebtCurrent",
    "LongTermDebtNoncurrent",
    "ShortTermBorrowings",
    "LongTermDebt"
]


def sec_get_json(url):
    response = requests.get(url, headers=SEC_HEADERS)
    response.raise_for_status()
    time.sleep(0.15)
    return response.json()


def get_company_facts(cik):
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    return sec_get_json(url)


def archive_url(cik, accn):
    if not accn:
        return None

    cik_no_zeros = str(int(cik))
    accn_no_dashes = accn.replace("-", "")
    return f"https://www.sec.gov/Archives/edgar/data/{cik_no_zeros}/{accn_no_dashes}/"


def get_items_for_tag(facts, tag):
    try:
        return facts["facts"]["us-gaap"][tag]["units"]
    except KeyError:
        return {}


def fact_matches_target(item, target):
    return (
        item.get("form") == target["form"]
        and item.get("fy") == target["year"]
        and item.get("fp") == target["fp"]
        and "val" in item
    )


def find_fact(facts, tags, target):
    candidates = []

    for tag in tags:
        units = get_items_for_tag(facts, tag)

        for unit_name, items in units.items():
            if unit_name != "USD":
                continue

            for item in items:
                if not fact_matches_target(item, target):
                    continue

                candidates.append({
                    "value": item["val"],
                    "tag": tag,
                    "accn": item.get("accn"),
                    "filed": item.get("filed"),
                    "start": item.get("start"),
                    "end": item.get("end")
                })

    if not candidates:
        return None

    candidates = sorted(candidates, key=lambda x: x.get("filed", ""), reverse=True)
    return candidates[0]


def find_total_debt(facts, target):
    found_parts = []

    for tag in DEBT_TAGS:
        fact = find_fact(facts, [tag], target)

        if fact:
            found_parts.append(fact)

    if not found_parts:
        return None

    # Prefer summing current + noncurrent debt when both exist.
    current_tags = {"DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings"}
    noncurrent_tags = {"LongTermDebtNoncurrent", "LongTermDebt"}

    current = [f for f in found_parts if f["tag"] in current_tags]
    noncurrent = [f for f in found_parts if f["tag"] in noncurrent_tags]

    if current and noncurrent:
        current_fact = current[0]
        noncurrent_fact = noncurrent[0]

        return {
            "value": current_fact["value"] + noncurrent_fact["value"],
            "tag": f"{current_fact['tag']} + {noncurrent_fact['tag']}",
            "accn": current_fact["accn"],
            "filed": current_fact["filed"],
            "start": current_fact["start"],
            "end": current_fact["end"]
        }

    return found_parts[0]


def safe_divide(a, b):
    if pd.isna(a) or pd.isna(b) or b == 0:
        return None
    return a / b


def build_rows(targets, filing_label):
    rows = []

    for company, cik in COMPANIES.items():
        print(f"Fetching SEC facts for {company}...")
        facts = get_company_facts(cik)

        for target in targets:
            row = {
                "Company": company,
                "CIK": cik,
                "Filing": target["form"],
                "Year": target["year"],
                "Period": target["fp"]
            }

            source_accessions = set()
            source_urls = set()
            used_tags = []

            for metric_name, tags in METRIC_TAGS.items():
                fact = find_fact(facts, tags, target)

                if fact is None:
                    row[metric_name] = None
                    row[f"{metric_name} Tag"] = None
                    continue

                row[metric_name] = fact["value"]
                row[f"{metric_name} Tag"] = fact["tag"]

                if fact["accn"]:
                    source_accessions.add(fact["accn"])
                    source_urls.add(archive_url(cik, fact["accn"]))

                used_tags.append(f"{metric_name}: {fact['tag']}")

            debt_fact = find_total_debt(facts, target)

            if debt_fact is None:
                row["Total Debt"] = None
                row["Total Debt Tag"] = None
            else:
                row["Total Debt"] = debt_fact["value"]
                row["Total Debt Tag"] = debt_fact["tag"]

                if debt_fact["accn"]:
                    source_accessions.add(debt_fact["accn"])
                    source_urls.add(archive_url(cik, debt_fact["accn"]))

                used_tags.append(f"Total Debt: {debt_fact['tag']}")

            row["Source Accessions"] = "; ".join(sorted(source_accessions))
            row["Source URLs"] = "; ".join(sorted(source_urls))
            row["XBRL Tags Used"] = "; ".join(used_tags)

            rows.append(row)

    df = pd.DataFrame(rows)

    df["Gross Margin"] = df.apply(lambda r: safe_divide(r["Gross Profit"], r["Revenue"]), axis=1)
    df["Operating Margin"] = df.apply(lambda r: safe_divide(r["Operating Income"], r["Revenue"]), axis=1)
    df["Net Margin"] = df.apply(lambda r: safe_divide(r["Net Income"], r["Revenue"]), axis=1)
    df["Debt to Equity"] = df.apply(lambda r: safe_divide(r["Total Debt"], r["Shareholders Equity"]), axis=1)

    df = df.sort_values(["Company", "Year", "Period"])

    if filing_label == "annual":
        df["Revenue Growth"] = df.groupby("Company")["Revenue"].pct_change()
    else:
        df["Revenue Growth"] = None

    return df


def build_metrics():
    annual_df = build_rows(ANNUAL_TARGETS, "annual")
    quarterly_df = build_rows(QUARTERLY_TARGETS, "quarterly")

    annual_df.to_csv("annual_metrics.csv", index=False)
    quarterly_df.to_csv("quarterly_metrics.csv", index=False)

    # Keep this for backward compatibility with your current app.
    annual_df.to_csv("extracted_metrics.csv", index=False)

    print("Saved annual_metrics.csv")
    print("Saved quarterly_metrics.csv")
    print("Saved extracted_metrics.csv")

    return annual_df, quarterly_df


if __name__ == "__main__":
    build_metrics()