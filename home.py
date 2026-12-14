from __future__ import annotations

from typing import Callable
import streamlit as st
from ui_components import render_hero_stage

_PIPELINE_SPECS = {
    "Text NLP": {
        "badge": "DistilRoBERTa + spaCy + YAKE",
        "summary": (
            "Scores 7 core emotions with Hugging Face transformers, extracts part-of-speech "
            "structure via spaCy, discovers weighted keyphrases with YAKE, and evaluates clarity "
            "and engagement metrics."
        ),
        "diagram": """
flowchart LR
    A[Input text or preset] --> B[DistilRoBERTa 7-Emotion Classifier]
    A --> C[spaCy POS & Sentence Parser]
    A --> D[YAKE Keyphrase Extractor]
    B --> E[Interactive ECharts Bar & Radar]
    C --> F[Clarity & Engagement Gauges]
    D --> G[Topic Badges & Word Cloud]
""",
        "alt": "Text sentiment pipeline from input text through DistilRoBERTa, spaCy, and YAKE to interactive ECharts dashboards",
    },
    "Image Vision": {
        "badge": "MTCNN + DeepFace + OpenCV",
        "summary": (
            "Detects multiple faces with MTCNN, crops and aligns each region in BGR order, "
            "runs DeepFace emotion recognition (and optional demographic inference), and renders "
            "interactive confidence distributions."
        ),
        "diagram": """
flowchart LR
    A[Upload, Sample, or Camera] --> B[EXIF Normalize & Resize]
    B --> C[MTCNN Multi-Face Detector]
    C --> D[DeepFace Emotion Inference]
    D --> E[Annotated Canvas & Face Grid]
    D --> F[ECharts Emotion Breakdown]
""",
        "alt": "Image sentiment pipeline from upload or camera through MTCNN face detection and DeepFace to interactive emotion charts",
    },
    "X/Twitter": {
        "badge": "X API v2 + Twitter-RoBERTa",
        "summary": (
            "Fetches recent posts via X API v2 (or loads curated offline demo topics), cleans "
            "mentions and URLs, classifies positive/neutral/negative sentiment with CardiffNLP "
            "RoBERTa, and tracks hourly activity."
        ),
        "diagram": """
flowchart LR
    A[Live X Search or Demo Dataset] --> B[Tweet Text Cleaner]
    B --> C[Twitter-RoBERTa Sentiment Model]
    C --> D[Interactive Sentiment Donut]
    C --> E[Hourly Stacked Activity Timeline]
    C --> F[Filterable Tweet Explorer]
""",
        "alt": "X/Twitter sentiment pipeline from live API or demo dataset through Twitter-RoBERTa to interactive sentiment charts and table",
    },
    "WhatsApp": {
        "badge": "Android/iOS Parser + TextBlob + Emoji",
        "summary": (
            "Auto-detects DD/MM or MM/DD Android and iOS chat exports, strips invisible Unicode "
            "marks, computes TextBlob polarity and emoji frequencies, and plots zoomable ECharts "
            "activity timelines."
        ),
        "diagram": """
flowchart LR
    A[WhatsApp .txt Export] --> B[Android / iOS Regex Parser]
    B --> C[Sender & Date Filter]
    C --> D[Zoomable Activity Timeline]
    C --> E[Emoji & Word Frequency Charts]
    C --> F[TextBlob Mood Pulse]
""",
        "alt": "WhatsApp chat analytics pipeline from exported text file through regex parser and filters to zoomable timelines and mood charts",
    },
}


def show_home(on_launch: Callable[[str], None] | None = None) -> None:
    """Render the interactive animated EmotiLens home workspace."""
    hero_result = render_hero_stage(key="home_hero_stage")

    launched = getattr(hero_result, "launch", None)
    if launched:
        if on_launch is not None:
            on_launch(launched)
        else:
            st.toast(
                f"Selected {launched} module — open it from the navigation sidebar.",
                icon=":material/arrow_forward:",
            )

    st.space("small")
    st.subheader("Why EmotiLens?", icon=":material/auto_awesome:")
    st.caption("Designed as an interactive, multimodal sentiment analysis workbench.")

    capabilities = [
        {
            "icon": ":material/hub:",
            "badge": "Multimodal",
            "color": "violet",
            "title": "Four analysis engines",
            "body": "Switch seamlessly between long-form text, multi-face photos, X/Twitter buzz, and WhatsApp chat exports.",
        },
        {
            "icon": ":material/bolt:",
            "badge": "Cached & Fast",
            "color": "green",
            "title": "Lazy model loading",
            "body": "Transformer, spaCy, and DeepFace pipelines cache in memory so repeat analyses respond rapidly.",
        },
        {
            "icon": ":material/monitoring:",
            "badge": "Interactive",
            "color": "blue",
            "title": "Animated ECharts dashboards",
            "body": "Click bars or slices to filter records, zoom across timelines, and toggle between light and dark themes.",
        },
    ]

    with st.grid(3, gap="medium"):
        for item in capabilities:
            with st.container(border=True, height="stretch"):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.markdown(f"**{item['icon']} {item['title']}**")
                    st.badge(item["badge"], color=item["color"])
                st.write(item["body"])

    st.space("small")
    st.subheader("Interactive pipeline architecture", icon=":material/account_tree:")

    selected_pipeline = st.segmented_control(
        "Inspect module pipeline",
        options=list(_PIPELINE_SPECS.keys()),
        default="Text NLP",
        selection_mode="single",
        key="home_pipeline_selector",
    )
    active_key = selected_pipeline or "Text NLP"
    spec = _PIPELINE_SPECS[active_key]

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**{active_key} workflow**")
            st.badge(spec["badge"], icon=":material/memory:", color="blue")
        st.write(spec["summary"])
        st.mermaid_chart(spec["diagram"], alt=spec["alt"], width="stretch")


if __name__ == "__main__":
    st.set_page_config(
        page_title="EmotiLens — Multimodal Sentiment Hub",
        page_icon=":material/psychology:",
        layout="wide",
    )
    show_home()
