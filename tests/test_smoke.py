"""Smoke tests for the SalesCopilot AI pipeline outputs and the LLM helper.

Run with: ``pytest`` from the repo root.
"""

from pathlib import Path

import pandas as pd
import pytest
from httpx import Request, Response

import src.config as config
from src.llm import chat_completion, generate, offline_sample

ROOT = Path(__file__).resolve().parents[1]
APP_CSV = ROOT / "salescopilot_customers.csv"
BANK_CLEAN = config.BANK_CLEAN
REQUIRED_APP_COLUMNS = [
    "customer_id", "source_dataset", "gender", "senior_citizen", "age", "age_band",
    "territory", "tenure_months", "contract_type", "num_products", "avg_monthly_spend",
    "total_revenue", "num_purchases", "is_active", "campaign_contacts",
    "past_deals_won", "churn_prob", "churn_risk_band", "lead_score", "lead_tier",
    "win_prob", "segment", "recommended_action",
]
LABEL_COLUMNS = ["churn_label", "converted_label", "win_label"]


@pytest.fixture()
def app_csv():
    return pd.read_csv(APP_CSV)


def test_config_paths_are_pathlib():
    for attr in ["ROOT", "RAW_DIR", "PROCESSED_DIR", "MODELS_DIR", "CUSTOMERS_CSV",
                 "TELCO_RAW", "BANK_RAW", "RETAIL_RAW"]:
        assert isinstance(getattr(config, attr), Path), attr


def test_bank_clean_has_no_duration():
    df = pd.read_csv(BANK_CLEAN)
    assert "duration" not in df.columns


def test_app_csv_required_columns(app_csv):
    missing = [c for c in REQUIRED_APP_COLUMNS if c not in app_csv.columns]
    assert not missing, missing


def test_app_csv_has_no_label_columns(app_csv):
    present = [c for c in LABEL_COLUMNS if c in app_csv.columns]
    assert not present, present


def test_app_csv_no_duplicate_customers(app_csv):
    assert not app_csv["customer_id"].duplicated().any()


def test_scores_in_range(app_csv):
    assert app_csv["churn_prob"].between(0, 1).all()
    assert app_csv["win_prob"].between(0, 1).all()
    assert app_csv["lead_score"].between(0, 100).all()


def test_segment_balance(app_csv):
    counts = app_csv["segment"].value_counts()
    assert len(counts) >= 3, counts
    assert counts.sum() == len(app_csv)


def test_offline_sample_labelled():
    for purpose in ["email", "objection", "call", "chat"]:
        text = offline_sample(purpose)
        assert "offline mode" in text.lower()


def test_llm_missing_key_returns_none(monkeypatch):
    monkeypatch.setattr("src.llm._api_key", lambda: None)
    import src.llm as llm
    llm._CLIENT = None
    assert llm.available() is False
    assert chat_completion([{"role": "user", "content": "hi"}]) is None


def test_llm_success_and_cache(monkeypatch):
    class FakeChoice:
        message = type("m", (), {"content": "hello world"})()

    class FakeUsage:
        total_tokens = 12

    class FakeResp:
        choices = [FakeChoice()]
        usage = FakeUsage()

    class FakeCompletions:
        def create(self, **kwargs):
            return FakeResp()

    class FakeClient:
        chat = type("c", (), {"completions": FakeCompletions()})()

    import src.llm as llm
    llm._CLIENT = FakeClient()
    llm._CLIENT_PROVIDER = llm.LLM_PROVIDER
    llm._RESPONSE_CACHE.clear()
    out1 = chat_completion([{"role": "user", "content": "hi"}])
    out2 = chat_completion([{"role": "user", "content": "hi"}])
    assert out1 == "hello world"
    assert out2 == "hello world"  # served from cache
    llm._CLIENT = None
    llm._CLIENT_PROVIDER = None
    llm._RESPONSE_CACHE.clear()


def test_llm_failure_returns_none_after_retries(monkeypatch):
    import httpx
    from groq import APIStatusError

    class FakeCompletions:
        def create(self, **kwargs):
            raise APIStatusError(
                "rate limited",
                response=Response(429, request=Request("POST", "https://api.groq.com/x")),
                body=None,
            )

    class FakeClient:
        chat = type("c", (), {"completions": FakeCompletions()})()

    import src.llm as llm
    llm._CLIENT = FakeClient()
    llm._CLIENT_PROVIDER = llm.LLM_PROVIDER
    llm._RESPONSE_CACHE.clear()
    assert chat_completion([{"role": "user", "content": "hi"}]) is None
    llm._CLIENT = None
    llm._CLIENT_PROVIDER = None
    llm._RESPONSE_CACHE.clear()


def test_generate_returns_none_without_key(monkeypatch):
    monkeypatch.setattr("src.llm._api_key", lambda: None)
    import src.llm as llm
    llm._CLIENT = None
    assert generate("system", "user") is None
