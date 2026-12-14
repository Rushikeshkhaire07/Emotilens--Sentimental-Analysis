from __future__ import annotations

from collections import Counter
from datetime import datetime
from io import BytesIO
import os
import re
import emoji
import pandas as pd
import streamlit as st

from ui_components import render_module_banner

_WHATSAPP_PATTERNS = [
    # Android: 22/02/25, 5:47 pm - Sender: Message  (also supports 24h & 4-digit year)
    re.compile(
        r"^(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}),\s*"
        r"(\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:am|pm|AM|PM))?)\s*[-–]\s*([^:]+):\s*(.*)$"
    ),
    # iOS: [22/02/25, 5:47:12 PM] Sender: Message
    re.compile(
        r"^\[(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}),\s*"
        r"(\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:am|pm|AM|PM))?)\]\s*([^:]+):\s*(.*)$"
    ),
]

_SYSTEM_TIMESTAMP_RE = re.compile(
    r"^(?:\[)?\d{1,2}[/-]\d{1,2}[/-]\d{2,4},\s*\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:am|pm|AM|PM))?(?:\]|\s*[-–])"
)

_DMY_FORMATS = ("%d/%m/%y", "%d/%m/%Y", "%d-%m-%y", "%d-%m-%Y")
_MDY_FORMATS = ("%m/%d/%y", "%m/%d/%Y", "%m-%d-%y", "%m-%d-%Y")
_TIME_FORMATS = ("%I:%M %p", "%I:%M:%S %p", "%H:%M", "%H:%M:%S")

_MEDIA_MARKERS = (
    "<media omitted>",
    "image omitted",
    "video omitted",
    "audio omitted",
    "sticker omitted",
    "document omitted",
    "gif omitted",
    "contact card omitted",
)

_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by",
    "is", "it", "this", "that", "i", "you", "we", "they", "media", "omitted", "image",
}


def _infer_date_formats(date_strings: list[str]) -> tuple[str, ...]:
    """Infer whether dates in a chat export are DD/MM or MM/DD."""
    first_gt_12 = False
    second_gt_12 = False
    for ds in date_strings:
        parts = re.split(r"[/-]", ds.strip())
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            p0, p1 = int(parts[0]), int(parts[1])
            if p0 > 12:
                first_gt_12 = True
            if p1 > 12:
                second_gt_12 = True
    if second_gt_12 and not first_gt_12:
        return _MDY_FORMATS + _DMY_FORMATS
    return _DMY_FORMATS + _MDY_FORMATS


def _parse_whatsapp_datetime(
    date_str: str, time_str: str, date_formats: tuple[str, ...]
) -> datetime | None:
    date_str = date_str.strip()
    time_str = " ".join(time_str.strip().split()).upper()
    for dfmt in date_formats:
        for tfmt in _TIME_FORMATS:
            try:
                return datetime.strptime(f"{date_str} {time_str}", f"{dfmt} {tfmt}")
            except ValueError:
                continue
    return None


