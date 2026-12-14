import streamlit as st

MODULES = {
    "Home": ":material/home:",
    "Text Sentiment": ":material/edit_note:",
    "Image Sentiment": ":material/face:",
    "X/Twitter Analysis": ":material/public:",
    "WhatsApp Chat Sentiment": ":material/forum:",
}


def setup_sidebar() -> str:
    """Render sidebar navigation for standalone compatibility."""
    st.sidebar.markdown("### :material/psychology: EmotiLens")
    st.sidebar.caption("Multimodal sentiment intelligence toolkit")

    options = list(MODULES.keys())
    selected = st.sidebar.selectbox(
        "Select analysis module",
        options=options,
        index=0,
        key="module_selector",
    )

    st.sidebar.badge("Interactive ECharts UI", icon=":material/auto_awesome:", color="violet")
    st.sidebar.caption("Switch light/dark appearance from the top-right Settings menu.")
    return selected


if __name__ == "__main__":
    st.set_page_config(page_title="EmotiLens Sidebar Preview", layout="wide")
    selected_module = setup_sidebar()
    st.write("Selected module:", selected_module)
