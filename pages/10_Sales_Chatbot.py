"""Page 10 — Sales Chatbot: direct Groq chat with injected pandas data context.

No RAG, no vector store. Each prompt = persona + question + a compact pandas
computed data context (aggregates / filtered rows from salescopilot_customers.csv)
+ conversation history, sent to Groq via src/llm.py. Never sends the whole table.
"""

import pandas as pd
import streamlit as st

from src.app_state import (
    load_customers,
    missing_artifact_guard,
    render_disclaimer,
)
from src.llm import available, generate, offline_sample

missing_artifact_guard()
render_disclaimer()

st.title("💬 Sales Chatbot")
st.caption("Ask free-form questions about the customer data. Answers are computed "
           "from a compact data summary injected into the prompt (AI-generated, demo).")

PERSONA = (
    "You are a helpful sales copilot assistant. Answer questions about the "
    "synthetic customer dataset concisely and practically. Use only the data "
    "context provided in the prompt; do not invent customers or numbers. If the "
    "answer isn't supported by the context, say so. All data is synthetic / "
    "trained on public proxy datasets — illustrative, not real business results."
)

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []


def context_builder(question: str, customers: pd.DataFrame) -> str:
    """Build a compact data context for a free-form question.

    Selects aggregates or filtered rows based on keywords; never returns the
    whole table.

    Args:
        question: User's question.
        customers: Full scored customer dataframe.

    Returns:
        A short text block of aggregates / filtered rows.
    """
    q = question.lower()
    lines = []

    if any(k in q for k in ["churn risk", "churn", "risk", "attrition"]):
        top = customers.nlargest(8, "churn_prob")[
            ["customer_id", "churn_prob", "churn_risk_band", "segment"]
        ]
        lines.append("Top customers by churn risk:")
        lines.append(top.to_string(index=False))
    if any(k in q for k in ["lead", "hot lead", "top lead", "best lead"]):
        top = customers.nlargest(8, "lead_score")[
            ["customer_id", "lead_score", "lead_tier", "segment"]
        ]
        lines.append("Top leads by score:")
        lines.append(top.to_string(index=False))
    if any(k in q for k in ["win", "win probability", "deal"]):
        top = customers.nlargest(8, "win_prob")[
            ["customer_id", "win_prob", "segment"]
        ]
        lines.append("Top customers by win probability:")
        lines.append(top.to_string(index=False))
    if any(k in q for k in ["segment", "segments"]):
        lines.append("Segment counts:")
        lines.append(customers["segment"].value_counts().to_string())
    if any(k in q for k in ["revenue", "territory", "country", "geography"]):
        grp = customers.groupby("territory")["total_revenue"].sum().sort_values(ascending=False)
        lines.append("Total revenue by territory (top 10):")
        lines.append(grp.head(10).to_string())
    if any(k in q for k in ["active", "dormant"]):
        lines.append("Active customers: "
                     f"{int((customers['is_active'] == 1).sum())}, "
                     f"dormant: {int((customers['is_active'] == 0).sum())}")
    if any(k in q for k in ["how many", "count", "total customers"]):
        lines.append(f"Total customers: {len(customers)}")

    if not lines:
        lines.append("Summary stats:")
        lines.append(f"- Total customers: {len(customers)}")
        lines.append(f"- Mean churn probability: {customers['churn_prob'].mean()*100:.1f}%")
        lines.append(f"- Mean lead score: {customers['lead_score'].mean():.0f} / 100")
        lines.append(f"- Mean win probability: {customers['win_prob'].mean()*100:.1f}%")
        lines.append(f"- Segments: {customers['segment'].value_counts().to_dict()}")

    return "\n".join(lines)


for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask a question about the sales data…"):
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    customers = load_customers()
    context = context_builder(prompt, customers)
    history = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in st.session_state.chat_messages[-6:-1]
    )
    user_prompt = (
        f"DATA CONTEXT (compact, synthetic):\n{context}\n\n"
        f"CONVERSATION HISTORY:\n{history if history else '(none)'}\n\n"
        f"QUESTION: {prompt}"
    )

    with st.chat_message("assistant"):
        if not available():
            st.warning("GROQ_API_KEY is not configured — showing an offline sample.")
            answer = offline_sample("chat", fallback="try asking about churn risk, top leads, or segments.")
        else:
            with st.spinner("Thinking with Groq…"):
                answer = generate(PERSONA, user_prompt)
            if answer is None:
                st.warning("Groq request failed — showing an offline sample.")
                answer = offline_sample("chat", fallback="try asking about churn risk, top leads, or segments.")
        st.markdown(answer)
        st.caption("AI-generated (demo).")
    st.session_state.chat_messages.append({"role": "assistant", "content": answer})