class WhatsAppSentimentModule:
    def run(self) -> None:
        render_module_banner(
            title="WhatsApp Chat Telemetry & Mood Pulse",
            subtitle="Parse Android & iOS exports for activity patterns, emoji dynamics, keyword drill-downs, and sentiment trends.",
            badge="TELEMETRY · TextBlob + Emoji",
            tag="Zoomable ECharts",
            accent="#16A34A",
            tint="rgba(22, 163, 74, 0.16)",
            key="whatsapp_module_banner",
        )

        with st.expander("About this module", icon=":material/info:"):
            st.markdown(
                """
                - **Android & iOS export support:** Automatically detects `DD/MM` vs `MM/DD` date formats and cleans invisible Unicode markers.
                - **Zoomable activity charts:** Drag the timeline slider or scroll to zoom into busy days and bursts.
                - **Click-to-inspect keywords:** Click any bar in the Top Words chart to inspect the matching chat messages.
                """
            )

        with st.container(border=True):
            input_method = st.segmented_control(
                "Chat source",
                options=["Sample chats", "Upload chat"],
                default="Sample chats",
                selection_mode="single",
                key="whatsapp_source_mode",
            )

            mode = input_method or "Sample chats"
            uploaded_file = None

            if mode == "Upload chat":
                uploaded_file = st.file_uploader(
                    "Upload exported WhatsApp chat (.txt)",
                    type=["txt"],
                    key="whatsapp_file_uploader",
                )
            else:
                sample_path = os.path.join(
                    os.path.dirname(os.path.abspath(__file__)), "sample_chats"
                )
                sample_files = (
                    sorted(f for f in os.listdir(sample_path) if f.lower().endswith(".txt"))
                    if os.path.exists(sample_path)
                    else []
                )
                if sample_files:
                    selected_sample = st.selectbox(
                        "Select a sample chat export",
                        sample_files,
                        key="whatsapp_sample_selector",
                    )
                    if selected_sample:
                        with open(
                            os.path.join(sample_path, selected_sample), "r", encoding="utf-8"
                        ) as f:
                            content = f.read()
                        uploaded_file = BytesIO(content.encode("utf-8"))
                else:
                    st.warning("No sample chat files found in `sample_chats/`. Upload a `.txt` export instead.")

        if not uploaded_file:
            st.info("Choose a sample chat or upload an exported `.txt` chat file to begin.")
            return

        df = self.parse_chat(uploaded_file)
        if df is None or df.empty:
            return

        unique_senders = df["sender"].unique().tolist()
        chat_sig = f"{len(df)}:{','.join(unique_senders)}"
        if st.session_state.get("whatsapp_last_chat_sig") != chat_sig:
            st.session_state["whatsapp_last_chat_sig"] = chat_sig
            st.session_state["whatsapp_sender_filter"] = unique_senders

        with st.container(border=True):
            sender_filter = st.multiselect(
                "Filter participants",
                options=unique_senders,
                key="whatsapp_sender_filter",
            )
        if not sender_filter:
            st.warning("Select at least one participant to display insights.")
            return

        filtered_df = df[df["sender"].isin(sender_filter)].copy()
        self.display_insights(filtered_df)

    def parse_chat(self, uploaded_file) -> pd.DataFrame | None:
        try:
            raw = uploaded_file.read()
            if isinstance(raw, bytes):
                try:
                    content = raw.decode("utf-8-sig")
                except UnicodeDecodeError:
                    content = raw.decode("cp1252", errors="replace")
            else:
                content = raw
        except Exception as exc:
            st.error(f"Error reading file: {exc}")
            return None

        content = (
            content.replace("\u202f", " ")
            .replace("\u00a0", " ")
            .replace("\u200e", "")
            .replace("\u200f", "")
            .replace("\ufeff", "")
        )

        raw_entries: list[dict] = []
        url_regex = re.compile(r"https?://\S+")

        for line in content.splitlines():
            cleaned_line = line.lstrip()
            matched = None
            for pattern in _WHATSAPP_PATTERNS:
                matched = pattern.match(cleaned_line)
                if matched:
                    break

            if matched:
                date_str, time_str, sender, message = matched.groups()
                raw_entries.append(
                    {
                        "date_str": date_str,
                        "time_str": time_str,
                        "sender": sender.strip(),
                        "message": message,
                    }
                )
            elif _SYSTEM_TIMESTAMP_RE.match(cleaned_line):
                continue
            elif raw_entries and line.strip():
                raw_entries[-1]["message"] += " " + line.strip()

        date_formats = _infer_date_formats([e["date_str"] for e in raw_entries])

        data: list[dict] = []
        for entry in raw_entries:
            dt = _parse_whatsapp_datetime(entry["date_str"], entry["time_str"], date_formats)
            if dt is None:
                continue
            message = entry["message"]
            msg_lower = message.lower()
            data.append(
                {
                    "datetime": dt,
                    "sender": entry["sender"],
                    "message": message,
                    "words": len(message.split()),
                    "media": any(marker in msg_lower for marker in _MEDIA_MARKERS),
                    "links": len(url_regex.findall(message)),
                }
            )

        if not data:
            st.error(
                "No chat messages found. Ensure the file is a standard exported WhatsApp `.txt` chat."
            )
            return None

        return pd.DataFrame(data)

    def display_insights(self, df: pd.DataFrame) -> None:
        df = df.copy()
        df["date"] = df["datetime"].dt.date
        daily_counts = df.groupby("date").size().tolist()

        with st.grid(4, gap="medium"):
            st.metric(
                "Total messages",
                f"{len(df):,}",
                f"{df['sender'].nunique()} participants",
                chart_data=daily_counts if len(daily_counts) > 1 else None,
                chart_type="area",
                border=True,
                height="stretch",
            )
            st.metric(
                "Total words",
                f"{int(df['words'].sum()):,}",
                f"{df['words'].mean():.1f} avg / msg",
                border=True,
                height="stretch",
            )
            st.metric(
                "Media shared",
                int(df["media"].sum()),
                f"{df['media'].mean() * 100:.1f}% of msgs",
                border=True,
                height="stretch",
            )
            st.metric(
                "Links shared",
                int(df["links"].sum()),
                "Shared URLs",
                border=True,
                height="stretch",
            )

        st.space("small")

        tabs = st.tabs(
            ["Activity & Participants", "Words & Emojis", "Sentiment & Mood Pulse"],
            on_change="rerun",
        )

        if tabs[0].open:
            with tabs[0]:
                granularity = st.segmented_control(
                    "Timeline granularity",
                    options=["Daily", "Monthly"],
                    default="Daily",
                    selection_mode="single",
                    key="wa_timeline_granularity",
                )
                with st.container(border=True):
                    if granularity == "Monthly":
                        df["period"] = df["datetime"].dt.to_period("M").astype(str)
                    else:
                        df["period"] = df["datetime"].dt.date.astype(str)

                    timeline_df = (
                        df.groupby("period")
                        .size()
                        .reset_index(name="Messages")
                        .sort_values("period")
                    )
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "axis"},
                            "dataZoom": [{"type": "inside"}, {"type": "slider"}],
                            "dataset": {"source": timeline_df},
                            "xAxis": {"type": "category"},
                            "yAxis": {"type": "value", "name": "Messages"},
                            "series": [
                                {
                                    "type": "line",
                                    "smooth": True,
                                    "areaStyle": {"opacity": 0.22},
                                    "encode": {"x": "period", "y": "Messages"},
                                }
                            ],
                        },
                        height=330,
                        key="wa_activity_timeline",
                        alt=f"{granularity or 'Daily'} WhatsApp message activity timeline",
                    )

                c_day, c_sender = st.columns(2, gap="medium")
                with c_day:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Most active day of week**")
                        df["day_of_week"] = df["datetime"].dt.day_name()
                        day_order = [
                            "Monday", "Tuesday", "Wednesday", "Thursday",
                            "Friday", "Saturday", "Sunday",
                        ]
                        day_df = (
                            df.groupby("day_of_week")
                            .size()
                            .reindex(day_order, fill_value=0)
                            .reset_index(name="Messages")
                        )
                        st.echarts_chart(
                            {
                                "tooltip": {"trigger": "axis"},
                                "dataset": {"source": day_df},
                                "xAxis": {"type": "category", "axisLabel": {"rotate": 25}},
                                "yAxis": {"type": "value"},
                                "series": [
                                    {"type": "bar", "encode": {"x": "day_of_week", "y": "Messages"}}
                                ],
                            },
                            height=290,
                            key="wa_busy_day",
                            alt="Message volume by day of the week",
                        )

                with c_sender:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Participant message share**")
                        sender_df = (
                            df["sender"]
                            .value_counts()
                            .head(10)
                            .rename_axis("Participant")
                            .reset_index(name="Messages")
                        )
                        st.echarts_chart(
                            {
                                "tooltip": {"trigger": "axis"},
                                "grid": {"left": "24%", "right": "8%", "top": 18, "bottom": 28},
                                "dataset": {"source": sender_df},
                                "xAxis": {"type": "value"},
                                "yAxis": {"type": "category", "inverse": True},
                                "series": [
                                    {"type": "bar", "encode": {"x": "Messages", "y": "Participant"}}
                                ],
                            },
                            height=290,
                            key="wa_sender_share",
                            alt="Horizontal bar chart of message counts per participant",
                        )

        if tabs[1].open:
            with tabs[1]:
                non_media_messages = df.loc[~df["media"], "message"]
                words = " ".join(non_media_messages).lower().split()
                filtered_words = [re.sub(r"[^\w]", "", w) for w in words]
                filtered_words = [w for w in filtered_words if w and w not in _STOP_WORDS]

                c_words, c_wc = st.columns(2, gap="medium")
                with c_words:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Top 15 most common words**")
                        st.caption("Click any word bar to view messages containing that word.")
                        if filtered_words:
                            top_15 = Counter(filtered_words).most_common(15)
                            words_df = pd.DataFrame(top_15, columns=["Word", "Count"])
                            word_event = st.echarts_chart(
                                {
                                    "tooltip": {"trigger": "axis"},
                                    "grid": {"left": "24%", "right": "10%", "top": 14, "bottom": 26},
                                    "dataset": {"source": words_df},
                                    "xAxis": {"type": "value"},
                                    "yAxis": {"type": "category", "inverse": True},
                                    "series": [
                                        {
                                            "type": "bar",
                                            "selectedMode": "single",
                                            "encode": {"x": "Count", "y": "Word"},
                                        }
                                    ],
                                },
                                height=340,
                                on_select="rerun",
                                key="wa_top_words_bar",
                                alt="Top 15 most frequent words in the selected chat messages",
                            )
                            sel_w = [
                                idx
                                for grp in getattr(word_event.selection, "selected", [])
                                for idx in grp.get("data_indices", [])
                            ]
                            if sel_w:
                                chosen_word = str(words_df.iloc[sel_w[0]]["Word"])
                                matches = df[
                                    df["message"].str.contains(rf"\b{re.escape(chosen_word)}\b", case=False, regex=True)
                                ][["datetime", "sender", "message"]].head(5)
                                st.markdown(f"**Messages mentioning `{chosen_word}`:**")
                                st.dataframe(
                                    matches,
                                    hide_index=True,
                                    alt=f"Sample messages mentioning {chosen_word}",
                                )
                        else:
                            st.caption("No meaningful words available.")

                with c_wc:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Conversation word cloud**")
                        if filtered_words:
                            try:
                                from wordcloud import WordCloud

                                is_dark = getattr(st.context.theme, "type", "light") == "dark"
                                wc = WordCloud(
                                    width=800,
                                    height=440,
                                    background_color="#141724" if is_dark else "#FFFFFF",
                                    colormap="cool" if is_dark else "viridis",
                                ).generate(" ".join(filtered_words))
                                st.image(
                                    wc.to_array(),
                                    width="stretch",
                                    alt="Word cloud of common vocabulary in the selected WhatsApp chat",
                                )
                            except ValueError:
                                st.caption("Not enough meaningful words to render a word cloud.")
                        else:
                            st.caption("No meaningful words available for word cloud.")

                st.space("small")
                all_text = "".join(df["message"])
                emoji_tokens = [item["emoji"] for item in emoji.emoji_list(all_text)]
                emoji_counts = Counter(emoji_tokens)
                if emoji_counts:
                    emoji_df = (
                        pd.DataFrame.from_dict(emoji_counts, orient="index", columns=["Count"])
                        .reset_index()
                        .rename(columns={"index": "Emoji"})
                        .sort_values("Count", ascending=False)
                        .head(10)
                    )
                    e1, e2 = st.columns([1, 1.4], gap="medium")
                    with e1:
                        with st.container(border=True, height="stretch"):
                            st.markdown("**Top emojis**")
                            st.dataframe(
                                emoji_df,
                                hide_index=True,
                                alt="Top 10 emojis ranked by frequency in the chat",
                            )
                    with e2:
                        with st.container(border=True, height="stretch"):
                            st.markdown("**Emoji share**")
                            st.echarts_chart(
                                {
                                    "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
                                    "legend": {"bottom": 0},
                                    "dataset": {"source": emoji_df},
                                    "series": [
                                        {
                                            "type": "pie",
                                            "radius": ["42%", "70%"],
                                            "center": ["50%", "44%"],
                                            "encode": {"itemName": "Emoji", "value": "Count"},
                                        }
                                    ],
                                },
                                height=300,
                                key="wa_emoji_donut",
                                alt="Donut chart of top emojis used in the conversation",
                            )
                else:
                    st.caption("No emojis detected in the selected messages.")

        if tabs[2].open:
            with tabs[2]:
                from textblob import TextBlob

                def categorize_sentiment(score: float) -> str:
                    if score > 0.05:
                        return "Positive"
                    if score < -0.05:
                        return "Negative"
                    return "Neutral"

                df["sentiment"] = df.apply(
                    lambda row: 0.0 if row["media"] else TextBlob(row["message"]).sentiment.polarity,
                    axis=1,
                )
                df["sentiment_category"] = df["sentiment"].apply(categorize_sentiment)

                overall_sentiment = float(df["sentiment"].mean())
                mood_index = round((overall_sentiment + 1.0) * 50.0, 1)
                if overall_sentiment > 0.05:
                    mood_label, mood_color = "Positive 😄", "green"
                elif overall_sentiment < -0.05:
                    mood_label, mood_color = "Negative 😞", "red"
                else:
                    mood_label, mood_color = "Neutral 😐", "gray"

                s1, s2 = st.columns([1.2, 1], gap="medium")
                with s1:
                    with st.container(border=True, height="stretch"):
                        st.markdown("**Message sentiment distribution**")
                        sent_df = (
                            df["sentiment_category"]
                            .value_counts()
                            .rename_axis("Sentiment")
                            .reset_index(name="Messages")
                        )
                        st.echarts_chart(
                            {
                                "tooltip": {"trigger": "axis"},
                                "dataset": {"source": sent_df},
                                "xAxis": {"type": "category"},
                                "yAxis": {"type": "value"},
                                "series": [
                                    {
                                        "type": "bar",
                                        "encode": {"x": "Sentiment", "y": "Messages"},
                                        "label": {"show": True, "position": "top"},
                                    }
                                ],
                            },
                            height=280,
                            key="wa_sentiment_bar",
                            alt="Bar chart of positive, neutral, and negative message counts",
                        )

                with s2:
                    with st.container(border=True, height="stretch"):
                        with st.container(horizontal=True, vertical_alignment="center"):
                            st.markdown("**Overall mood gauge**")
                            st.badge(mood_label, color=mood_color)
                        st.echarts_chart(
                            {
                                "series": [
                                    {
                                        "type": "gauge",
                                        "min": 0,
                                        "max": 100,
                                        "progress": {"show": True, "width": 12},
                                        "axisLine": {"lineStyle": {"width": 12}},
                                        "detail": {"valueAnimation": True, "formatter": "{value}/100", "fontSize": 20},
                                        "data": [{"value": mood_index, "name": "Mood Index"}],
                                    }
                                ]
                            },
                            height=260,
                            key="wa_mood_gauge",
                            alt=f"Mood index gauge showing {mood_index} out of 100 ({mood_label})",
                        )

                with st.container(border=True):
                    st.markdown("**Sentiment trend over time**")
                    daily_mood = (
                        df.groupby("date")["sentiment"]
                        .mean()
                        .round(3)
                        .reset_index(name="AvgPolarity")
                        .sort_values("date")
                    )
                    daily_mood["date"] = daily_mood["date"].astype(str)
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "axis"},
                            "dataset": {"source": daily_mood},
                            "xAxis": {"type": "category"},
                            "yAxis": {"type": "value", "min": -1, "max": 1, "name": "Polarity"},
                            "series": [
                                {
                                    "type": "line",
                                    "smooth": True,
                                    "encode": {"x": "date", "y": "AvgPolarity"},
                                    "markLine": {"data": [{"yAxis": 0}]},
                                }
                            ],
                        },
                        height=280,
                        key="wa_mood_timeline",
                        alt="Line chart showing average daily sentiment polarity across the chat",
                    )


def main() -> None:
    st.set_page_config(
        page_title="EmotiLens — WhatsApp Chat Sentiment",
        page_icon=":material/forum:",
        layout="wide",
    )
    WhatsAppSentimentModule().run()


if __name__ == "__main__":
    main()
