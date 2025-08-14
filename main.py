"""Streamlit web application for GCSE English essay marking.

This app allows students to paste their essays and receive an indicative
grade broken down by assessment objective (AO1–AO4) together with
personalised feedback and an improved example paragraph.  Users can also
browse a knowledge pack summarising the exam boards’ mark schemes.

To run locally:

    pip install -r requirements.txt
    streamlit run app.py

The app requires no external API keys and will run on Streamlit’s free
Community Cloud.  All NLP operations are lightweight and executed locally.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pandas as pd
import streamlit as st

from src.rubric_loader import load_rubric, get_question_type
from src.scorer import EssayScorer
from src.feedback import generate_feedback
from src.next_level import improve_text
from src.highlight import compute_sentence_weights, to_html
from src.nlp_utils import download_nltk_resources


# Initialise NLTK resources at app start to avoid repeated downloads
download_nltk_resources()

# Cache the rubric loading to avoid reading the YAML on every run
@st.cache_data(show_spinner=False)
def _load_rubric() -> dict:
    data_path = Path(__file__).parent / "data" / "knowledge_pack.yaml"
    return load_rubric(str(data_path))


# Prepare the scoring engine
rubric_data = _load_rubric()
scorer = EssayScorer(rubric_data)


def main() -> None:
    """Entry point for the Streamlit app."""
    st.set_page_config(page_title="GCSE Essay Marker", layout="wide")
    st.title("GCSE English Essay Marking App")
    st.markdown(
        textwrap.dedent(
            """
            This tool provides **indicative** marks and personalised feedback for GCSE English essays.
            Select your exam board and question type, paste your essay below, and click **Mark my essay** to see how you perform across each assessment objective.  The feedback and next‑level rewrite are generated automatically and should be used as guidance rather than definitive grading.
            """
        )
    )

    # Sidebar navigation
    page = st.sidebar.radio("Navigate", ["Home", "Knowledge"])

    if page == "Knowledge":
        show_knowledge_pack()
        return

    # Home page: selection and marking
    boards = sorted(rubric_data.keys())
    selected_board = st.selectbox("Select exam board", boards, index=0, key="board_select")
    question_types = sorted(rubric_data[selected_board].keys())
    selected_qtype = st.selectbox("Select question type", question_types, index=0, key="qtype_select")

    st.text_area(
        "Optional: Enter the question prompt (e.g., extract text or essay title)",
        key="prompt_input",
        height=100,
    )
    essay_text = st.text_area(
        "Paste your essay here", "", key="essay_input", height=300
    )

    if st.button("Mark my essay", type="primary"):
        if not essay_text.strip():
            st.warning("Please enter your essay before clicking mark.")
            return
        # Score the essay
        results = scorer.score_essay(selected_board, selected_qtype, essay_text)
        rubric_section = get_question_type(rubric_data, selected_board, selected_qtype)

        # AO breakdown table
        ao_scores = results.get("ao_scores", {})
        ao_table = pd.DataFrame([
            {
                "AO": ao,
                "Band": score_info.get("band"),
                "Mark": score_info.get("mark"),
                "Justification": score_info.get("justification"),
            }
            for ao, score_info in ao_scores.items()
        ])

        st.subheader("Assessment Objective Breakdown")
        st.table(ao_table)
        st.markdown(
            f"**Overall band:** {results['overall_band']:.1f} &nbsp;&nbsp;&nbsp; **Total mark:** {results['overall_mark']:.1f}"
        )

        # Highlighted essay
        sentences, weights = compute_sentence_weights(essay_text)
        st.subheader("Highlighted Essay")
        highlight_html = to_html(sentences, weights)
        st.markdown(highlight_html, unsafe_allow_html=True)

        # Feedback generation
        feedback = generate_feedback(essay_text, results, rubric_section)
        with st.expander("Strengths", expanded=True):
            st.markdown(feedback["strengths"])  # may include quoted sentences
        with st.expander("Weaknesses", expanded=True):
            st.markdown(feedback["weaknesses"])  # short justification per AO
        with st.expander("Next steps", expanded=True):
            st.markdown(feedback["next_steps"])  # targeted advice
        with st.expander("SMART mini‑goals", expanded=False):
            st.markdown(feedback["mini_goals"])  # bullet list

        # Next level rewrite
        improved, annotations = improve_text(essay_text, results)
        with st.expander("Next‑level rewrite (example)"):
            st.markdown(improved)
            st.markdown("**Why it’s better**")
            st.markdown(annotations)

        # Download feedback
        feedback_report = [
            "Assessment Objective Breakdown:\n",
            ao_table.to_csv(index=False),
            f"\nOverall band: {results['overall_band']:.1f}\n",
            f"Total mark: {results['overall_mark']:.1f}\n\n",
            "Strengths:\n",
            feedback["strengths"],
            "\n\nWeaknesses:\n",
            feedback["weaknesses"],
            "\n\nNext steps:\n",
            feedback["next_steps"],
            "\n\nSMART mini‑goals:\n",
            feedback["mini_goals"],
            "\n\nNext‑level rewrite:\n",
            improved,
            "\n\nAnnotations:\n",
            annotations,
        ]
        feedback_str = "".join(feedback_report)
        st.download_button(
            label="Download feedback as text",
            data=feedback_str,
            file_name="essay_feedback.txt",
            mime="text/plain",
        )


def show_knowledge_pack() -> None:
    """Display the knowledge pack with rubrics and sources."""
    st.header("Knowledge Pack")
    st.markdown(
        """
        The knowledge pack summarises mark schemes for GCSE English Language and Literature across major UK exam boards.
        Each entry is paraphrased from official documentation and teacher guidance to stay within fair‑use limits.  Use this
        information to familiarise yourself with assessment objectives (AO1–AO4), band descriptors and high‑mark techniques.
        """
    )
    # Show the raw JSON for transparency
    st.subheader("Rubric summaries")
    # For readability, convert the rubric to JSON rather than YAML when displaying
    st.json(rubric_data)
    st.markdown(
        """
        \*Sources are provided inline within the YAML file and include direct links to official specifications and teaching
        resources.  See the repository’s **LEGAL.md** for more details on fair use and copyright compliance.
        """
    )


if __name__ == "__main__":
    main()
