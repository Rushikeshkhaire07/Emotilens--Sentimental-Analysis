from __future__ import annotations

from collections.abc import Callable
import streamlit as st

_HERO_HTML = """
<div class="el-hero" id="elHero">
  <canvas class="el-canvas" id="elCanvas" aria-hidden="true"></canvas>
  <div class="el-glow el-glow-1" aria-hidden="true"></div>
  <div class="el-glow el-glow-2" aria-hidden="true"></div>

  <div class="el-hero-inner">
    <div class="el-top-pill">
      <span class="el-pulse-dot"></span>
      <span id="elModeLabel">Multimodal Emotion Intelligence</span>
    </div>

    <h1 class="el-title">EmotiLens</h1>
    <p class="el-subtitle" id="elSubtitle">
      See beyond the surface — real-time emotion, facial expression, social buzz, and chat telemetry in one interactive workspace.
    </p>

    <div class="el-mood-bar" role="group" aria-label="Interactive mood preview">
      <span class="el-mood-label">Mood palette:</span>
      <button type="button" class="el-mood-chip is-active" data-mood="joy" data-color="#6E6AE8" data-msg="Joy & clarity — vibrant positive resonance across text and faces">😄 Joy</button>
      <button type="button" class="el-mood-chip" data-mood="calm" data-color="#14B8A6" data-msg="Calm & balanced — steady neutral tone and conversational flow">😌 Calm</button>
      <button type="button" class="el-mood-chip" data-mood="surprise" data-color="#F59E0B" data-msg="Surprise & curiosity — high-energy spikes and emerging keywords">😲 Surprise</button>
      <button type="button" class="el-mood-chip" data-mood="passion" data-color="#EC4899" data-msg="Passion & urgency — intense sentiment shifts and vocal peaks">🔥 Passion</button>
    </div>

    <div class="el-cards" id="elCards">
      <button type="button" class="el-card" data-module="text">
        <div class="el-card-top">
          <span class="el-card-badge">NLP · RoBERTa</span>
          <span class="el-card-arrow">↗</span>
        </div>
        <div class="el-card-title">Text sentiment</div>
        <div class="el-card-desc">7-emotion scoring, spaCy POS mix, YAKE topics, and clarity gauges.</div>
      </button>

      <button type="button" class="el-card" data-module="image">
        <div class="el-card-top">
          <span class="el-card-badge">Vision · DeepFace</span>
          <span class="el-card-arrow">↗</span>
        </div>
        <div class="el-card-title">Image sentiment</div>
        <div class="el-card-desc">MTCNN face detection, facial emotion bars, and live camera capture.</div>
      </button>

      <button type="button" class="el-card" data-module="twitter">
        <div class="el-card-top">
          <span class="el-card-badge">Social · X API v2</span>
          <span class="el-card-arrow">↗</span>
        </div>
        <div class="el-card-title">X/Twitter pulse</div>
        <div class="el-card-desc">Live search or offline demo datasets with hourly sentiment trends.</div>
      </button>

      <button type="button" class="el-card" data-module="whatsapp">
        <div class="el-card-top">
          <span class="el-card-badge">Chats · Telemetry</span>
          <span class="el-card-arrow">↗</span>
        </div>
        <div class="el-card-title">WhatsApp analytics</div>
        <div class="el-card-desc">Zoomable timelines, emoji breakdowns, word clouds, and mood curves.</div>
      </button>
    </div>
  </div>
</div>
"""

_HERO_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: var(--st-font, system-ui, -apple-system, sans-serif);
}

.el-hero {
  position: relative;
  overflow: hidden;
  border-radius: calc(var(--st-base-radius, 12px) * 1.35);
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.25));
  background: radial-gradient(circle at 15% 20%, rgba(91, 91, 214, 0.16), transparent 45%),
              radial-gradient(circle at 85% 80%, rgba(20, 184, 166, 0.14), transparent 45%),
              var(--st-secondary-background-color, #141724);
  color: var(--st-text-color, #eceef8);
  padding: 2.25rem 1.75rem 1.85rem;
  box-sizing: border-box;
  transition: border-color 0.25s ease, box-shadow 0.3s ease;
}

.el-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  opacity: 0.88;
}

