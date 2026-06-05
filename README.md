# Comparative Financial Analysis Dashboard

## Overview

This project is a Streamlit-based financial analysis dashboard that combines structured SEC financial data with retrieval-augmented generation (RAG) over company filings. The system analyzes public filings from American Eagle Outfitters (AEO), Abercrombie & Fitch (ANF), and Gap (GAP), allowing users to compare financial performance over time and ask natural-language questions about the filings.

The dashboard supports:

* Comparative financial visualizations across companies and years
* Derived financial metrics such as revenue growth and margins
* Natural-language Q&A over SEC filings with source citations
* Retrieval verification to reduce hallucinations
* Narrative analysis using information from 10-K and 10-Q filings

---

## Setup and Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. .env
Create a .env file with:

```bash
GOOGLE_API_KEY=(YOUR_KEY_HERE)
```
### 3. Download SEC Filings

Before running the ingestion pipeline, download the required SEC EDGAR filings and place the PDF versions in the `10-k_10-q/` folder.

SEC EDGAR Filings Search:

https://www.sec.gov/edgar/search/

Download the following filings:

### American Eagle Outfitters (AEO)

* 2023 10-K
* 2024 10-K
* 2025 10-K
* 2026 Q1 10-Q

### Abercrombie & Fitch (ANF)

* 2023 10-K
* 2024 10-K
* 2025 10-K

At the time this project was created, ANF had not yet released its 2026 Q1 10-Q filing. As a result, only the available annual filings were included for ANF.

### Gap (GAP)

* 2023 10-K
* 2024 10-K
* 2025 10-K
* 2026 Q1 10-Q

### Alternative Filing Sources

The filings may also be obtained directly from each company's Investor Relations website. These versions often include supplemental earnings materials, quarterly earnings releases, earnings call presentations, and management commentary discussing company performance during the quarter.

Investor Relations Pages:

* American Eagle Outfitters (AEO): https://investors.aeo-inc.com/
* Abercrombie & Fitch (ANF): https://corporate.abercrombie.com/investors/
* Gap (GAP): https://investors.gapinc.com/

For this project, SEC filings serve as the primary source of truth because they provide standardized regulatory disclosures. However, investor relations materials can provide additional context regarding management's interpretation of results, business strategy, risks, and operational performance.

If using company-provided filings instead of EDGAR downloads, ensure the PDF filings are still placed in the `10-k_10_q/` directory before running the ingestion pipeline.

Place all downloaded PDFs inside:

```text
10-k_10_q/
├── AEO_k23.pdf
├── AEO_k24.pdf
├── AEO_k25.pdf
├── AEO_2026q1.pdf
├── ANF_k23.pdf
├── ANF_k24.pdf
├── ANF_k25.pdf
├── ANF_2026q1.pdf (if available. not yet released)
├── GAP_k23.pdf
├── GAP_k24.pdf
├── GAP_k25.pdf
├── GAP_2026q1.pdf
```

### 4. Build Filing Embeddings

After the filings have been downloaded and placed in the folder, build the vector index:

```bash
python ingest.py
```

This generates:

```text
filings.faiss
chunks.pkl
```

### 5. Extract Financial Metrics

Generate the financial metrics dataset:

```bash
python extract_metrics.py
```

This generates:

```text
annual_metrics.csv
quarterly_metrics.csv
```

Financial figures are retrieved from the SEC EDGAR Company Facts API, which provides standardized XBRL-tagged financial data derived directly from the underlying filings. Narrative analysis is performed using the downloaded filing PDFs.


### 6. Launch the Dashboard

```bash
streamlit run app.py
```

---

## Design Choices

### Financial Metrics

I initially explored extracting financial data directly from PDFs and company-provided spreadsheet files. However, differences in formatting and units across companies made this approach unreliable. Some companies reported values in thousands of dollars while others reported values in millions, requiring extensive normalization.

To improve accuracy and consistency, I used the SEC EDGAR Company Facts API, which provides standardized XBRL-based financial data. This allowed financial metrics to be computed from a common source across all companies while remaining traceable to the underlying SEC filings.

### Retrieval-Augmented Generation (RAG)

The RAG system indexes downloaded 10-K and 10-Q filings using Sentence Transformers and FAISS. Filing text is extracted from PDFs, split into sentence-aware chunks, and embedded along with contextual metadata including company, filing type, year, and source information.

When a user submits a question:

1. The question is rewritten into a retrieval-oriented query.
2. Relevant filing chunks are retrieved from the FAISS index.
3. Gemini generates an answer using only the retrieved evidence.
4. A verification step checks whether the generated answer is supported by the retrieved context.

This approach prioritizes grounded responses and minimizes hallucinations.

### Financial Analysis

The dashboard computes several derived metrics from extracted financial figures, including:

* Revenue Growth
* Gross Margin
* Operating Margin
* Net Margin
* Debt-to-Equity Ratio

These metrics are visualized across companies and over time to support comparative analysis.

---

## Document Sources

### SEC Filings

The project uses publicly available SEC EDGAR filings for:

* American Eagle Outfitters (AEO)
* Abercrombie & Fitch (ANF)
* Gap (GAP)

The filing set includes annual 10-K reports for fiscal years 2023–2025 and the latest available 2026 Q1 10-Q filings for companies that had released them at the time of development.

### Financial Data

Financial metrics are obtained from the SEC EDGAR Company Facts API, which exposes standardized XBRL-tagged facts derived directly from company filings.

### Narrative Data

Narrative analysis and question answering are based on downloaded SEC filing PDFs and supporting investor relations materials, including:

* Management Discussion and Analysis (MD&A)
* Risk Factors
* Business Overview
* Liquidity and Capital Resources
* Financial Statements and Notes
* Quarterly Earnings Commentary
* Investor Presentations
* Earnings Releases

These documents form the corpus used by the retrieval system.

---

## Repository Structure

```text
app.py                  Streamlit dashboard
ingest.py               Filing ingestion and embedding generation
extract_metrics.py      SEC financial data extraction
rag.py                  Retrieval and answer generation
metrics.py              Metric loading and processing

filings.faiss           FAISS vector index
chunks.pkl              Embedded filing chunks

annual_metrics.csv      Annual financial metrics
quarterly_metrics.csv   Quarterly financial metrics

10-k_10_q/              Filing PDF corpus
```
