from __future__ import annotations

from collections import Counter
import streamlit as st

from ui_components import render_module_banner

_SAMPLE_PRESETS = {
    "Product launch": (
        "We finally shipped EmotiLens 2.0 today and the response from early testers has been incredible! "
        "Seeing real-time emotion charts animate smoothly on screen makes every late night worth it. "
        "What feature should we showcase first during tomorrow's live demo?"
    ),
    "Critical feedback": (
        "I am really frustrated with how slow the legacy dashboard feels when uploading large files. "
        "Repeated timeouts during peak hours waste valuable team time and hurt confidence in the tool. "
        "Please prioritize performance profiling and clearer loading indicators!"
    ),
    "Keynote opener": (
        "Imagine walking into a room and instantly understanding not just what people say, "
        "but how they truly feel. Today we bridge human expression and machine intelligence "
        "with clarity, empathy, and measurable insight."
    ),
    "Mixed review": (
        "The new visual analytics look sleek and the interactive filters are surprisingly intuitive, "
        "though the initial model warm-up still takes a few seconds longer than expected. "
        "Overall, it is a promising step forward for our research workflow."
    ),
}

_EMOTION_EMOJIS = {
    "anger": "😠",
    "disgust": "🤢",
    "fear": "😨",
    "joy": "😄",
    "neutral": "😐",
    "sadness": "😢",
    "surprise": "😲",
}

_EMOTION_INSIGHTS = {
    "joy": "creates a positive, uplifting tone that encourages reader buy-in.",
    "sadness": "evokes empathy and signals vulnerability or disappointment.",
    "anger": "conveys strong urgency, dissatisfaction, or firm conviction.",
    "fear": "highlights perceived risks, uncertainty, or caution.",
    "disgust": "expresses sharp disapproval or aversion toward an experience.",
    "surprise": "captures attention and signals unexpected developments.",
    "neutral": "maintains balanced, objective, matter-of-fact framing.",
}


@st.cache_resource(show_spinner="Loading DistilRoBERTa emotion model...")
def _load_emotion_classifier():
    from transformers import pipeline

    model_id = "j-hartmann/emotion-english-distilroberta-base"
    try:
        return pipeline(
            "text-classification",
            model=model_id,
            top_k=None,
            local_files_only=True,
        )
    except Exception:
        return pipeline(
            "text-classification",
            model=model_id,
            top_k=None,
        )


@st.cache_resource(show_spinner="Loading spaCy English model...")
def _load_spacy_model():
    import spacy

    try:
        return spacy.load("en_core_web_sm")
    except OSError as exc:
        raise RuntimeError(
            "spaCy model 'en_core_web_sm' is not installed. "
            "Install it via requirements.txt or run: python -m spacy download en_core_web_sm"
        ) from exc


@st.cache_resource
def _load_keyword_extractor():
    import yake

    return yake.KeywordExtractor(
        lan="en",
        n=3,
        dedupLim=0.3,
        top=8,
        features=None,
    )


@st.cache_data(max_entries=64, show_spinner=False)
def _run_text_pipeline(text: str) -> dict:
    classifier = _load_emotion_classifier()
    nlp = _load_spacy_model()
    kw_extractor = _load_keyword_extractor()

    raw_emotions = classifier(text, truncation=True, max_length=512)
    emotions = (
        raw_emotions[0]
        if raw_emotions and isinstance(raw_emotions[0], list)
        else raw_emotions
    )
    emotions_sorted = sorted(emotions, key=lambda item: item["score"], reverse=True)

    doc = nlp(text)
    words = [tok.text for tok in doc if not tok.is_punct and not tok.is_space]
    sentences = list(doc.sents)

    if sentences:
        avg_sent_len = sum(
            len([tok for tok in sent if not tok.is_punct and not tok.is_space])
            for sent in sentences
        ) / len(sentences)
    else:
        avg_sent_len = 0.0

    questions = sum(1 for sent in sentences if sent.text.strip().endswith("?"))
    exclamations = sum(1 for sent in sentences if sent.text.strip().endswith("!"))
    personal_pronouns = sum(
        1
        for tok in doc
        if tok.pos_ == "PRON" and tok.text.lower() in {"i", "we", "you"}
    )
    engagement_score = min((questions + exclamations) * 20 + personal_pronouns * 10, 100)

    pos_counts = Counter(tok.pos_ for tok in doc)
    repeated_words = [
        word
        for word, count in Counter(
            tok.text.lower()
            for tok in doc
            if not tok.is_stop and not tok.is_punct and not tok.is_space
        ).items()
        if count > 2
    ]

    style_markers = {
        "Direct": sum(1 for sent in sentences if len(sent.text.split()) < 15),
        "Descriptive": sum(1 for tok in doc if tok.pos_ == "ADJ"),
        "Active": sum(1 for tok in doc if tok.pos_ == "VERB"),
        "Personal": personal_pronouns,
    }

    keywords = [
        (kw, round((1.0 - float(score)) * 100, 1))
        for kw, score in kw_extractor.extract_keywords(text)
        if (1.0 - float(score)) * 100 > 25
    ]

    return {
        "emotions": [
            {"emotion": e["label"].capitalize(), "key": e["label"].lower(), "score": float(e["score"])}
            for e in emotions_sorted
        ],
        "words": words,
        "num_words": len(words),
        "num_sentences": len(sentences),
        "avg_sent_len": round(avg_sent_len, 1),
        "questions": questions,
        "exclamations": exclamations,
        "personal_pronouns": personal_pronouns,
        "engagement_score": engagement_score,
        "pos_counts": dict(pos_counts),
        "repeated_words": repeated_words,
        "style_markers": style_markers,
        "keywords": keywords,
    }


