# WRITEUP

## Architecture

The system consists of two main components: a financial metrics pipeline and a retrieval-augmented generation (RAG) pipeline. For financial metrics, I used the SEC EDGAR Company Facts API, which exposes standardized XBRL-tagged financial data. This data was used to compute derived metrics such as revenue growth, gross margin, operating margin, net margin, and debt-to-equity ratios. The metrics are visualized in a Streamlit dashboard and can be compared across companies and across time.

For narrative analysis and question answering, I ingested the downloaded 10-K and 10-Q filings into a FAISS vector index using sentence-transformer embeddings. Filing text was extracted from PDFs, chunked into sentence-aware sections with contextual metadata, and stored with source citations. When a user asks a question, the system retrieves the most relevant filing excerpts and uses a Gemini model to generate an answer grounded in those excerpts. A secondary verification step checks whether the answer is supported by the retrieved evidence.

I initially explored extracting financial figures directly from PDFs and company-provided spreadsheet files. However, differences in formatting, units, and presentation across companies made this approach less reliable than using the standardized SEC XBRL data.

## Hallucination Rate and Reliability

The hallucination rate is relatively low because the system is instructed to answer only from retrieved filing content and to refuse when insufficient evidence is available. In practice, the system is more likely to refuse to answer than to invent information. While I would be comfortable using the dashboard as an analytical aid, I would not yet place it directly in front of executives without further refinement.

The first improvement I would make is tuning retrieval quality and chunking strategy. Some relevant information is not always retrieved consistently, which can lead to unnecessary refusals. I would also use a stronger model in a production setting to improve reasoning over retrieved context.

## Most Interesting Insight

The most interesting insight surfaced by the dashboard was the difference in revenue growth trajectories among the three companies. While revenue increased for all three companies over the period analyzed, Abercrombie & Fitch (ANF) experienced substantially faster growth between 2023 and 2025 and ultimately surpassed both American Eagle Outfitters (AEO) and Gap (GAP) in revenue. After observing this trend in the dashboard, I verified it independently through external research, which increased my confidence that the result is correct.

## Failure Analysis

One issue I discovered involved retrieving quarterly (10-Q) financial figures. Initially, the extraction process treated quarterly filings the same way as annual filings. As a result, some 10-Q values were either not retrieved correctly or were mixed with annual figures. After diagnosing the problem, I adjusted the retrieval logic to account for filing type and reporting period, ensuring that quarterly and annual values were handled separately.

## Use of AI Tools

I used AI tools primarily to accelerate development and generate initial boilerplate code, which I then reviewed, modified, and refined. One specific example was the document chunking process. The initial AI-generated implementation chunked filing text without including contextual information such as company name, filing type, year, and source information. I modified the implementation so that this metadata was incorporated into the embedded text, significantly improving retrieval quality and the relevance of returned results.

## Framework Strengths and Limitations

The framework was particularly helpful for quickly building the RAG pipeline, embedding workflow, and retrieval orchestration. However, I ultimately moved away from relying on PDF extraction for financial metrics. I initially attempted to extract numerical values directly from PDFs and later from company-provided spreadsheet files, but differences in formatting and units across companies created reliability issues. For example, some companies reported figures in thousands of dollars while others reported in millions.

To address this, I switched to the SEC EDGAR Company Facts API, which provides standardized XBRL-based financial data. This reduced ambiguity, improved reproducibility, and ensured that financial metrics were derived from a consistent source across all companies analyzed.
