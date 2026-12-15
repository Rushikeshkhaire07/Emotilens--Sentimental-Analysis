# EmotiLens — Multimodal Sentiment Intelligence Toolkit

EmotiLens is an animated, interactive multi-modal Streamlit application for analyzing emotions and sentiment across:

- **Overview (`home.py` & `ui_components.py`)**: Interactive particle-canvas hero stage (Streamlit Custom Components v2), live mood palette preview, 1-click module launcher, and interactive pipeline diagrams.
- **Text Sentiment (`text_sentiment.py`)**: 7-emotion scoring (`j-hartmann/emotion-english-distilroberta-base`), `spaCy` POS breakdown, `YAKE` keyphrases, word cloud, and animated ECharts bar/radar/gauge charts.
- **Image Sentiment (`image_sentiment.py`)**: Multi-face detection (`MTCNN`), facial emotion inference (`DeepFace`), live camera capture, and interactive per-person ECharts breakdowns.
- **X/Twitter Pulse (`twitter_sentiment.py`)**: Curated offline demo datasets + live X API v2 recent search (`cardiffnlp/twitter-roberta-base-sentiment` with fast local TextBlob fallback), interactive donut filtering, and hourly trend charts.
- **WhatsApp Telemetry (`whatsapp_sentiment.py`)**: Android & iOS `.txt` chat parser, zoomable ECharts activity timelines, click-to-filter word frequencies, emoji analytics, and TextBlob mood trends.

## Emotilens Architecture

 <img width="1306" height="1034" alt="image" src="https://github.com/user-attachments/assets/9bc33d77-d5e6-4e15-b272-6689f14445ad" />


## System Workflow 

<img width="1246" height="698" alt="image" src="https://github.com/user-attachments/assets/f5f5fe29-4a48-406e-965d-5592c2ebd013" />


## Setup (Local)

Python **3.14** is supported (pinned in `runtime.txt`).

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your X/Twitter Bearer Token (only needed for Live X API v2 search):

```bash
cp .env.example .env
```

Run the main app (or any individual module file standalone):

```bash
streamlit run app.py
```

## Sample Assets

- `sample_chats/` includes Android (`team_demo_android.txt`) and iOS (`weekend_hike_ios.txt`) sample exports.
- `sample_images/` includes `college_friends_lounge.jpg` for instant facial emotion testing.

## Deployment Notes

- **Railway**: Configured via `railway.toml` and `Procfile` (health check on `/_stcore/health`). Set `TWITTER_BEARER_TOKEN` in service variables if using Live X API v2 search.
- **Streamlit Community Cloud**: Point to `app.py`, set Python to **3.14** (or **3.12+**), and add `TWITTER_BEARER_TOKEN` in **App Secrets** if needed.
- First-time inference downloads Hugging Face and DeepFace model weights; allow sufficient RAM (4 GB+ recommended if using all modules).
