# Deployment Guide — Streamlit Community Cloud

Owner actions only (the two **blockers**: the Groq API key and pushing/deploying).
Everything else is already prepared in the repo.

## Prerequisites (you do these)
1. A free Groq API key from https://console.groq.com — create it, copy it, **do not
   share or commit it**.
2. A GitHub account with the repo pushed (see "Push to GitHub" below).

## Step 1 — Add the Groq key locally (optional, for local testing)
```cmd
copy .env.example .env
```
Then edit `.env` and paste your Groq API key after `GROQ_API_KEY=`. `.env` is
gitignored and will never be committed.

## Step 2 — Push to GitHub (owner action)
From the repo root (PowerShell):
```cmd
git remote add origin https://github.com/<your-user>/Quotient_AI.git   # once
git branch -M main
git push -u origin main
```
The repo is already small: `data/raw/`, the full `data/processed/*.csv`, `.env` and
`venv/` are gitignored; only samples, models and the scored customer CSV are
committed.

## Step 3 — Deploy on Streamlit Community Cloud
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **"New app"**.
3. Select your repository, branch `main`, main file path `app.py`.
4. Generate real password hashes (owner action):
   ```cmd
   venv\Scripts\python.exe scripts/make_password_hash.py
   ```
   Paste the printed hash when prompted. Repeat for the manager password if you
   want a real password for Maya.
5. In the **"Secrets"** section, paste (never paste plaintext passwords):
   ```toml
   GROQ_API_KEY = "your-actual-groq-key"
   GROQ_MODEL = "openai/gpt-oss-20b"
   AUTH_REP_USERNAME = "sam"
   AUTH_REP_PASSWORD_HASH = "$2b$12$..."   # paste the printed hash
   AUTH_MANAGER_USERNAME = "maya"
   AUTH_MANAGER_PASSWORD_HASH = "$2b$12$..." # optional; leave unset for demo-only
   ```
   (Use the same key as your local `.env`; never paste it into the repo.)
6. Click **Deploy**. Wait for the build to finish (the app only loads pre-built
   artifacts, so it starts fast — cold load target < 10 s).
7. Open the app URL. The login page is the first screen. Use the one-click demo
   buttons ("Continue as demo Rep (Sam)" / "Continue as demo Manager (Maya)") or
   sign in with a real credential.

## Step 4 — Verify
- Open each of the 10 pages; none should crash.
- Copilot pages (7, 8, 9, 10) show "AI-generated (demo)" and work with the key.
- If you remove the key from Cloud Secrets, copilot pages show the offline-mode
  sample instead of crashing.

## Re-running the pipeline locally
```cmd
venv\Scripts\python.exe 01_clean_data.py
venv\Scripts\python.exe 02_train_models.py
venv\Scripts\python.exe 03_build_synthetic_customers.py
venv\Scripts\python.exe 04_score_customers.py
streamlit run app.py
```

## Troubleshooting
- **"Pipeline artefacts are missing"** — run `01`–`04` first, then restart.
- **Copilot pages show the offline sample** — `GROQ_API_KEY` is not set (local
  `.env` or Cloud Secrets).
- **Map shows fewer countries** — Bahrain, Channel Islands, European Community
  and Singapore don't resolve in the committed world GeoJSON; listed on page 5.
