from pathlib import Path

import streamlit as st

from database.db import init_db, save_paper, update_paper
from utils.config import UPLOADS_DIR, get_groq_api_key
from utils.groq_client import GroqClient
from utils.pdf_extractor import extract_text_from_pdf, truncate_text
from utils.recommendation_parser import (
    RECOMMENDATION_SECTIONS,
    empty_recommendations,
    recommendations_from_json,
    recommendations_to_json,
)


def init_session_state() -> None:
    defaults = {
        "paper_id": None,
        "filename": None,
        "file_path": None,
        "extracted_text": "",
        "short_summary": "",
        "medium_summary": "",
        "detailed_summary": "",
        "keywords": "",
        "main_topics": "",
        "conclusions": "",
        "recommendations": empty_recommendations(),
        "chat_history": [],
        "groq_client": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def get_groq_client() -> GroqClient | None:
    try:
        get_groq_api_key()
    except ValueError as exc:
        st.error(str(exc))
        return None
    if st.session_state.groq_client is None:
        st.session_state.groq_client = GroqClient()
    return st.session_state.groq_client


def save_uploaded_file(uploaded_file) -> str:
    file_path = UPLOADS_DIR / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return str(file_path)


def reset_paper_state() -> None:
    st.session_state.paper_id = None
    st.session_state.filename = None
    st.session_state.file_path = None
    st.session_state.extracted_text = ""
    st.session_state.short_summary = ""
    st.session_state.medium_summary = ""
    st.session_state.detailed_summary = ""
    st.session_state.keywords = ""
    st.session_state.main_topics = ""
    st.session_state.conclusions = ""
    st.session_state.recommendations = empty_recommendations()
    st.session_state.chat_history = []


def process_upload(uploaded_file) -> None:
    file_path = save_uploaded_file(uploaded_file)
    extracted_text = truncate_text(extract_text_from_pdf(file_path))

    if not extracted_text.strip():
        raise ValueError("No text could be extracted from this PDF.")

    paper_id = save_paper(
        filename=uploaded_file.name,
        file_path=file_path,
        extracted_text=extracted_text,
    )

    st.session_state.paper_id = paper_id
    st.session_state.filename = uploaded_file.name
    st.session_state.file_path = file_path
    st.session_state.extracted_text = extracted_text
    st.session_state.short_summary = ""
    st.session_state.medium_summary = ""
    st.session_state.detailed_summary = ""
    st.session_state.keywords = ""
    st.session_state.main_topics = ""
    st.session_state.conclusions = ""
    st.session_state.recommendations = empty_recommendations()
    st.session_state.chat_history = []


def persist_paper_fields(**fields) -> None:
    if st.session_state.paper_id is None:
        return
    update_paper(st.session_state.paper_id, **fields)


def build_summary_download() -> bytes:
    content = f"""Research Paper Summary
{'=' * 50}
File: {st.session_state.filename or 'Unknown'}

SHORT SUMMARY
{'-' * 50}
{st.session_state.short_summary or 'Not generated yet.'}

MEDIUM SUMMARY
{'-' * 50}
{st.session_state.medium_summary or 'Not generated yet.'}

DETAILED SUMMARY
{'-' * 50}
{st.session_state.detailed_summary or 'Not generated yet.'}

KEYWORDS
{'-' * 50}
{st.session_state.keywords or 'Not extracted yet.'}

MAIN TOPICS
{'-' * 50}
{st.session_state.main_topics or 'Not extracted yet.'}

CONCLUSIONS
{'-' * 50}
{st.session_state.conclusions or 'Not extracted yet.'}
"""
    return content.encode("utf-8")


def load_custom_css() -> None:
    st.markdown(
        """
        <style>
            .main-header {
                font-size: 2.2rem;
                font-weight: 700;
                color: #1f2937;
                margin-bottom: 0.25rem;
            }
            .sub-header {
                color: #6b7280;
                margin-bottom: 1.5rem;
            }
            .metric-card {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 1rem;
                border-radius: 12px;
                color: white;
                text-align: center;
            }
            .stButton > button {
                border-radius: 8px;
                font-weight: 600;
            }
            div[data-testid="stSidebar"] {
                background-color: #f8fafc;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def has_recommendations(recommendations: dict[str, str]) -> bool:
    """
    Returns True if at least one recommendation exists.
    """
    if not recommendations:
        return False

    return any(
        value is not None and str(value).strip() != ""
        for value in recommendations.values()
    )


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("# 📄 Paper Summarizer")
        st.markdown("Upload a PDF research paper and generate AI-powered summaries.")
        st.divider()
        st.markdown("**Features**")
        st.markdown("- PDF text extraction")
        st.markdown("- Short / Medium / Detailed summaries")
        st.markdown("- Keywords & topics extraction")
        st.markdown("- AI research recommendations")
        st.markdown("- Chat with your paper")
        st.markdown("- Summary history")
        st.divider()
        if st.session_state.filename:
            st.success(f"Loaded: **{st.session_state.filename}**")
            st.caption(f"Characters extracted: {len(st.session_state.extracted_text):,}")
        else:
            st.info("No paper uploaded yet.")


def render_upload_section() -> None:
    st.subheader("Upload Research Paper")
    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        help="Upload a research paper in PDF format.",
    )

    if uploaded_file is not None:
        if st.session_state.filename != uploaded_file.name:
            with st.spinner("Extracting text from PDF..."):
                try:
                    process_upload(uploaded_file)
                    st.success("PDF uploaded and text extracted successfully.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Failed to process PDF: {exc}")


def render_summary_section() -> None:
    if not st.session_state.extracted_text:
        st.info("Upload a PDF to generate summaries.")
        return

    st.subheader("Generate Summaries")
    col1, col2, col3, col4 = st.columns(4)
    client = get_groq_client()
    if client is None:
        return

    text = st.session_state.extracted_text

    with col1:
        if st.button("Short Summary", use_container_width=True):
            with st.spinner("Generating short summary..."):
                summary = client.generate_short_summary(text)
                st.session_state.short_summary = summary
                persist_paper_fields(short_summary=summary)
            st.rerun()

    with col2:
        if st.button("Medium Summary", use_container_width=True):
            with st.spinner("Generating medium summary..."):
                summary = client.generate_medium_summary(text)
                st.session_state.medium_summary = summary
                persist_paper_fields(medium_summary=summary)
            st.rerun()

    with col3:
        if st.button("Detailed Summary", use_container_width=True):
            with st.spinner("Generating detailed summary..."):
                summary = client.generate_detailed_summary(text)
                st.session_state.detailed_summary = summary
                persist_paper_fields(detailed_summary=summary)
            st.rerun()

    with col4:
        if st.button("Extract Insights", use_container_width=True):
            with st.spinner("Extracting keywords, topics, and conclusions..."):
                metadata = client.extract_metadata(text)
                st.session_state.keywords = metadata["keywords"]
                st.session_state.main_topics = metadata["main_topics"]
                st.session_state.conclusions = metadata["conclusions"]
                persist_paper_fields(
                    keywords=metadata["keywords"],
                    main_topics=metadata["main_topics"],
                    conclusions=metadata["conclusions"],
                )
            st.rerun()

    if any(
        [
            st.session_state.short_summary,
            st.session_state.medium_summary,
            st.session_state.detailed_summary,
        ]
    ):
        tab1, tab2, tab3 = st.tabs(["Short", "Medium", "Detailed"])
        with tab1:
            st.markdown(st.session_state.short_summary or "_Not generated yet._")
        with tab2:
            st.markdown(st.session_state.medium_summary or "_Not generated yet._")
        with tab3:
            st.markdown(st.session_state.detailed_summary or "_Not generated yet._")

        download_name = Path(st.session_state.filename or "summary").stem + "_summary.txt"
        st.download_button(
            label="Download Summary as TXT",
            data=build_summary_download(),
            file_name=download_name,
            mime="text/plain",
            use_container_width=True,
        )

    if any(
        [
            st.session_state.keywords,
            st.session_state.main_topics,
            st.session_state.conclusions,
        ]
    ):
        st.subheader("Extracted Insights")
        insight_col1, insight_col2, insight_col3 = st.columns(3)
        with insight_col1:
            st.markdown("**Keywords**")
            st.markdown(st.session_state.keywords or "_Not extracted yet._")
        with insight_col2:
            st.markdown("**Main Topics**")
            st.markdown(st.session_state.main_topics or "_Not extracted yet._")
        with insight_col3:
            st.markdown("**Important Conclusions**")
            st.markdown(st.session_state.conclusions or "_Not extracted yet._")


def render_recommendations_section() -> None:
    """Display AI-generated research recommendations for the uploaded paper."""
    st.subheader("Recommendations")
    if not st.session_state.extracted_text:
        st.info("Upload a PDF to generate research recommendations.")
        return

    client = get_groq_client()
    if client is None:
        return

    if st.button("Generate Recommendations", use_container_width=True, type="primary"):
        with st.spinner("Analyzing paper and generating recommendations..."):
            recommendations = client.generate_recommendations(st.session_state.extracted_text)
            st.session_state.recommendations = recommendations
            persist_paper_fields(recommendations=recommendations_to_json(recommendations))
        st.rerun()

    if not has_recommendations(st.session_state.recommendations):
        st.caption("Click the button above to get similar topics, datasets, models, and more.")
        return

    st.success("Recommendations generated successfully.")

    research_tabs = st.tabs(
        ["Research Direction", "Technical Resources", "Practical & Publishing"]
    )

    direction_keys = [
        "similar_research_topics",
        "future_research_directions",
        "suggested_improvements",
        "research_gaps",
    ]
    technical_keys = [
        "recommended_datasets",
        "recommended_ml_models",
        "recommended_dl_models",
        "recommended_evaluation_metrics",
        "suggested_programming_languages",
        "suggested_frameworks",
    ]
    practical_keys = [
        "practical_applications",
        "suggested_github_projects",
        "suggested_deployment_platforms",
        "recommended_journals",
    ]

    tab_groups = [
        (research_tabs[0], direction_keys),
        (research_tabs[1], technical_keys),
        (research_tabs[2], practical_keys),
    ]

    section_lookup = dict(RECOMMENDATION_SECTIONS)
    for tab, keys in tab_groups:
        with tab:
            for key in keys:
                with st.expander(section_lookup[key], expanded=False):
                    st.markdown(
                        st.session_state.recommendations.get(key) or "_Not available._"
                    )


def render_chat_section() -> None:
    st.subheader("Chat with Paper")
    if not st.session_state.extracted_text:
        st.info("Upload a PDF to start chatting about the paper.")
        return

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask a question about the uploaded paper...")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    client = get_groq_client()
                    if client is None:
                        return
                    answer = client.chat(
                        st.session_state.extracted_text,
                        question,
                        st.session_state.chat_history[:-1],
                    )
                except Exception as exc:
                    answer = f"Sorry, I could not generate a response: {exc}"
                st.markdown(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})


def main() -> None:
    st.set_page_config(
        page_title="AI Research Paper Summarizer",
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_db()
    init_session_state()
    load_custom_css()
    render_sidebar()

    st.markdown('<p class="main-header">AI Research Paper Summarizer</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Upload a research paper and get instant AI summaries, insights, and answers.</p>',
        unsafe_allow_html=True,
    )

    render_upload_section()
    st.divider()
    render_summary_section()
    st.divider()
    render_recommendations_section()
    st.divider()
    render_chat_section()


if __name__ == "__main__":
    main()
