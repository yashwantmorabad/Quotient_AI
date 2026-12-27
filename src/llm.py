"""The single LLM helper for every copilot page.

``src/llm.py`` is the **only** module that talks to an LLM provider. It supports
Groq (default) or NVIDIA (NIM), controlled by the ``LLM_PROVIDER`` env var.
API keys and model ids are never hardcoded: keys live in ``.env`` locally or
Streamlit Cloud Secrets deployed, and each provider's default model id is
defined once in ``src/config.py`` and overridable via ``GROQ_MODEL`` /
``NVIDIA_MODEL``.

All calls retry with exponential backoff on 429/5xx/timeout, cache identical
responses, log latency/outcome, and degrade gracefully offline.
"""

import hashlib
import json
import logging
import os
import time
from pathlib import Path

import streamlit as st
from openai import APIStatusError, APITimeoutError, OpenAI
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.config import (
    DEFAULT_GROQ_MODEL,
    DEFAULT_NVIDIA_MODEL,
    LLM_PROVIDER,
    NVIDIA_BASE_URL,
)

logger = logging.getLogger(__name__)

MAX_CACHE_ENTRIES = 200
_RESPONSE_CACHE = {}
_CLIENT = None
_CLIENT_PROVIDER = None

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
        "[sample, offline mode]\n\nI can't reach the LLM API right now. Add "
        "your key to `.env` (or Streamlit Cloud Secrets) and restart the app to "
        "enable live AI responses. In the meantime, here's what the data shows: "
        "{fallback}"
    ),
}


def _api_key() -> str | None:
    """Resolve the LLM API key from env, then Streamlit secrets (cloud)."""
    if LLM_PROVIDER == "nvidia":
        key = os.environ.get("NVIDIA_API_KEY", "").strip()
        env_var = "NVIDIA_API_KEY"
    else:
        key = os.environ.get("GROQ_API_KEY", "").strip()
        env_var = "GROQ_API_KEY"

    if key:
        return key
    try:
        if env_var in st.secrets:
            return st.secrets[env_var]
    except Exception:  # secrets file absent / not running in Streamlit
        pass
    return None


def _default_model() -> str:
    """Return the default model id for the configured provider."""
    if LLM_PROVIDER == "nvidia":
        return os.environ.get("NVIDIA_MODEL", DEFAULT_NVIDIA_MODEL).strip()
    return os.environ.get("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip()


def _get_client():
    """Return a cached LLM client, or ``None`` if no key is configured."""
    global _CLIENT, _CLIENT_PROVIDER
    if _CLIENT is not None and _CLIENT_PROVIDER == LLM_PROVIDER:
        return _CLIENT

    key = _api_key()
    if not key:
        _CLIENT = None
        _CLIENT_PROVIDER = None
        return None

    if LLM_PROVIDER == "nvidia":
        _CLIENT = OpenAI(api_key=key, base_url=NVIDIA_BASE_URL)
    else:
        from groq import Groq

        _CLIENT = Groq(api_key=key)
    _CLIENT_PROVIDER = LLM_PROVIDER
    logger.info("llm client created: provider=%s model=%s", LLM_PROVIDER, _default_model())
    return _CLIENT


def available() -> bool:
    """Whether an LLM client can be built (key configured)."""
    return _get_client() is not None


def _cache_key(model: str, messages, temperature: float, max_tokens: int) -> str:
    payload = {
        "provider": LLM_PROVIDER,
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


chat_completion_retry = retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((APIStatusError, APITimeoutError)),
)


@chat_completion_retry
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
        "llm provider=%s model=%s outcome=ok latency=%.2fs tokens=%s",
        LLM_PROVIDER, model, latency, tokens,
    )
    return text


def chat_completion(messages, model=None, temperature=0.7, max_tokens=700):
    """Send a chat-completion request to the LLM with cache + retry.

    Args:
        messages: Chat messages (list of role/content dicts).
        model: Model id (defaults to the configured provider default).
        temperature: Sampling temperature.
        max_tokens: Max tokens to generate.

    Returns:
        Assistant response text, or ``None`` if the key is missing or the API
        ultimately fails (caller should render the offline sample).
    """
    model = model or _default_model()
    client = _get_client()
    if client is None:
        logger.warning("llm provider=%s model=%s outcome=missing_key", LLM_PROVIDER, model)
        return None

    key = _cache_key(model, messages, temperature, max_tokens)
    if key in _RESPONSE_CACHE:
        logger.info("llm provider=%s model=%s outcome=cached", LLM_PROVIDER, model)
        return _RESPONSE_CACHE[key]

    try:
        text = _chat_completion_raw(client, model, messages, temperature, max_tokens)
    except Exception as exc:  # noqa: BLE001 - final failure after retries
        logger.error("llm provider=%s model=%s outcome=failed error=%s", LLM_PROVIDER, model, exc)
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
