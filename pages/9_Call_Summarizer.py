"""Page 9 — Call Summarizer: transcript paste (primary) or audio via Whisper (demo)."""

from __future__ import annotations

import streamlit as st

from src.app_state import missing_artifact_guard
from src.auth import ROLE_MANAGER, ROLE_REP, require_login
from src.llm import available, generate, offline_sample
from src.ui import ai_caption, footer, inject_css, page_header, section_card

PAGE_ID = "9_Call_Summarizer"
PAGE_TITLE = "Call Summarizer"
PAGE_ICON = "📞"
PAGE_SECTION = "Sales Copilot"
PAGE_ROLES = (ROLE_REP, ROLE_MANAGER)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

page_header(
    "📞",
    "Call Summarizer",
    "Paste a call transcript (primary) or upload audio for Whisper "
    "transcription — then get a summary, sentiment and next steps (AI-generated, demo).",
)

# Optional audio transcription (degrades gracefully without openai-whisper).
try:
    import whisper

    _WHISPER_AVAILABLE = True
except Exception:
    _WHISPER_AVAILABLE = False

summary = None
input_col, output_col = st.columns([1, 2], gap="medium")

with input_col:
    audio = st.file_uploader(
        "Optional: upload call audio (MP3/WAV/M4A)", type=["mp3", "wav", "m4a"]
    )
    transcript_from_audio = None
    if audio is not None:
        if not _WHISPER_AVAILABLE:
            st.info(
                "Audio transcription requires `openai-whisper`, which isn't "
                "installed on this deployment — paste the transcript instead."
            )
        else:
            with st.spinner("Transcribing with Whisper…"):
                import tempfile
                from pathlib import Path

                suffix = Path(audio.name).suffix
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tf:
                    tf.write(audio.read())
                    tmp_path = tf.name
                try:
                    model = whisper.load_model("base")
                    result = model.transcribe(tmp_path)
                    transcript_from_audio = result.get("text", "")
                    st.success("Transcribed.")
                finally:
                    Path(tmp_path).unlink(missing_ok=True)

    default_text = transcript_from_audio or ""
    transcript = st.text_area(
        "Call transcript (paste here)", value=default_text, height=260
    )

    summarise = st.button("Summarise call", type="primary", use_container_width=True)

    if summarise:
        if not transcript.strip():
            st.warning("Please paste a transcript or upload audio first.")
            st.stop()
        system = (
            "You are a sales operations assistant. Summarise the call transcript "
            "into: (1) a 2-3 sentence summary, (2) customer sentiment (positive / "
            "neutral / negative with a one-line rationale), (3) next steps with "
            "owners and timing. Keep it concise. This is a synthetic demo, not "
            "real customer data."
        )
        user_prompt = f"Call transcript:\n{transcript}"
        if not available():
            st.warning("NVIDIA_API_KEY is not configured — showing an offline sample.")
            summary = offline_sample("call")
        else:
            with st.spinner("Summarising with Groq…"):
                summary = generate(system, user_prompt)
            if summary is None:
                st.warning("Groq request failed — showing an offline sample.")
                summary = offline_sample("call")

with output_col:
    with section_card("Call summary", icon="📋"):
        if summary is None:
            st.info(
                "Paste a transcript (or upload audio) and hit **Summarise call** — "
                "the summary appears here."
            )
        else:
            st.text_area("Call summary (editable)", summary, height=200)
            ai_caption("Not a real call record.")

footer()