def _apply_preset() -> None:
    choice = st.session_state.get("text_preset_pills")
    if choice and choice in _SAMPLE_PRESETS:
        preset_text = _SAMPLE_PRESETS[choice]
        st.session_state["text_sentiment_input"] = preset_text
        st.session_state["text_active_query"] = preset_text


class TextSentimentModule:
    def run(self) -> None:
        render_module_banner(
            title="Text Sentiment & Tone Studio",
            subtitle="Explore 7-emotion classification, linguistic structure, clarity, and audience engagement.",
            badge="NLP · DistilRoBERTa + spaCy",
            tag="Interactive Radar & Bars",
            accent="#5B5BD6",
            tint="rgba(91, 91, 214, 0.16)",
            key="text_module_banner",
        )

        with st.expander("About this module", icon=":material/info:"):
            st.markdown(
                """
                - **Emotional layers:** Scores 7 emotions (`joy`, `anger`, `sadness`, `fear`, `surprise`, `disgust`, `neutral`).
                - **Linguistic telemetry:** Extracts parts of speech, sentence length clarity, and repetition hints via `spaCy`.
                - **Topic & engagement signals:** Surfaces key phrases via `YAKE` and measures interactive cues.
                """
            )

        st.session_state.setdefault("text_sentiment_input", _SAMPLE_PRESETS["Product launch"])
        st.session_state.setdefault("text_active_query", "")

        st.pills(
            "Load a sample preset",
            options=list(_SAMPLE_PRESETS.keys()),
            key="text_preset_pills",
            on_change=_apply_preset,
            help="Click any preset to populate and analyze sample text immediately.",
        )

        with st.form("text_analysis_form", border=True):
            text_input = st.text_area(
                "Text to analyze",
                height=150,
                max_chars=5000,
                key="text_sentiment_input",
                placeholder="Paste an email, product review, speech excerpt, or survey response...",
            )
            with st.container(horizontal=True, vertical_alignment="center"):
                submitted = st.form_submit_button(
                    "Analyze text",
                    type="primary",
                    icon=":material/analytics:",
                    width="stretch",
                )

        if submitted:
            if text_input.strip():
                st.session_state["text_active_query"] = text_input.strip()
            else:
                st.warning("Enter some text before running analysis.", icon=":material/warning:")
                return

        active_text = st.session_state.get("text_active_query", "").strip()
        if not active_text:
            st.info(
                "Pick a sample preset above or paste your own text and click **Analyze text**.",
                icon=":material/lightbulb:",
            )
            return

        with st.skeleton(height=420):
            self.analyze_text(active_text)

    def analyze_text(self, text: str) -> None:
        import pandas as pd

        result = _run_text_pipeline(text)
        emotions = result["emotions"]
        if not emotions:
            st.error("Unable to classify emotions for this text.")
            return

        top = emotions[0]
        top_key = top["key"]
        top_emoji = _EMOTION_EMOJIS.get(top_key, "😐")

        if result["avg_sent_len"] < 15:
            clarity_level = "Very clear"
            clarity_note = "Concise sentence structure that reads smoothly."
        elif result["avg_sent_len"] < 25:
            clarity_level = "Balanced"
            clarity_note = "Well-paced sentences balancing detail and readability."
        else:
            clarity_level = "Complex"
            clarity_note = "Longer sentences detected — splitting dense clauses can improve scanability."

        # KPI summary row
        with st.grid(4, gap="medium"):
            st.metric(
                "Dominant emotion",
                f"{top['emotion']} {top_emoji}",
                f"{top['score'] * 100:.1f}% confidence",
                border=True,
                height="stretch",
            )
            st.metric(
                "Word count",
                f"{result['num_words']:,}",
                f"{result['num_sentences']} sentences",
                border=True,
                height="stretch",
            )
            st.metric(
                "Clarity level",
                clarity_level,
                f"{result['avg_sent_len']} words / sentence",
                border=True,
                height="stretch",
            )
            st.metric(
                "Engagement score",
                f"{result['engagement_score']}%",
                "Interactive tone" if result["engagement_score"] >= 50 else "Informative tone",
                border=True,
                height="stretch",
            )

        st.space("small")

        # Interactive ECharts row: Bar + Radar
        emotion_df = pd.DataFrame(
            {
                "Emotion": [e["emotion"] for e in emotions],
                "Confidence": [round(e["score"] * 100, 1) for e in emotions],
            }
        )

        col_bar, col_radar = st.columns(2, gap="medium")
        with col_bar:
            with st.container(border=True, height="stretch"):
                st.markdown("**Emotion confidence ranking**")
                st.caption("Click any bar to inspect how that emotional signal shapes your message.")
                bar_event = st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
                        "grid": {"left": "18%", "right": "10%", "top": 18, "bottom": 28},
                        "dataset": {"source": emotion_df},
                        "xAxis": {"type": "value", "max": 100, "axisLabel": {"formatter": "{value}%"}},
                        "yAxis": {"type": "category", "inverse": True},
                        "series": [
                            {
                                "type": "bar",
                                "name": "Confidence",
                                "selectedMode": "single",
                                "encode": {"x": "Confidence", "y": "Emotion"},
                                "label": {"show": True, "position": "right", "formatter": "{@[1]}%"},
                            }
                        ],
                    },
                    height=310,
                    on_select="rerun",
                    key="text_emotion_bar_chart",
                    alt=f"Horizontal bar chart of emotion scores led by {top['emotion']} at {top['score']*100:.1f}%",
                )

                selected_rows = [
                    idx
                    for group in getattr(bar_event.selection, "selected", [])
                    for idx in group.get("data_indices", [])
                ]
                if selected_rows:
                    picked = emotions[selected_rows[0]]
                    st.info(
                        f"**{picked['emotion']} ({picked['score']*100:.1f}%):** "
                        f"{_EMOTION_INSIGHTS.get(picked['key'], 'Shapes message tone.')}",
                        icon=":material/insights:",
                    )

        with col_radar:
            with st.container(border=True, height="stretch"):
                st.markdown("**7-emotion radar fingerprint**")
                st.caption("Visualizes the emotional balance across all seven classes.")
                radar_indicators = [{"name": e["emotion"], "max": 100} for e in emotions]
                radar_values = [round(e["score"] * 100, 1) for e in emotions]
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "item"},
                        "radar": {
                            "indicator": radar_indicators,
                            "radius": "66%",
                        },
                        "series": [
                            {
                                "type": "radar",
                                "data": [{"value": radar_values, "name": "Emotion profile (%)"}],
                                "areaStyle": {"opacity": 0.25},
                            }
                        ],
                    },
                    height=310,
                    key="text_emotion_radar_chart",
                    alt=f"Radar profile across 7 emotions peaking on {top['emotion']}",
                )

        st.space("small")
        st.subheader("Detailed linguistic breakdown", icon=":material/manage_search:")

        tabs = st.tabs(
            [
                "Topics & Word Cloud",
                "Word Usage",
                "Clarity & Style",
                "Engagement & Takeaways",
            ],
            on_change="rerun",
        )

        if tabs[0].open:
            with tabs[0]:
                t_col1, t_col2 = st.columns([1, 1.3], gap="medium")
                with t_col1:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Key topics extracted (YAKE)**")
                        if result["keywords"]:
                            for kw, relevance in result["keywords"]:
                                with st.container(horizontal=True, vertical_alignment="center"):
                                    st.markdown(f"- **{kw}**")
                                    st.badge(f"{relevance:.0f}% match", color="violet")
                        else:
                            st.caption("No prominent multi-word keyphrases crossed the threshold.")
                with t_col2:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Word cloud**")
                        if result["words"]:
                            try:
                                from wordcloud import WordCloud

                                is_dark = getattr(st.context.theme, "type", "light") == "dark"
                                bg_color = "#141724" if is_dark else "#FFFFFF"
                                colormap = "cool" if is_dark else "viridis"
                                wc = WordCloud(
                                    width=800,
                                    height=380,
                                    background_color=bg_color,
                                    colormap=colormap,
                                    max_words=100,
                                ).generate(" ".join(result["words"]))
                                st.image(
                                    wc.to_array(),
                                    width="stretch",
                                    alt="Word cloud highlighting the most frequent words in the analyzed text",
                                )
                            except ValueError:
                                st.caption("Not enough meaningful words to render a word cloud.")
                        else:
                            st.caption("No words detected to build a word cloud.")

        if tabs[1].open:
            with tabs[1]:
                friendly_names = {
                    "NOUN": "Nouns (Entities)",
                    "VERB": "Verbs (Actions)",
                    "ADJ": "Adjectives (Descriptors)",
                    "ADV": "Adverbs (Modifiers)",
                    "PRON": "Pronouns",
                }
                pos_rows = [
                    {"Category": label, "Count": result["pos_counts"][tag]}
                    for tag, label in friendly_names.items()
                    if result["pos_counts"].get(tag, 0) > 0
                ]
                if pos_rows:
                    pos_df = pd.DataFrame(pos_rows)
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
                            "legend": {"bottom": 0},
                            "dataset": {"source": pos_df},
                            "series": [
                                {
                                    "type": "pie",
                                    "radius": ["44%", "72%"],
                                    "center": ["50%", "45%"],
                                    "label": {"formatter": "{b}: {d}%"},
                                    "encode": {"itemName": "Category", "value": "Count"},
                                }
                            ],
                        },
                        height=340,
                        key="text_pos_donut",
                        alt="Donut chart showing parts-of-speech distribution across nouns, verbs, adjectives, adverbs, and pronouns",
                    )
                else:
                    st.caption("Not enough parts-of-speech tokens detected to render distribution.")

        if tabs[2].open:
            with tabs[2]:
                c_col1, c_col2 = st.columns(2, gap="medium")
                with c_col1:
                    with st.container(border=True, height="stretch"):
                        st.markdown(f"**Message clarity: {clarity_level}**")
                        st.write(clarity_note)
                        if result["repeated_words"]:
                            st.markdown("**Frequently repeated terms:**")
                            st.caption(", ".join(result["repeated_words"][:12]))
                        else:
                            st.caption("Good lexical variety — no non-stopword terms repeated excessively.")
                with c_col2:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Communication style mix**")
                        style_markers = result["style_markers"]
                        dominant_style = max(style_markers.items(), key=lambda x: x[1])[0]
                        st.badge(f"Primary: {dominant_style}", icon=":material/style:", color="blue")
                        style_df = pd.DataFrame(
                            {
                                "Style": list(style_markers.keys()),
                                "Signals": list(style_markers.values()),
                            }
                        )
                        st.echarts_chart(
                            {
                                "tooltip": {"trigger": "axis"},
                                "dataset": {"source": style_df},
                                "xAxis": {"type": "category"},
                                "yAxis": {"type": "value"},
                                "series": [{"type": "bar", "encode": {"x": "Style", "y": "Signals"}}],
                            },
                            height=240,
                            key="text_style_bar",
                            alt=f"Bar chart of communication style signals led by {dominant_style}",
                        )

        if tabs[3].open:
            with tabs[3]:
                e_col1, e_col2 = st.columns([1, 1.3], gap="medium")
                with e_col1:
                    with st.container(border=True, height="stretch"):
                        st.echarts_chart(
                            {
                                "series": [
                                    {
                                        "type": "gauge",
                                        "progress": {"show": True, "width": 14},
                                        "axisLine": {"lineStyle": {"width": 14}},
                                        "axisTick": {"show": False},
                                        "splitLine": {"length": 10},
                                        "detail": {"valueAnimation": True, "formatter": "{value}%", "fontSize": 22},
                                        "data": [{"value": result["engagement_score"], "name": "Engagement"}],
                                    }
                                ]
                            },
                            height=280,
                            key="text_engagement_gauge",
                            alt=f"Engagement gauge showing {result['engagement_score']}% interactive engagement",
                        )
                with e_col2:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Actionable takeaways**")
                        st.markdown(
                            f"- **Emotional tone:** Strong `{top_key}` ({top['score']*100:.1f}%) "
                            f"{_EMOTION_INSIGHTS.get(top_key, 'shapes the tone.')}"
                        )
                        st.markdown(f"- **Questions & emphasis:** {result['questions']} questions, {result['exclamations']} exclamations, {result['personal_pronouns']} personal pronouns.")
                        if result["engagement_score"] > 70:
                            st.markdown("- **Audience hook:** Highly engaging — keeps readers actively involved.")
                        elif result["engagement_score"] > 40:
                            st.markdown("- **Audience hook:** Moderate engagement — adding a direct question could boost response.")
                        else:
                            st.markdown("- **Audience hook:** Informative framing — consider personal pronouns or a call to action if persuasion is the goal.")


def main() -> None:
    st.set_page_config(
        page_title="EmotiLens — Text Sentiment",
        page_icon=":material/edit_note:",
        layout="wide",
    )
    TextSentimentModule().run()


if __name__ == "__main__":
    main()
