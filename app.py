import os
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv

from ingest import FilingIndexer
from rag import FilingRAG
from metrics import load_metrics


load_dotenv()

st.set_page_config(
    page_title="Comparative Financial Analysis Dashboard",
    layout="wide"
)

st.title("Comparative Financial Analysis Dashboard")
st.caption("AEO vs ANF vs GAP SEC Filing RAG Dashboard")


@st.cache_resource
def load_indexer():
    indexer = FilingIndexer(folder_path="10-k_10-q")

    if os.path.exists("filings.faiss") and os.path.exists("chunks.pkl"):
        indexer.load()
    else:
        indexer.build_index()
        indexer.save()

    return indexer


indexer = load_indexer()
rag = FilingRAG(indexer)

tab1, tab2, tab3 = st.tabs(["Dashboard", "Ask Filings", "Sources"])


with tab1:
    st.header("Financial Metrics")

    annual_df, quarterly_df = load_metrics()

    st.subheader("Annual 10-K Metrics")
    st.dataframe(annual_df, use_container_width=True)

    metric = st.selectbox(
        "Choose annual metric",
        [
            "Revenue",
            "Gross Profit",
            "Operating Income",
            "Net Income",
            "Total Assets",
            "Total Debt",
            "Shareholders Equity",
            "Cash From Operations",
            "Gross Margin",
            "Operating Margin",
            "Net Margin",
            "Debt to Equity",
            "Revenue Growth"
        ]
    )

    fig = px.line(
        annual_df,
        x="Year",
        y=metric,
        color="Company",
        markers=True,
        title=f"{metric} over time"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Quarterly 10-Q Metrics")
    st.dataframe(quarterly_df, use_container_width=True)

    q_metric = st.selectbox(
        "Choose quarterly metric",
        [
            "Revenue",
            "Gross Profit",
            "Operating Income",
            "Net Income",
            "Total Assets",
            "Total Debt",
            "Shareholders Equity",
            "Cash From Operations",
            "Gross Margin",
            "Operating Margin",
            "Net Margin",
            "Debt to Equity"
        ]
    )

    q_fig = px.bar(
        quarterly_df,
        x="Company",
        y=q_metric,
        color="Company",
        title=f"{q_metric} for Quarterly 10-Q"
    )

    st.plotly_chart(q_fig, use_container_width=True)


with tab2:
    st.header("Ask a Question About the Filings")

    question = st.text_input(
        "Question",
        placeholder="Example: Why did AEO's operating income change in 2025?"
    )

    if st.button("Ask") and question:
        with st.spinner("Retrieving filings and generating answer..."):
            result = rag.answer_question(question)

        st.subheader("Answer")
        st.write(result["answer"])

        st.subheader("Agentic Self-Check")
        st.write(result["verification"])

        st.subheader("Rewritten Retrieval Query")
        st.code(result["rewritten_query"])

        st.subheader("Retrieved Sources")
        for source in result["sources"]:
            with st.expander(
                f"{source['company']} {source['filing_type']} {source['year']} — "
                f"{source['filename']} p. {source['page']} | score {source['score']:.3f}"
            ):
                st.write(source["text"])


with tab3:
    st.header("Indexed Filing Chunks")

    st.write(f"Total chunks indexed: {len(indexer.chunks)}")

    companies = sorted(set(c["company"] for c in indexer.chunks))
    selected_company = st.selectbox("Filter by company", ["All"] + companies)

    filtered = indexer.chunks

    if selected_company != "All":
        filtered = [c for c in filtered if c["company"] == selected_company]

    for c in filtered[:50]:
        with st.expander(
            f"{c['company']} {c['filing_type']} {c['year']} — "
            f"{c['filename']} p. {c['page']}"
        ):
            st.write(c["text"][:1500])