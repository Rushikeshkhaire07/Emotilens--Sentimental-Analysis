from __future__ import annotations

import gc
import os
import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps, UnidentifiedImageError
import streamlit as st

from ui_components import render_module_banner

_EMOTION_COLORS = {
    "angry": "#EF4444",
    "disgust": "#A855F7",
    "fear": "#38BDF8",
    "happy": "#22C55E",
    "sad": "#6366F1",
    "surprise": "#F59E0B",
    "neutral": "#94A3B8",
}

_EMOTION_BADGE_COLORS = {
    "angry": "red",
    "disgust": "violet",
    "fear": "blue",
    "happy": "green",
    "sad": "blue",
    "surprise": "orange",
    "neutral": "gray",
}


@st.cache_resource(show_spinner="Loading MTCNN face detector...")
def _load_face_detector():
    from mtcnn import MTCNN

    return MTCNN()


@st.cache_resource(show_spinner="Loading DeepFace emotion engine...")
def _load_deepface():
    from deepface import DeepFace

    return DeepFace


class ImageSentimentModule:
    def __init__(self) -> None:
        self.emotion_colors = _EMOTION_COLORS
        self.detector = None

    def detect_faces(self, img: np.ndarray) -> list[tuple[int, int, int, int]]:
        """Detect faces using MTCNN and clamp bounding boxes to image bounds."""
        if self.detector is None:
            self.detector = _load_face_detector()
        img_h, img_w = img.shape[:2]
        faces = self.detector.detect_faces(img)
        valid_boxes: list[tuple[int, int, int, int]] = []
        for face in faces:
            x, y, w, h = (int(v) for v in face["box"])
            x1 = max(0, x)
            y1 = max(0, y)
            x2 = min(img_w, x + w)
            y2 = min(img_h, y + h)
            if x2 > x1 and y2 > y1:
                valid_boxes.append((x1, y1, x2 - x1, y2 - y1))
        return valid_boxes

    def analyze_faces(
        self,
        img_rgb: np.ndarray,
        faces: list[tuple[int, int, int, int]],
        include_demographics: bool = False,
    ) -> tuple[list[dict], Exception | None]:
        DeepFace = _load_deepface()
        actions = ["emotion", "age", "gender", "race"] if include_demographics else ["emotion"]
        results: list[dict] = []
        last_error: Exception | None = None
        for x, y, w, h in faces:
            try:
                face_rgb = img_rgb[y : y + h, x : x + w]
                if face_rgb.size == 0:
                    continue
                # DeepFace expects NumPy image arrays in BGR channel order
                face_bgr = cv2.cvtColor(face_rgb, cv2.COLOR_RGB2BGR)
                analysis = DeepFace.analyze(
                    img_path=face_bgr,
                    actions=actions,
                    detector_backend="skip",
                    enforce_detection=False,
                    silent=True,
                )
                if isinstance(analysis, list):
                    analysis = analysis[0]
                analysis["region"] = {"x": x, "y": y, "w": w, "h": h}
                if include_demographics and "gender" in analysis:
                    analysis["dominant_gender"] = max(
                        analysis["gender"], key=analysis["gender"].get
                    )
                if include_demographics and "race" in analysis:
                    analysis["dominant_race"] = max(
                        analysis["race"], key=analysis["race"].get
                    )
                results.append(analysis)
            except Exception as exc:
                last_error = exc
                continue
        gc.collect()
        return results, last_error

    def draw_faces(self, img: np.ndarray, results: list[dict]) -> np.ndarray:
        """Draw crisp labeled bounding boxes on detected faces."""
        img_draw = img.copy()
        for idx, face in enumerate(results):
            region = face["region"]
            x, y, w, h = region["x"], region["y"], region["w"], region["h"]
            emotion = max(face["emotion"], key=face["emotion"].get)
            hex_color = self.emotion_colors.get(emotion, "#94A3B8").lstrip("#")
            color = tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
            cv2.rectangle(img_draw, (x, y), (x + w, y + h), color, 3)
            label = f"Person {idx + 1}: {emotion.capitalize()}"
            label_y = max(24, y - 10)
            cv2.putText(
                img_draw,
                label,
                (x, label_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2,
                cv2.LINE_AA,
            )
        return img_draw

    def get_age_range(self, age: float | int) -> str:
        base = (int(age) // 5) * 5
        return f"{base}-{base + 5}"

    def _load_rgb_image(self, source, max_dim: int = 1024) -> np.ndarray:
        img = ImageOps.exif_transpose(Image.open(source)).convert("RGB")
        if max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        return np.array(img, dtype=np.uint8)

    def _render_emotion_charts(self, results: list[dict]) -> None:
        emotions_data: dict[str, float] = {}
        for face in results:
            for emotion, score in face["emotion"].items():
                emotions_data[emotion] = emotions_data.get(emotion, 0.0) + float(score) / len(results)

        emo_df = pd.DataFrame(
            {
                "Emotion": [k.capitalize() for k in emotions_data.keys()],
                "Confidence": [round(v, 1) for v in emotions_data.values()],
            }
        ).sort_values("Confidence", ascending=False, ignore_index=True)

        col_bar, col_radar = st.columns(2, gap="medium")
        with col_bar:
            with st.container(border=True, height="stretch"):
                st.markdown("**Group emotion distribution**")
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
                        "grid": {"left": "14%", "right": "8%", "top": 20, "bottom": 30},
                        "dataset": {"source": emo_df},
                        "xAxis": {"type": "category"},
                        "yAxis": {"type": "value", "max": 100, "axisLabel": {"formatter": "{value}%"}},
                        "series": [
                            {
                                "type": "bar",
                                "name": "Average confidence",
                                "encode": {"x": "Emotion", "y": "Confidence"},
                                "label": {"show": True, "position": "top", "formatter": "{@[1]}%"},
                            }
                        ],
                    },
                    height=310,
                    key="image_emotion_bar",
                    alt=f"Average facial emotion confidence across {len(results)} detected faces, led by {emo_df.iloc[0]['Emotion']}",
                )

        with col_radar:
            with st.container(border=True, height="stretch"):
                st.markdown("**Per-person emotion radar**")
                emotion_keys = list(results[0]["emotion"].keys())
                indicators = [{"name": e.capitalize(), "max": 100} for e in emotion_keys]
                series_data = [
                    {
                        "name": f"Person {idx + 1}",
                        "value": [round(float(face["emotion"].get(e, 0.0)), 1) for e in emotion_keys],
                    }
                    for idx, face in enumerate(results[:5])
                ]
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "item"},
                        "legend": {"bottom": 0},
                        "radar": {"indicator": indicators, "radius": "62%"},
                        "series": [
                            {
                                "type": "radar",
                                "data": series_data,
                                "areaStyle": {"opacity": 0.16},
                            }
                        ],
                    },
                    height=310,
                    key="image_emotion_radar",
                    alt="Radar chart comparing facial emotion profiles across detected people",
                )

    def _render_demographics(self, results: list[dict]) -> None:
        st.subheader("Demographic estimates", icon=":material/group:")
        col_age, col_gender = st.columns(2, gap="medium")

        with col_age:
            with st.container(border=True, height="stretch"):
                st.markdown("**Estimated age distribution**")
                age_df = pd.DataFrame(
                    {
                        "Person": [f"Person {i + 1}" for i in range(len(results))],
                        "Age": [int(round(face["age"])) for face in results],
                    }
                )
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "dataset": {"source": age_df},
                        "xAxis": {"type": "category"},
                        "yAxis": {"type": "value", "name": "Years"},
                        "series": [
                            {
                                "type": "bar",
                                "name": "Estimated age",
                                "encode": {"x": "Person", "y": "Age"},
                                "label": {"show": True, "position": "top"},
                            }
                        ],
                    },
                    height=280,
                    key="image_age_bar",
                    alt="Estimated age per detected person",
                )

        with col_gender:
            with st.container(border=True, height="stretch"):
                st.markdown("**Estimated gender split**")
                genders = [max(face["gender"], key=face["gender"].get) for face in results]
                counts = pd.DataFrame(
                    [
                        {"Gender": g, "Count": genders.count(g)}
                        for g in ("Man", "Woman")
                        if genders.count(g) > 0
                    ]
                )
                if not counts.empty:
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
                            "legend": {"bottom": 0},
                            "dataset": {"source": counts},
                            "series": [
                                {
                                    "type": "pie",
                                    "radius": ["44%", "70%"],
                                    "center": ["50%", "44%"],
                                    "encode": {"itemName": "Gender", "value": "Count"},
                                }
                            ],
                        },
                        height=280,
                        key="image_gender_donut",
                        alt="Donut chart of estimated gender distribution among detected faces",
                    )
                else:
                    st.caption("No gender breakdown available.")

    def _render_face_cards(
        self,
        results: list[dict],
        img_rgb: np.ndarray,
        include_demographics: bool,
    ) -> None:
        st.subheader("Individual face breakdown", icon=":material/face_retouching_natural:")
        cols_per_row = min(3, max(1, len(results)))
        with st.grid(cols_per_row, gap="medium"):
            for idx, face in enumerate(results):
                dominant_emo = max(face["emotion"], key=face["emotion"].get)
                dom_conf = float(face["emotion"][dominant_emo])
                badge_color = _EMOTION_BADGE_COLORS.get(dominant_emo, "gray")

                region = face["region"]
                x, y, w, h = region["x"], region["y"], region["w"], region["h"]
                margin = int(0.2 * w)
                new_x = max(0, x - margin)
                new_y = max(0, y - margin)
                new_w = min(img_rgb.shape[1] - new_x, w + 2 * margin)
                new_h = min(img_rgb.shape[0] - new_y, h + 2 * margin)
                face_img = img_rgb[new_y : new_y + new_h, new_x : new_x + new_w]
                if face_img.size == 0:
                    continue

                with st.container(border=True, height="stretch"):
                    with st.container(horizontal=True, vertical_alignment="center"):
                        st.markdown(f"**Person {idx + 1}**")
                        st.badge(
                            f"{dominant_emo.capitalize()} · {dom_conf:.0f}%",
                            color=badge_color,
                        )
                    st.image(
                        face_img,
                        width="stretch",
                        alt=f"Cropped portrait of Person {idx + 1} showing {dominant_emo} expression",
                    )
                    if include_demographics and "age" in face:
                        st.caption(
                            f"Age: {self.get_age_range(face['age'])} · "
                            f"{face.get('dominant_gender', 'N/A')} · "
                            f"{face.get('dominant_race', 'N/A')}"
                        )

    def run(self) -> None:
        render_module_banner(
            title="Facial Expression & Vision Studio",
            subtitle="Multi-face detection with MTCNN, DeepFace emotion inference, and interactive face breakdowns.",
            badge="VISION · MTCNN + DeepFace",
            tag="Upload · Sample · Live Camera",
            accent="#8E4EC6",
            tint="rgba(142, 78, 198, 0.16)",
            key="image_module_banner",
        )

        with st.expander("About this module", icon=":material/info:"):
            st.markdown(
                """
                - **Multi-face detection:** Automatically isolates every visible face and normalizes EXIF orientation.
                - **7-class facial emotions:** Scores `happy`, `surprise`, `neutral`, `sad`, `fear`, `angry`, and `disgust`.
                - **Live webcam or sample photos:** Test instantly with the bundled campus group photo or snap a live shot.
                """
            )

        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                input_method = st.segmented_control(
                    "Image source",
                    options=["Sample image", "Upload image", "Live camera"],
                    default="Sample image",
                    selection_mode="single",
                    key="image_source_mode",
                )
                include_demographics = st.toggle(
                    "Include age, gender & ethnicity",
                    value=False,
                    help="Loads extra DeepFace attribute weights (~1.6 GB). Best for local runs; keep off on 1 GB cloud tiers.",
                    key="image_include_demographics",
                )

        mode = input_method or "Sample image"
        img_rgb: np.ndarray | None = None

        if mode == "Upload image":
            uploaded_file = st.file_uploader(
                "Upload a photo with one or more faces",
                type=["jpg", "jpeg", "png"],
                key="image_file_uploader",
            )
            if uploaded_file:
                try:
                    img_rgb = self._load_rgb_image(uploaded_file)
                except (UnidentifiedImageError, OSError):
                    st.error("Unable to decode the uploaded image. Try a valid JPG or PNG file.")
                    return

        elif mode == "Live camera":
            cam_photo = st.camera_input(
                "Capture a photo for facial emotion analysis",
                key="image_camera_input",
            )
            if cam_photo:
                try:
                    img_rgb = self._load_rgb_image(cam_photo)
                except (UnidentifiedImageError, OSError):
                    st.error("Unable to decode the captured camera frame.")
                    return

        else:
            sample_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_images")
            sample_files = (
                sorted(
                    f
                    for f in os.listdir(sample_dir)
                    if f.lower().endswith((".jpg", ".jpeg", ".png"))
                )
                if os.path.exists(sample_dir)
                else []
            )
            if sample_files:
                sample_choice = st.selectbox(
                    "Choose a sample photo",
                    sample_files,
                    key="image_sample_selector",
                )
                if sample_choice:
                    try:
                        img_rgb = self._load_rgb_image(os.path.join(sample_dir, sample_choice))
                    except (UnidentifiedImageError, OSError):
                        st.error("Unable to read the selected sample image.")
                        return
            else:
                st.warning("No sample images found in `sample_images/`. Upload an image instead.")

        if img_rgb is None:
            st.info("Select a sample photo, upload an image, or use the camera to start.")
            return

        import hashlib

        img_sig = (
            hashlib.sha256(img_rgb.tobytes()).hexdigest()[:16],
            bool(include_demographics),
        )

        col_prev, col_action = st.columns([1.4, 1], gap="medium")
        with col_prev:
            with st.container(border=True):
                st.image(
                    img_rgb,
                    width="stretch",
                    caption="Selected input preview",
                    alt="Preview of the selected photo ready for facial emotion detection",
                )
        with col_action:
            with st.container(border=True):
                st.markdown("**Ready to analyze**")
                st.caption(
                    "Click below to detect faces with MTCNN and classify expressions with DeepFace."
                )
                analyze_clicked = st.button(
                    "Analyze facial emotions",
                    type="primary",
                    icon=":material/face_retouching_natural:",
                    width="stretch",
                    key="image_analyze_btn",
                )

        if analyze_clicked:
            with st.status("Running facial detection and emotion inference...", expanded=True) as status:
                try:
                    st.write("Detecting face bounding boxes with MTCNN...")
                    faces = self.detect_faces(img_rgb)
                except Exception as exc:
                    status.update(label="Face detection failed", state="error")
                    st.error(f"Face detection failed: {exc}")
                    return

                if not faces:
                    status.update(label="No faces detected", state="error")
                    st.error("No detectable faces were found. Try a clearer, well-lit photo.")
                    return

                st.write(f"Detected {len(faces)} face(s). Running DeepFace emotion scoring...")
                results, last_error = self.analyze_faces(
                    img_rgb, faces, include_demographics=include_demographics
                )
                if not results:
                    status.update(label="Analysis failed", state="error")
                    st.error(
                        f"Faces were detected, but facial attribute analysis failed: {last_error}"
                    )
                    return

                st.session_state["image_last_analysis"] = {
                    "sig": img_sig,
                    "img_rgb": img_rgb,
                    "results": results,
                    "include_demographics": include_demographics,
                }
                status.update(
                    label=f"Analyzed {len(results)} face(s) successfully",
                    state="complete",
                    expanded=False,
                )

        cached = st.session_state.get("image_last_analysis")
        if not cached or cached.get("sig") != img_sig:
            return

        results = cached["results"]
        img_rgb = cached["img_rgb"]
        include_demographics = cached["include_demographics"]

        dominant_emotions = [max(face["emotion"], key=face["emotion"].get) for face in results]
        dominant_emotion = max(set(dominant_emotions), key=dominant_emotions.count)
        avg_conf = sum(face["emotion"][dominant_emotion] for face in results) / len(results)

        col_img, col_summary = st.columns([1.4, 1], gap="medium")
        with col_img:
            with st.container(border=True, height="stretch"):
                st.image(
                    self.draw_faces(img_rgb, results),
                    width="stretch",
                    caption="Annotated facial emotion bounding boxes",
                    alt=f"Photo with {len(results)} detected faces annotated with dominant emotions led by {dominant_emotion}",
                )
        with col_summary:
            with st.container(border=True, height="stretch"):
                st.markdown("**Group snapshot**")
                st.metric("Faces detected", len(results), border=True)
                st.metric(
                    "Dominant group emotion",
                    dominant_emotion.capitalize(),
                    f"{avg_conf:.1f}% avg confidence",
                    border=True,
                )
                st.metric(
                    "Unique expressions",
                    len(set(dominant_emotions)),
                    ", ".join(sorted(e.capitalize() for e in set(dominant_emotions))),
                    border=True,
                )

        st.space("small")
        self._render_emotion_charts(results)

        if include_demographics and all("age" in f and "gender" in f for f in results):
            st.space("small")
            self._render_demographics(results)

        st.space("small")
        self._render_face_cards(results, img_rgb, include_demographics=include_demographics)


def main() -> None:
    st.set_page_config(
        page_title="EmotiLens — Image Sentiment",
        page_icon=":material/face:",
        layout="wide",
    )
    ImageSentimentModule().run()


if __name__ == "__main__":
    main()
