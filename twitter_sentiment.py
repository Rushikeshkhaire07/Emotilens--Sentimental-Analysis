from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import re
import pandas as pd
import requests
import streamlit as st

from ui_components import render_module_banner

LABEL_MAP = {
    "label_0": "negative",
    "label_1": "neutral",
    "label_2": "positive",
    "negative": "negative",
    "neutral": "neutral",
    "positive": "positive",
}

_PLACEHOLDER_TOKENS = {"your_twitter_bearer_token_here", "changeme", "none", "null"}

_DEMO_DATASETS = {
    "AI & Machine Learning": [
        ("2026-02-12T09:15:00Z", "Open-source multimodal models are making real-time sentiment analytics accessible to every student team! #AI #NLP"),
        ("2026-02-12T10:02:00Z", "Finally got transformer inference running under 80ms after caching model weights properly. Huge win!"),
        ("2026-02-12T10:44:00Z", "Worried about how fast synthetic media is outpacing verification tools right now. We need stronger safeguards."),
        ("2026-02-12T11:20:00Z", "Comparing RoBERTa vs DistilRoBERTa on noisy social posts — interesting precision tradeoffs in thread."),
        ("2026-02-12T12:05:00Z", "Honestly frustrated with API rate limits blocking academic NLP experiments. #DataScience"),
        ("2026-02-12T13:18:00Z", "Amazing demo at the university AI showcase today! Interactive dashboards beat static slides every time."),
        ("2026-02-12T14:30:00Z", "Benchmark notes: batch tokenization cut our pipeline latency by 42% on CPU."),
        ("2026-02-12T15:12:00Z", "Love seeing human-centered UI design paired with clean NLP evaluation metrics."),
        ("2026-02-12T16:40:00Z", "Wait — why did the model classify sarcasm as positive again? Still a tough edge case!"),
        ("2026-02-12T17:55:00Z", "Excited to publish our final year project architecture and open-source dataset this week!"),
        ("2026-02-12T18:22:00Z", "Scheduled maintenance notice for our inference cluster tonight at 02:00 UTC."),
        ("2026-02-12T19:08:00Z", "The new ECharts visualizations make emotion trends immediately obvious at a glance!"),
    ],
    "Climate Tech": [
        ("2026-02-12T08:10:00Z", "Grid-scale battery costs dropped another 18% this year — clean energy momentum is unstoppable!"),
        ("2026-02-12T09:40:00Z", "Severe heatwaves are straining older regional power networks again. Adaptation funding is overdue."),
        ("2026-02-12T11:05:00Z", "Quarterly solar microgrid report published for rural campuses across three regions."),
        ("2026-02-12T12:50:00Z", "Inspiring breakthrough in green steel manufacturing pilot — emissions fell dramatically!"),
        ("2026-02-12T14:15:00Z", "Disappointed by the permitting delays holding back offshore wind transmission lines."),
        ("2026-02-12T15:45:00Z", "Local transit electrification cut bus depot noise and particulate pollution noticeably."),
        ("2026-02-12T17:10:00Z", "Conference schedule for Sustainable Hardware Summit is now live."),
        ("2026-02-12T18:35:00Z", "So proud of the student engineers building low-cost air quality sensors!"),
    ],
    "Remote Work": [
        ("2026-02-12T09:00:00Z", "Zero commute mornings give me an extra hour to focus and exercise — best career shift ever!"),
        ("2026-02-12T10:30:00Z", "Back-to-back video calls all afternoon are exhausting. Async updates would save everyone time."),
        ("2026-02-12T12:15:00Z", "Updated team handbook on core collaboration hours across EST and IST timezones."),
        ("2026-02-12T14:00:00Z", "Loving our hybrid co-working Fridays — great balance of deep work and spontaneous whiteboarding."),
        ("2026-02-12T16:20:00Z", "Feeling disconnected from new teammates when onboarding happens purely over chat."),
        ("2026-02-12T17:45:00Z", "Shared our quarterly sprint retrospective template for distributed engineering teams."),
        ("2026-02-12T19:10:00Z", "Grateful for flexible hours that let me attend family events without stress!"),
    ],
}


