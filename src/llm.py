"""The single Groq helper for every copilot page.

``src/llm.py`` is the **only** module that talks to the Groq API. It reads
``GROQ_API_KEY`` and ``GROQ_MODEL`` from the environment (or Streamlit Cloud
``st.secrets``), retries with exponential backoff on 429/5xx/timeout, caches
identical responses, logs latency/outcome, and degrades gracefully offline.

No API keys or model names are hardcoded here or anywhere else: the default
model id is defined once in ``src/config.py`` and overridable via ``GROQ_MODEL``.
"""

import hashlib
import json
import logging
import os
import time
from pathlib import Path

import streamlit as st
from groq import APIStatusError, APITimeoutError, Groq
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.config import DEFAULT_GROQ_MODEL

logger = logging.getLogger(__name__)

MAX_CACHE_ENTRIES = 200
_RESPONSE_CACHE = {}
_CLIENT = None

# Offline samples keyed by copilot purpose. Shown when the API is unavailable
# or the key is missing, clearly labelled "(sample, offline mode)".
OFFLINE_SAMPLES = {
    "email": (
        "[sample, offline mode]\n\nSubject: Following up on our conversation\n\n"
        "Hi {name},\n\nThanks for speaking with me earlier. I wanted to share "
        "the proposal we discussed and answer any remaining questions. I'll "
        "check in next week, but feel free to reply sooner if that helps.\n\n"
        "Best regards"
    ),
    "objection": (
        "[sample, offline mode]\n\nObjection: \"It's too expensive.\"\n\n"
        "Acknowledge, then reframe to value:\n\"I understand budget is a real "
        "constraint. Many of our customers felt the same way until they saw the "
        "cost of inaction — could we look at what the current process costs you "
        "each month?\"\n\nNext step: propose a ROI walkthrough call."
    ),
    "call": (
        "[sample, offline mode]\n\nSummary: Discovery call with a prospect "
        "interested in pricing and implementation.\n\nSentiment: neutral-to-"
        "positive. Next steps: send proposal, schedule technical review, follow "
        "up in 5 days."
    ),
    "chat": (
        "[sample, offline mode]\n\nI can't reach the Groq API right now. Add "
        "your key to `.env` (or Streamlit Cloud Secrets) and restart the app to "
        "enable live AI responses. In the meantime, here's what the data shows: "
        "{fallback}"
    ),
}


def _api_key() -> str | None:
    """Resolve the Groq API key from env, then Streamlit secrets (cloud)."""
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if key:
        return key
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:  # secrets file absent / not running in Streamlit
        pass
    return None


def _get_client():
    """Return a cached Groq client, or ``None`` if no key is configured."""
    global _CLIENT
    if _CLIENT is not None:
        return _CLIENT
    key = _api_key()
    if not key:
        return None
    _CLIENT = Groq(api_key=key)
    return _CLIENT


def available() -> bool:
    """Whether a Groq client can be built (key configured)."""
    return _get_client() is not None


def _cache_key(model: str, messages, temperature: float, max_tokens: int) -> str:
    payload = {
        "model": model, "messages": messages,
        "temperature": temperature, "max_tokens": max_tokens,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((APIStatusError, APITimeoutError)),
)
def _chat_completion_raw(client, model, messages, temperature, max_tokens):
    t0 = time.time()
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    latency = time.time() - t0
    text = resp.choices[0].message.content
    tokens = None
    try:
        tokens = resp.usage.total_tokens if resp.usage else None
    except Exception:
        pass
    logger.info(
        "llm model=%s outcome=ok latency=%.2fs tokens=%s",
        model, latency, tokens,
    )
    return text


def chat_completion(messages, model=None, temperature=0.7, max_tokens=700):
    """Send a chat-completion request to Groq with cache + retry.

    Args:
        messages: Chat messages (list of role/content dicts).
        model: Groq model id (defaults to ``src.config.DEFAULT_GROQ_MODEL``).
        temperature: Sampling temperature.
        max_tokens: Max tokens to generate.

    Returns:
        Assistant response text, or ``None`` if the key is missing or the API
        ultimately fails (caller should render the offline sample).
    """
    model = model or DEFAULT_GROQ_MODEL
    client = _get_client()
    if client is None:
        logger.warning("llm model=%s outcome=missing_key", model)
        return None

    key = _cache_key(model, messages, temperature, max_tokens)
    if key in _RESPONSE_CACHE:
        logger.info("llm model=%s outcome=cached", model)
        return _RESPONSE_CACHE[key]

    try:
        text = _chat_completion_raw(client, model, messages, temperature, max_tokens)
    except Exception as exc:  # noqa: BLE001 - final failure after retries
        logger.error("llm model=%s outcome=failed error=%s", model, exc)
        return None

    if len(_RESPONSE_CACHE) >= MAX_CACHE_ENTRIES:
        _RESPONSE_CACHE.pop(next(iter(_RESPONSE_CACHE)))
    _RESPONSE_CACHE[key] = text
    return text


def generate(system_prompt: str, user_prompt: str, model=None,
             temperature=0.7, max_tokens=700) -> str | None:
    """Convenience: system + user chat completion.

    Args:
        system_prompt: System / persona instruction.
        user_prompt: The user's request.
        model, temperature, max_tokens: passed to ``chat_completion``.

    Returns:
        Assistant text or ``None`` on missing key / final failure.
    """
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    return chat_completion(messages, model=model, temperature=temperature,
                           max_tokens=max_tokens)


def offline_sample(purpose: str, **kwargs) -> str:
    """Return a clearly-labelled offline sample for a copilot purpose.

    Args:
        purpose: One of ``email`` / ``objection`` / ``call`` / ``chat``.
        kwargs: Format values injected into the sample.

    Returns:
        Sample text labelled ``(sample, offline mode)``.
    """
    sample = OFFLINE_SAMPLES.get(purpose, OFFLINE_SAMPLES["chat"])
    try:
        return sample.format(**kwargs)
    except KeyError:
        return sample