.el-glow {
  position: absolute;
  width: 280px;
  height: 280px;
  border-radius: 999px;
  filter: blur(70px);
  pointer-events: none;
  opacity: 0.28;
  transition: background 0.6s ease;
  animation: elFloatGlow 9s ease-in-out infinite alternate;
}

.el-glow-1 {
  top: -90px;
  left: -60px;
  background: var(--el-accent, #6E6AE8);
}

.el-glow-2 {
  bottom: -100px;
  right: -60px;
  background: #14B8A6;
  animation-delay: -4.5s;
}

@keyframes elFloatGlow {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(24px, 16px) scale(1.12); }
}

.el-hero-inner {
  position: relative;
  z-index: 2;
  max-width: 1120px;
  margin: 0 auto;
  text-align: center;
}

.el-top-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.35rem 0.9rem;
  border-radius: 999px;
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.3));
  background: var(--st-background-color, rgba(15, 23, 42, 0.65));
  font-size: 0.82rem;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: var(--st-text-color, #eceef8);
  margin-bottom: 0.9rem;
}

.el-pulse-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: var(--el-accent, #6E6AE8);
  box-shadow: 0 0 0 0 var(--el-accent, #6E6AE8);
  animation: elPulse 2s infinite;
}

@keyframes elPulse {
  0% { box-shadow: 0 0 0 0 rgba(110, 106, 232, 0.65); }
  70% { box-shadow: 0 0 0 8px rgba(110, 106, 232, 0); }
  100% { box-shadow: 0 0 0 0 rgba(110, 106, 232, 0); }
}

.el-title {
  font-family: var(--st-heading-font, var(--st-font, sans-serif));
  font-size: clamp(2.3rem, 4.5vw, 3.6rem);
  font-weight: 800;
  line-height: 1.08;
  margin: 0;
  letter-spacing: -0.03em;
  background: linear-gradient(120deg, var(--el-accent, #6E6AE8), #14B8A6, #F59E0B, var(--el-accent, #6E6AE8));
  background-size: 240% auto;
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  animation: elShimmer 7s linear infinite;
}

@keyframes elShimmer {
  0% { background-position: 0% center; }
  100% { background-position: 240% center; }
}

.el-subtitle {
  margin: 0.75rem auto 1.25rem;
  max-width: 700px;
  font-size: 1rem;
  line-height: 1.55;
  color: var(--st-text-color, #eceef8);
  opacity: 0.84;
  transition: opacity 0.25s ease;
}

.el-mood-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
}

.el-mood-label {
  font-size: 0.82rem;
  font-weight: 600;
  opacity: 0.75;
  margin-right: 0.25rem;
}

.el-mood-chip {
  appearance: none;
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.3));
  background: var(--st-background-color, rgba(255, 255, 255, 0.06));
  color: var(--st-text-color, #eceef8);
  padding: 0.35rem 0.8rem;
  border-radius: 999px;
  font-family: inherit;
  font-size: 0.83rem;
  font-weight: 500;
  cursor: pointer;
  transition: transform 0.18s ease, border-color 0.2s ease, background 0.2s ease, color 0.2s ease;
}

.el-mood-chip:hover {
  transform: translateY(-2px);
  border-color: var(--el-accent, #6E6AE8);
}

.el-mood-chip.is-active {
  background: var(--el-accent, #6E6AE8);
  border-color: var(--el-accent, #6E6AE8);
  color: #ffffff;
  font-weight: 600;
}

.el-cards {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.85rem;
  text-align: left;
}

@media (max-width: 920px) {
  .el-cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 540px) {
  .el-cards {
    grid-template-columns: 1fr;
  }
  .el-hero {
    padding: 1.5rem 1rem 1.25rem;
  }
}

.el-card {
  appearance: none;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding: 1rem 1.05rem;
  border-radius: var(--st-base-radius, 12px);
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.28));
  background: var(--st-background-color, rgba(15, 23, 42, 0.72));
  color: var(--st-text-color, #eceef8);
  text-align: left;
  font-family: inherit;
  cursor: pointer;
  transition: transform 0.22s cubic-bezier(0.2, 0.8, 0.2, 1),
              border-color 0.22s ease,
              box-shadow 0.22s ease;
}

.el-card:hover {
  transform: translateY(-4px);
  border-color: var(--el-accent, #6E6AE8);
  box-shadow: 0 12px 24px -10px rgba(91, 91, 214, 0.35);
}

.el-card:focus-visible,
.el-mood-chip:focus-visible {
  outline: 2px solid var(--st-primary-color, #5B5BD6);
  outline-offset: 2px;
}

.el-card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.el-card-badge {
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.16rem 0.5rem;
  border-radius: 999px;
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.28));
  background: var(--st-secondary-background-color, rgba(91, 91, 214, 0.12));
  color: var(--st-text-color, #eceef8);
  opacity: 0.88;
}

.el-card-arrow {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--el-accent, #6E6AE8);
  transition: transform 0.2s ease;
}

.el-card:hover .el-card-arrow {
  transform: translate(2px, -2px);
}

.el-card-title {
  font-family: var(--st-heading-font, var(--st-font, sans-serif));
  font-size: 1.02rem;
  font-weight: 700;
  margin-top: 0.15rem;
}

.el-card-desc {
  font-size: 0.82rem;
  line-height: 1.42;
  opacity: 0.78;
}
"""

_HERO_JS = """
const instances = new WeakMap();

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const hero = parentElement.querySelector("#elHero");
  const canvas = parentElement.querySelector("#elCanvas");
  const subtitle = parentElement.querySelector("#elSubtitle");
  const modeLabel = parentElement.querySelector("#elModeLabel");
  if (!hero || !canvas) return;

  const cards = parentElement.querySelectorAll(".el-card");
  cards.forEach((card) => {
    card.onclick = () => {
      const mod = card.getAttribute("data-module");
      if (mod) setTriggerValue("launch", mod);
    };
  });

  let state = instances.get(parentElement);
  if (!state) {
    const ctx = canvas.getContext("2d");
    const pointer = { x: -999, y: -999, active: false };
    const particles = Array.from({ length: 28 }, (_, i) => ({
      x: Math.random(),
      y: Math.random(),
      vx: (Math.random() - 0.5) * 0.0014,
      vy: (Math.random() - 0.5) * 0.0014,
      r: 2 + (i % 4) * 1.1,
    }));

    state = {
      accent: "#6E6AE8",
      speed: 1,
      rafId: 0,
      pointer,
      particles,
      resizeObserver: null,
    };

    const resize = () => {
      const rect = hero.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    if (typeof ResizeObserver !== "undefined") {
      state.resizeObserver = new ResizeObserver(resize);
      state.resizeObserver.observe(hero);
    }

    hero.onmousemove = (e) => {
      const rect = hero.getBoundingClientRect();
      pointer.x = e.clientX - rect.left;
      pointer.y = e.clientY - rect.top;
      pointer.active = true;
    };
    hero.onmouseleave = () => {
      pointer.active = false;
    };

    const draw = () => {
      const rect = hero.getBoundingClientRect();
      const w = rect.width || 800;
      const h = rect.height || 380;
      ctx.clearRect(0, 0, w, h);

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        p.x += p.vx * state.speed;
        p.y += p.vy * state.speed;
        if (p.x < 0 || p.x > 1) p.vx *= -1;
        if (p.y < 0 || p.y > 1) p.vy *= -1;
        p.x = Math.max(0, Math.min(1, p.x));
        p.y = Math.max(0, Math.min(1, p.y));

        const px = p.x * w;
        const py = p.y * h;

        if (pointer.active) {
          const dx = pointer.x - px;
          const dy = pointer.y - py;
          const dist = Math.hypot(dx, dy);
          if (dist > 10 && dist < 160) {
            p.x += (dx / w) * 0.006;
            p.y += (dy / h) * 0.006;
          }
        }

        for (let j = i + 1; j < particles.length; j++) {
          const q = particles[j];
          const qx = q.x * w;
          const qy = q.y * h;
          const dist = Math.hypot(px - qx, py - qy);
          if (dist < 130) {
            ctx.strokeStyle = state.accent;
            ctx.globalAlpha = (1 - dist / 130) * 0.24;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(px, py);
            ctx.lineTo(qx, qy);
            ctx.stroke();
          }
        }

        ctx.fillStyle = state.accent;
        ctx.globalAlpha = 0.55;
        ctx.beginPath();
        ctx.arc(px, py, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      state.rafId = window.requestAnimationFrame(draw);
    };

    state.rafId = window.requestAnimationFrame(draw);
    instances.set(parentElement, state);
  }

  const chips = parentElement.querySelectorAll(".el-mood-chip");
  chips.forEach((chip) => {
    chip.onclick = () => {
      chips.forEach((c) => c.classList.remove("is-active"));
      chip.classList.add("is-active");
      const color = chip.getAttribute("data-color") || "#6E6AE8";
      const msg = chip.getAttribute("data-msg") || "";
      const mood = chip.getAttribute("data-mood") || "joy";
      state.accent = color;
      state.speed = mood === "passion" ? 2.1 : mood === "surprise" ? 1.65 : mood === "calm" ? 0.7 : 1.1;
      hero.style.setProperty("--el-accent", color);
      if (subtitle && msg) subtitle.textContent = msg;
      if (modeLabel) modeLabel.textContent = `Active preview · ${chip.textContent.trim()}`;
    };
  });

  if (data && data.subtitle && subtitle && !hero.dataset.moodPicked) {
    subtitle.textContent = data.subtitle;
  }

  return () => {
    const cur = instances.get(parentElement);
    if (cur) {
      if (cur.rafId) window.cancelAnimationFrame(cur.rafId);
      if (cur.resizeObserver) cur.resizeObserver.disconnect();
      instances.delete(parentElement);
    }
  };
}
"""

_BANNER_HTML = """
<div class="el-banner" id="elBanner">
  <canvas class="el-wave" id="elWave" aria-hidden="true"></canvas>
  <div class="el-banner-left">
    <div class="el-banner-eyebrow">
      <span class="el-dot"></span>
      <span id="elBadge">LIVE ENGINE</span>
    </div>
    <h2 class="el-banner-title" id="elBannerTitle">Module</h2>
    <p class="el-banner-sub" id="elBannerSub">Subtitle</p>
  </div>
  <div class="el-banner-tag" id="elBannerTag">Interactive</div>
</div>
"""

_BANNER_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: var(--st-font, system-ui, -apple-system, sans-serif);
}

.el-banner {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 1.25rem 1.5rem;
  border-radius: var(--st-base-radius, 12px);
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.25));
  background: linear-gradient(125deg, var(--el-tint, rgba(91, 91, 214, 0.14)), transparent 65%),
              var(--st-secondary-background-color, #141724);
  color: var(--st-text-color, #eceef8);
  margin-bottom: 0.75rem;
}

.el-wave {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  opacity: 0.55;
}

.el-banner-left {
  position: relative;
  z-index: 2;
}

.el-banner-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--el-accent, var(--st-primary-color, #5B5BD6));
  margin-bottom: 0.25rem;
}

.el-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: var(--el-accent, var(--st-primary-color, #5B5BD6));
  animation: elBlink 2s ease-in-out infinite;
}

@keyframes elBlink {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.45; transform: scale(1.3); }
}

.el-banner-title {
  margin: 0;
  font-family: var(--st-heading-font, var(--st-font, sans-serif));
  font-size: 1.45rem;
  font-weight: 750;
  line-height: 1.2;
}

.el-banner-sub {
  margin: 0.3rem 0 0;
  font-size: 0.9rem;
  opacity: 0.8;
}

.el-banner-tag {
  position: relative;
  z-index: 2;
  padding: 0.35rem 0.85rem;
  border-radius: 999px;
  border: 1px solid var(--st-border-color, rgba(128, 128, 160, 0.3));
  background: var(--st-background-color, rgba(15, 23, 42, 0.65));
  font-size: 0.8rem;
  font-weight: 600;
}
"""

_BANNER_JS = """
const bannerState = new WeakMap();

export default function (component) {
  const { data, parentElement } = component;
  const banner = parentElement.querySelector("#elBanner");
  const canvas = parentElement.querySelector("#elWave");
  const titleEl = parentElement.querySelector("#elBannerTitle");
  const subEl = parentElement.querySelector("#elBannerSub");
  const badgeEl = parentElement.querySelector("#elBadge");
  const tagEl = parentElement.querySelector("#elBannerTag");
  if (!banner || !canvas) return;

  const accent = (data && data.accent) || "#5B5BD6";
  const tint = (data && data.tint) || "rgba(91, 91, 214, 0.14)";
  banner.style.setProperty("--el-accent", accent);
  banner.style.setProperty("--el-tint", tint);
  if (titleEl && data?.title) titleEl.textContent = data.title;
  if (subEl && data?.subtitle) subEl.textContent = data.subtitle;
  if (badgeEl && data?.badge) badgeEl.textContent = data.badge;
  if (tagEl && data?.tag) tagEl.textContent = data.tag;

  let st = bannerState.get(parentElement);
  if (!st) {
    const ctx = canvas.getContext("2d");
    st = { phase: 0, accent, rafId: 0, resizeObserver: null };

    const resize = () => {
      const rect = banner.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    if (typeof ResizeObserver !== "undefined") {
      st.resizeObserver = new ResizeObserver(resize);
      st.resizeObserver.observe(banner);
    }

    const render = () => {
      const rect = banner.getBoundingClientRect();
      const w = rect.width || 700;
      const h = rect.height || 100;
      ctx.clearRect(0, 0, w, h);

      for (let line = 0; line < 2; line++) {
        ctx.beginPath();
        ctx.strokeStyle = st.accent;
        ctx.globalAlpha = line === 0 ? 0.25 : 0.14;
        ctx.lineWidth = line === 0 ? 2 : 1.5;
        for (let x = 0; x <= w; x += 12) {
          const y = h * 0.62 + Math.sin(x * 0.015 + st.phase + line * 1.4) * (10 + line * 5);
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      st.phase += 0.025;
      st.rafId = window.requestAnimationFrame(render);
    };
    st.rafId = window.requestAnimationFrame(render);
    bannerState.set(parentElement, st);
  } else {
    st.accent = accent;
  }

  return () => {
    const cur = bannerState.get(parentElement);
    if (cur) {
      if (cur.rafId) window.cancelAnimationFrame(cur.rafId);
      if (cur.resizeObserver) cur.resizeObserver.disconnect();
      bannerState.delete(parentElement);
    }
  };
}
"""

_HERO_STAGE_COMPONENT = st.components.v2.component(
    "emotilens_hero_stage",
    html=_HERO_HTML,
    css=_HERO_CSS,
    js=_HERO_JS,
)

_MODULE_BANNER_COMPONENT = st.components.v2.component(
    "emotilens_module_banner",
    html=_BANNER_HTML,
    css=_BANNER_CSS,
    js=_BANNER_JS,
)


def render_hero_stage(
    *,
    subtitle: str = (
        "See beyond the surface — real-time emotion, facial expression, social buzz, "
        "and chat telemetry in one interactive workspace."
    ),
    key: str = "emotilens_hero_stage",
    on_launch_change: Callable[[], None] | None = None,
):
    """Render the interactive animated EmotiLens hero canvas and module launcher."""
    if on_launch_change is None:
        on_launch_change = lambda: None

    return _HERO_STAGE_COMPONENT(
        data={"subtitle": subtitle},
        key=key,
        on_launch_change=on_launch_change,
    )


def render_module_banner(
    *,
    title: str,
    subtitle: str,
    badge: str,
    tag: str,
    accent: str = "#5B5BD6",
    tint: str = "rgba(91, 91, 214, 0.14)",
    key: str = "module_banner",
) -> None:
    """Render an animated wave-canvas header banner for an analysis module."""
    _MODULE_BANNER_COMPONENT(
        data={
            "title": title,
            "subtitle": subtitle,
            "badge": badge,
            "tag": tag,
            "accent": accent,
            "tint": tint,
        },
        key=key,
    )