_MODEL_ID = "cardiffnlp/twitter-roberta-base-sentiment"


def _is_hf_model_cached() -> bool:
    try:
        from huggingface_hub import try_to_load_from_cache

        cached = try_to_load_from_cache(_MODEL_ID, "pytorch_model.bin")
        if cached is not None and isinstance(cached, str):
            return True
        cached_st = try_to_load_from_cache(_MODEL_ID, "model.safetensors")
        return cached_st is not None and isinstance(cached_st, str)
    except Exception:
        return False


@st.cache_resource(show_spinner="Loading Twitter-RoBERTa sentiment model...")
def _load_twitter_sentiment_analyzer(allow_download: bool = True):
    from transformers import pipeline

    try:
        return pipeline("sentiment-analysis", model=_MODEL_ID, local_files_only=True), "CardiffNLP Twitter-RoBERTa"
    except Exception:
        pass

    if allow_download:
        try:
            return pipeline("sentiment-analysis", model=_MODEL_ID), "CardiffNLP Twitter-RoBERTa"
        except Exception:
            pass

    return None, "TextBlob Local Scorer"


@st.cache_resource
def _load_stopwords() -> set[str]:
    import nltk
    from nltk.corpus import stopwords

    try:
        return set(stopwords.words("english"))
    except LookupError:
        try:
            nltk.download("stopwords", quiet=True)
            return set(stopwords.words("english"))
        except Exception:
            return {
                "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
                "of", "with", "by", "is", "it", "this", "that", "i", "you", "we",
                "they", "are", "was", "were", "be", "have", "has", "had", "not",
            }


def _get_bearer_token() -> str | None:
    token = os.getenv("TWITTER_BEARER_TOKEN")
    if not token:
        try:
            token = st.secrets.get("TWITTER_BEARER_TOKEN")
        except Exception:
            token = None
    if not token:
        return None
    token = str(token).strip()
    if not token or token.lower() in _PLACEHOLDER_TOKENS:
        return None
    return token


