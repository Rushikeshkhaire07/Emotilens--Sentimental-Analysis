from __future__ import annotations

import os
from dotenv import load_dotenv
import streamlit as st

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

st.set_page_config(
    page_icon=":material/psychology:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _page_home() -> None:
    from home import show_home

    def _handle_launch(target: str) -> None:
        target_page = _LAUNCH_MAP.get(target)
        if target_page is not None:
            st.switch_page(target_page)

    show_home(on_launch=_handle_launch)


def _page_text() -> None:
    from text_sentiment import TextSentimentModule

    TextSentimentModule().run()


def _page_image() -> None:
    from image_sentiment import ImageSentimentModule

    ImageSentimentModule().run()


def _page_twitter() -> None:
    from twitter_sentiment import TwitterSentimentModule

    TwitterSentimentModule().run()


def _page_whatsapp() -> None:
    from whatsapp_sentiment import WhatsAppSentimentModule

    WhatsAppSentimentModule().run()


home_page = st.Page(
    _page_home,
    title="Overview",
    icon=":material/home:",
    url_path="overview",
    default=True,
    help="Interactive EmotiLens hub with live mood preview, module launcher, and pipeline diagrams.",
)
text_page = st.Page(
    _page_text,
    title="Text Sentiment",
    icon=":material/edit_note:",
    url_path="text-sentiment",
    help="Analyze 7 emotions, key phrases, clarity, and communication style in text.",
)
image_page = st.Page(
    _page_image,
    title="Image Sentiment",
    icon=":material/face:",
    url_path="image-sentiment",
    help="Detect faces and classify facial expressions from uploads, samples, or webcam.",
)
twitter_page = st.Page(
    _page_twitter,
    title="X/Twitter Pulse",
    icon=":material/public:",
    url_path="twitter-pulse",
    help="Analyze public sentiment across demo social streams or live X API v2 queries.",
)
whatsapp_page = st.Page(
    _page_whatsapp,
    title="WhatsApp Telemetry",
    icon=":material/forum:",
    url_path="whatsapp-telemetry",
    help="Parse Android and iOS WhatsApp exports for activity timelines, emojis, and mood trends.",
)

_LAUNCH_MAP = {
    "text": text_page,
    "image": image_page,
    "twitter": twitter_page,
    "whatsapp": whatsapp_page,
}

active_page = st.navigation(
    {
        "": [home_page],
        "Analysis Modules": [text_page, image_page, twitter_page, whatsapp_page],
    },
    position="sidebar",
)

with st.sidebar:
    st.badge("EmotiLens v2.0", icon=":material/auto_awesome:", color="violet")
    st.caption(
        "Multimodal sentiment & emotion intelligence. Switch Light/Dark mode in Settings (top-right menu)."
    )

active_page.run()
