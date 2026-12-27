# Demo Prompts — SalesCopilot AI Sales Chatbot

Ten demo prompts for the Sales Chatbot (page 10) and what a good answer contains.
Answers are computed from a compact pandas data context injected into the Groq
prompt — the chatbot never sees the whole table (ADR-6). All data is synthetic
and model-based; answers are illustrative, not real business guidance.

## How the context builder works
Keywords in the question select a pandas computation over
`salescopilot_customers.csv`:

| Keywords | Context sent to the LLM |
|---|---|
| churn risk / churn / attrition | Top 8 customers by `churn_prob` (id, prob, band, segment) |
| lead / top lead / best lead | Top 8 by `lead_score` |
| win / deal | Top 8 by `win_prob` |
| segment / segments | Segment value counts |
| revenue / territory / country / geography | Total `total_revenue` by territory, top 10 |
| active / dormant | Active vs dormant counts |
| how many / count / total customers | Row count |
| (nothing matched) | Summary stats: counts, mean churn prob, mean lead score, mean win prob, segment mix |

History (last 5 turns) is appended; the system prompt is `docs`-level persona.

## The 10 demo prompts

### 1. "Which customer has the highest churn risk?"
**Expected:** names the top customer by `churn_prob`, their `churn_risk_band`, segment and top driver (e.g. month-to-month contract). Suggests a retention call.

### 2. "Who are my top 5 leads right now?"
**Expected:** lists the top 5 customers by `lead_score`, with tier and segment, and suggests calling Tier A first.

### 3. "How many customers are in each segment?"
**Expected:** segment counts (Champion, At Risk, Dormant, Loyal, Nurture, Regular) with the total.

### 4. "Which territory generates the most revenue?"
**Expected:** ranks territories by summed `total_revenue`, names the leader.

### 5. "Which customers are dormant?"
**Expected:** counts customers with `is_active == 0` and names a few examples; suggests win-back offers.

### 6. "What's the average lead score?"
**Expected:** mean `lead_score` out of 100, plus how many are Tier A (>= 80).

### 7. "Show me customers with a high win probability."
**Expected:** top customers by `win_prob` (e.g. >= 0.6) with segment.

### 8. "Which customers are both high churn risk and a good lead?"
**Expected:** filters to high churn band + decent lead score, notes the tension (retain vs upsell).

### 9. "How many customers are there total?"
**Expected:** row count of `salescopilot_customers.csv` (4,000 in v1).

### 10. "Who should I call first for retention this week?"
**Expected:** ranks `At Risk` / `High` churn-risk customers by churn probability and suggests a retention call script order.

## Honesty
Every answer is labelled *AI-generated (demo)*. If `GROQ_API_KEY` is missing, the page shows an offline sample instead of crashing.