class TwitterSentimentModule:
    def __init__(self) -> None:
        self.TWITTER_BEARER_TOKEN = _get_bearer_token()
        self.sentiment_analyzer = None
        self.model_name = "CardiffNLP Twitter-RoBERTa"
        self.stop_words = None

    def _ensure_models_loaded(self, allow_download: bool = False) -> None:
        if self.sentiment_analyzer is None:
            if allow_download or _is_hf_model_cached():
                self.sentiment_analyzer, self.model_name = _load_twitter_sentiment_analyzer(
                    allow_download=allow_download
                )
            else:
                self.model_name = "TextBlob Local Scorer"
        if self.stop_words is None:
            self.stop_words = _load_stopwords()

    def _clean_tweet(self, text: str) -> str:
        """Clean and preprocess tweet text while keeping hashtag words."""
        text = re.sub(r"http\S+", "", text)
        text = re.sub(r"@\w+", "", text)
        text = re.sub(r"#(\w+)", r"\1", text)
        text = re.sub(r"[^\w\s.,!?]", "", text)
        text = text.lower()
        return " ".join(text.split()).strip()

    def _score_sentiment(self, text: str) -> tuple[str, float]:
        if not text:
            return "neutral", 0.5
        if self.sentiment_analyzer is not None:
            try:
                result = self.sentiment_analyzer(text, truncation=True, max_length=512)[0]
                raw_label = result["label"].lower()
                return LABEL_MAP.get(raw_label, "neutral"), float(result.get("score", 0.5))
            except Exception as exc:
                st.error(f"Error analyzing sentiment: {exc}")
                return "neutral", 0.5

        from textblob import TextBlob

        polarity = float(TextBlob(text).sentiment.polarity)
        if polarity > 0.05:
            return "positive", min(0.95, 0.55 + polarity * 0.45)
        if polarity < -0.05:
            return "negative", min(0.95, 0.55 + abs(polarity) * 0.45)
        return "neutral", 0.65

    def run(self) -> None:
        render_module_banner(
            title="X / Twitter Social Pulse",
            subtitle="Track public conversation polarity, hourly momentum, and trending terms with Twitter-RoBERTa.",
            badge="SOCIAL · CardiffNLP RoBERTa",
            tag="Demo Mode + Live X API v2",
            accent="#0B84E5",
            tint="rgba(11, 132, 229, 0.16)",
            key="twitter_module_banner",
        )

        with st.expander("About this module", icon=":material/info:"):
            st.markdown(
                """
                - **Offline-ready demo datasets:** Test instantly on curated social streams without needing a paid X API key.
                - **Live X API v2 recent search:** Set `TWITTER_BEARER_TOKEN` in `.env` or deployment secrets to query live posts.
                - **Interactive filtering:** Click any sentiment slice in the donut chart to filter the tweet explorer table.
                """
            )

        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                source_mode = st.segmented_control(
                    "Data source",
                    options=["Demo dataset", "Live X API v2"],
                    default="Demo dataset",
                    selection_mode="single",
                    key="twitter_source_mode",
                )
                use_transformer = st.toggle(
                    "Use CardiffNLP Transformer",
                    value=_is_hf_model_cached() or bool(os.getenv("RAILWAY_ENVIRONMENT")),
                    help="Uses cardiffnlp/twitter-roberta-base-sentiment (~500 MB download on first run). When off, uses the fast local TextBlob scorer.",
                    key="twitter_use_transformer",
                )

            mode = source_mode or "Demo dataset"

            if mode == "Demo dataset":
                with st.container(horizontal=True, vertical_alignment="bottom"):
                    demo_topic = st.selectbox(
                        "Choose sample topic stream",
                        options=list(_DEMO_DATASETS.keys()),
                        key="twitter_demo_topic",
                    )
                    analyze_demo = st.button(
                        "Analyze demo stream",
                        type="primary",
                        icon=":material/bolt:",
                        key="twitter_demo_btn",
                    )
                if analyze_demo:
                    raw_tweets = [
                        {"created_at": ts, "text": txt}
                        for ts, txt in _DEMO_DATASETS[demo_topic]
                    ]
                    self._run_and_store(
                        raw_tweets,
                        f"Demo: {demo_topic}",
                        allow_download=bool(use_transformer),
                    )
            else:
                if not self.TWITTER_BEARER_TOKEN:
                    st.warning(
                        "`TWITTER_BEARER_TOKEN` is not configured. Switch to **Demo dataset** above or add a valid X API v2 bearer token to `.env` / secrets.",
                        title="X API credentials required for live search",
                        icon=":material/key:",
                    )
                else:
                    with st.container(horizontal=True, vertical_alignment="bottom"):
                        topic = st.text_input("Search query", value="AI", key="twitter_live_topic")
                        num_tweets = st.slider(
                            "Tweets to fetch", min_value=10, max_value=50, value=20, key="twitter_live_count"
                        )
                        analyze_live = st.button(
                            "Fetch & analyze tweets",
                            type="primary",
                            icon=":material/search:",
                            key="twitter_live_btn",
                        )
                    if analyze_live:
                        if not topic.strip():
                            st.warning("Enter a search topic first.")
                        else:
                            with st.spinner("Fetching recent posts from X API v2..."):
                                tweets = self._fetch_tweets(topic.strip(), num_tweets)
                            if tweets:
                                self._run_and_store(
                                    tweets,
                                    f"Live: {topic.strip()}",
                                    allow_download=bool(use_transformer),
                                )
                            elif tweets is not None:
                                st.warning("No recent posts matched that query.")

        stored = st.session_state.get("twitter_analysis_df")
        stored_label = st.session_state.get("twitter_analysis_label", "")
        if stored is not None and not stored.empty:
            st.space("small")
            self._process_and_display(stored, stored_label)
        else:
            st.info("Click **Analyze demo stream** (or run a live search) to populate the dashboard.")

    def _run_and_store(
        self, tweets: list[dict], label: str, *, allow_download: bool = False
    ) -> None:
        with st.status("Scoring tweets...", expanded=False) as status:
            self._ensure_models_loaded(allow_download=allow_download)
            df = pd.DataFrame(tweets)
            df["raw_text"] = df["text"]
            df["text"] = df["text"].apply(self._clean_tweet)
            scored = df["text"].apply(self._score_sentiment)
            df["sentiment"] = [s[0] for s in scored]
            df["confidence"] = [round(s[1] * 100, 1) for s in scored]
            st.session_state["twitter_analysis_df"] = df
            st.session_state["twitter_analysis_label"] = f"{label} · {self.model_name}"
            status.update(label=f"Scored {len(df)} posts ({label})", state="complete")

    def _fetch_tweets(self, topic: str, num_tweets: int) -> list[dict] | None:
        headers = {"Authorization": f"Bearer {self.TWITTER_BEARER_TOKEN}"}
        start_time = (datetime.now(timezone.utc) - timedelta(days=6, hours=23)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        params = {
            "query": f"{topic} -is:retweet",
            "max_results": num_tweets,
            "tweet.fields": "created_at,public_metrics",
            "start_time": start_time,
        }
        try:
            response = requests.get(
                "https://api.twitter.com/2/tweets/search/recent",
                headers=headers,
                params=params,
                timeout=15,
            )
            if response.status_code == 200:
                return response.json().get("data", [])
            st.error(f"X API error ({response.status_code}): {response.text}")
            return None
        except requests.RequestException as exc:
            st.error(f"Connection error: {exc}")
            return None

    def _process_and_display(self, df: pd.DataFrame, label: str) -> None:
        self._ensure_models_loaded()
        pos_count = int((df["sentiment"] == "positive").sum())
        neu_count = int((df["sentiment"] == "neutral").sum())
        neg_count = int((df["sentiment"] == "negative").sum())
        avg_conf = float(df["confidence"].mean())

        st.caption(f"Showing results for **{label}**")
        with st.grid(4, gap="medium"):
            st.metric("Posts analyzed", len(df), border=True, height="stretch")
            st.metric(
                "Positive",
                pos_count,
                f"{pos_count / len(df) * 100:.0f}% share",
                border=True,
                height="stretch",
            )
            st.metric(
                "Negative",
                neg_count,
                f"{neg_count / len(df) * 100:.0f}% share",
                border=True,
                height="stretch",
            )
            st.metric(
                "Avg confidence",
                f"{avg_conf:.1f}%",
                f"{neu_count} neutral posts",
                border=True,
                height="stretch",
            )

        st.space("small")
        tab1, tab2, tab3 = st.tabs(
            ["Sentiment & Word Cloud", "Hourly Trends", "Tweet Explorer"],
            on_change="rerun",
        )

        selected_sentiment: str | None = None

        if tab1.open:
            with tab1:
                c1, c2 = st.columns(2, gap="medium")
                with c1:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Sentiment distribution**")
                        st.caption("Click a slice to filter the Tweet Explorer tab.")
                        counts_df = (
                            df["sentiment"]
                            .value_counts()
                            .rename_axis("Sentiment")
                            .reset_index(name="Count")
                        )
                        counts_df["Sentiment"] = counts_df["Sentiment"].str.capitalize()
                        donut_event = st.echarts_chart(
                            {
                                "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
                                "legend": {"bottom": 0},
                                "dataset": {"source": counts_df},
                                "series": [
                                    {
                                        "type": "pie",
                                        "radius": ["44%", "72%"],
                                        "center": ["50%", "44%"],
                                        "selectedMode": "single",
                                        "encode": {"itemName": "Sentiment", "value": "Count"},
                                    }
                                ],
                            },
                            height=320,
                            on_select="rerun",
                            key="twitter_sentiment_donut",
                            alt="Donut chart of positive, neutral, and negative tweet counts",
                        )
                        sel = [
                            idx
                            for grp in getattr(donut_event.selection, "selected", [])
                            for idx in grp.get("data_indices", [])
                        ]
                        if sel:
                            selected_sentiment = str(counts_df.iloc[sel[0]]["Sentiment"]).lower()
                            st.badge(
                                f"Filtered: {selected_sentiment.capitalize()}",
                                icon=":material/filter_alt:",
                                color="blue",
                            )
                with c2:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Social keyword cloud**")
                        text = " ".join(t for t in df["text"] if t).strip()
                        if text:
                            try:
                                from wordcloud import WordCloud

                                is_dark = getattr(st.context.theme, "type", "light") == "dark"
                                wc = WordCloud(
                                    width=800,
                                    height=420,
                                    background_color="#141724" if is_dark else "#FFFFFF",
                                    colormap="cool" if is_dark else "viridis",
                                    stopwords=self.stop_words,
                                ).generate(text)
                                st.image(
                                    wc.to_array(),
                                    width="stretch",
                                    alt="Word cloud of common keywords across the analyzed tweets",
                                )
                            except ValueError:
                                st.caption("Not enough non-stopword terms for a word cloud.")
                        else:
                            st.caption("No text available for word cloud.")

        if tab2.open:
            with tab2:
                if "created_at" in df.columns:
                    temp = df.copy()
                    temp["created_at"] = pd.to_datetime(temp["created_at"])
                    temp["hour"] = temp["created_at"].dt.hour.astype(str).str.zfill(2) + ":00"
                    hourly = (
                        temp.groupby(["hour", "sentiment"])
                        .size()
                        .unstack(fill_value=0)
                        .reindex(columns=["positive", "neutral", "negative"], fill_value=0)
                        .reset_index()
                        .sort_values("hour")
                    )
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "axis"},
                            "legend": {"top": 0},
                            "dataZoom": [{"type": "inside"}, {"type": "slider"}],
                            "dataset": {"source": hourly},
                            "xAxis": {"type": "category"},
                            "yAxis": {"type": "value", "name": "Tweets"},
                            "series": [
                                {"type": "bar", "name": "Positive", "stack": "total", "encode": {"x": "hour", "y": "positive"}},
                                {"type": "bar", "name": "Neutral", "stack": "total", "encode": {"x": "hour", "y": "neutral"}},
                                {"type": "bar", "name": "Negative", "stack": "total", "encode": {"x": "hour", "y": "negative"}},
                            ],
                        },
                        height=360,
                        key="twitter_hourly_chart",
                        alt="Stacked hourly bar chart of positive, neutral, and negative tweet activity",
                    )
                else:
                    st.caption("Timestamp metadata unavailable for hourly trends.")

        if tab3.open:
            with tab3:
                view_df = df[df["sentiment"] == selected_sentiment] if selected_sentiment else df
                display_cols = [
                    c for c in ("created_at", "raw_text", "sentiment", "confidence") if c in view_df.columns
                ]
                st.dataframe(
                    view_df[display_cols],
                    column_config={
                        "created_at": st.column_config.TextColumn("Timestamp"),
                        "raw_text": st.column_config.TextColumn("Post content", width="large"),
                        "sentiment": st.column_config.TextColumn("Sentiment"),
                        "confidence": st.column_config.ProgressColumn(
                            "Confidence", min_value=0, max_value=100, format="%.1f%%"
                        ),
                    },
                    hide_index=True,
                    alt="Analyzed tweets with sentiment predictions and model confidence scores",
                )


def main() -> None:
    st.set_page_config(
        page_title="EmotiLens — X/Twitter Sentiment",
        page_icon=":material/public:",
        layout="wide",
    )
    TwitterSentimentModule().run()


if __name__ == "__main__":
    main()
