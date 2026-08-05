from datetime import datetime
from pathlib import Path

import streamlit as st

from database.db import delete_paper, get_all_papers, get_paper, init_db
from utils.recommendation_parser import (
    RECOMMENDATION_SECTIONS,
    format_recommendations_text,
    recommendations_from_json,
)


def load_custom_css() -> None:
    st.markdown(
        """
        <style>
            .history-card {
                border: 1px solid #e5e7eb;
                border-radius: 12px;
                padding: 1rem;
                margin-bottom: 1rem;
                background-color: #ffffff;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_timestamp(value: str) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def render_paper_details(paper) -> None:
    st.markdown(f"### {paper['filename']}")
    st.caption(f"Saved on {format_timestamp(paper['created_at'])}")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Summaries", "Insights", "Recommendations", "Extracted Text", "Download"]
    )

    with tab1:
        st.markdown("**Short Summary**")
        st.markdown(paper["short_summary"] or "_Not available_")
        st.markdown("**Medium Summary**")
        st.markdown(paper["medium_summary"] or "_Not available_")
        st.markdown("**Detailed Summary**")
        st.markdown(paper["detailed_summary"] or "_Not available_")

    with tab2:
        st.markdown("**Keywords**")
        st.markdown(paper["keywords"] or "_Not available_")
        st.markdown("**Main Topics**")
        st.markdown(paper["main_topics"] or "_Not available_")
        st.markdown("**Conclusions**")
        st.markdown(paper["conclusions"] or "_Not available_")

    with tab3:
        recommendations = recommendations_from_json(paper["recommendations"])
        if any(value.strip() for value in recommendations.values()):
            for key, title in RECOMMENDATION_SECTIONS:
                with st.expander(title, expanded=False):
                    st.markdown(recommendations.get(key) or "_Not available_")
        else:
            st.info("No recommendations saved for this paper.")

    with tab4:
        preview = (paper["extracted_text"] or "")[:5000]
        st.text_area("Extracted text preview", preview, height=300, disabled=True)

    with tab5:
        recommendations = recommendations_from_json(paper["recommendations"])
        recommendations_block = ""
        if any(value.strip() for value in recommendations.values()):
            recommendations_block = (
                "\n\nAI RECOMMENDATIONS\n"
                + "-" * 50
                + "\n"
                + format_recommendations_text(recommendations)
            )
        content = f"""Research Paper Summary
{'=' * 50}
File: {paper['filename']}

SHORT SUMMARY
{'-' * 50}
{paper['short_summary'] or 'Not available.'}

MEDIUM SUMMARY
{'-' * 50}
{paper['medium_summary'] or 'Not available.'}

DETAILED SUMMARY
{'-' * 50}
{paper['detailed_summary'] or 'Not available.'}

KEYWORDS
{'-' * 50}
{paper['keywords'] or 'Not available.'}

MAIN TOPICS
{'-' * 50}
{paper['main_topics'] or 'Not available.'}

CONCLUSIONS
{'-' * 50}
{paper['conclusions'] or 'Not available.'}
{recommendations_block}
"""
        download_name = Path(paper["filename"]).stem + "_summary.txt"
        st.download_button(
            label="Download Summary as TXT",
            data=content.encode("utf-8"),
            file_name=download_name,
            mime="text/plain",
            use_container_width=True,
        )


def main() -> None:
    st.set_page_config(
        page_title="History | Paper Summarizer",
        page_icon="🕘",
        layout="wide",
    )
    init_db()
    load_custom_css()

    st.title("Summary History")
    st.markdown("Browse previously uploaded papers and their generated summaries.")

    papers = get_all_papers()
    if not papers:
        st.info("No papers saved yet. Upload a PDF on the home page to get started.")
        return

    paper_options = {
        f"{paper['filename']} ({format_timestamp(paper['created_at'])})": paper["id"]
        for paper in papers
    }

    selected_label = st.selectbox("Select a paper", list(paper_options.keys()))
    selected_id = paper_options[selected_label]
    paper = get_paper(selected_id)

    if paper is None:
        st.warning("Selected paper could not be found.")
        return

    render_paper_details(paper)

    st.divider()
    if st.button("Delete this record", type="secondary"):
        delete_paper(selected_id)
        st.success("Paper record deleted.")
        st.rerun()


if __name__ == "__main__":
    main()
