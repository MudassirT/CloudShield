# CloudShield — Tiered Cloud IDS Prototype

Interactive web prototype demonstrating the conceptual two-tier architecture from:
> **Cloud-Based Intrusion Detection Using Machine Learning: A Systematic Review, Comparative Analysis, and Research Roadmap**  
> Mudassir Ahmed — Department of Computer Science, Sindh Madressatul Islam University (SMIU), Karachi.

> **Honesty notice:**
> - This site is a **first prototype** of a conceptual proposal — not proof that it works in production clouds.
> - All traffic is a **replay of recorded public benchmark datasets** (CICIDS2017 / CSE-CIC-IDS2018), never live cloud traffic.
> - Tenant names (FinTech Corp, E-Health Clinic, SaaS Retail) are **simulated**.
> - No fake metrics are shipped: `ml/metrics.json` is generated only after you download the real datasets and run Phases 1 & 2.

---

## Architecture

```mermaid
flowchart LR
  A["Recorded Flows (CICIDS2017 / 2018)"] --> B["Prepare (Drop IDs, RobustScaler)"]
  B --> C["Tier 1: Random Forest (Fast Screen)"]
  B --> D["IsolationForest (Normal Train Only)"]
  C -- "score >= threshold" --> E["Tier 2: HGB + PyTorch Autoencoder"]
  D -- "unusual flow" --> E
  C -- "safe & normal" --> F["Pass"]
  E --> G["Explain (SHAP) + MITRE ATT&CK"]
  G --> H["SQLite Alert Queue (Shadow Mode)"]
  H --> I["Human Analyst Feedback"]
```

---

## Quick Start

### Option 1: Docker Compose (One Command)
```bash
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- Health check: `http://localhost:8000/health`

### Option 2: Local Dev (No Docker Needed)
```powershell
# Terminal 1 — Backend
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

---

## Running the Real ML Pipeline (CICIDS2017 & CSE-CIC-IDS2018)

See [ml/download_instructions.md](ml/download_instructions.md) for official UNB, DistriNet (Engelen et al., 2021), and AWS Open Data links.

```powershell
# Optional heavy ML deps for autoencoder & SHAP
pip install torch shap joblib

# 1. Clean, drop IDs, split chronologically with 1% gap buffer, hold out Botnet
python ml/prepare_data.py --max-rows-per-file 100000 --holdout-family Botnet

# 2. Train Tier 1 + IsolationForest route + Tier 2 + Autoencoder across 3 seeds
python ml/train_evaluate.py --seeds 42 100 2026
```

Outputs:
- `data/processed/dataset_manifest.json` & `replay_pool.json`
- `ml/models/cloudshield_bundle.joblib` & `tier2_autoencoder.pt`
- `ml/metrics.json` (single source of truth for the **Our Results** page)

---

## Pages Included
1. **Home / Story** — 60-second Simple/Expert explanation + 3D-projected network globe + Who's Who (IaaS/PaaS/SaaS visibility).
2. **Live Lab** — 6-stage pipeline, WebSocket replay stream, safe replay buttons, Flow Inspector.
3. **Analyst Desk** — SQLite alert queue, Shadow Mode, per-tenant threshold sliders, persisted analyst feedback.
4. **Why Accuracy Lies** — interactive paper example (`TP 40, FN 10, FP 20, TN 930`) + 1M flows/day false-alert slider.
5. **Research** — 96 studies by category & year, 4-axis taxonomy, Table III (with `†` and `Not confirmed`), Tables IV–VI, interactive *Where to start* chooser.
6. **Our Results** — charts from `ml/metrics.json` only + 7-step evaluation protocol checklist.
7. **Upload & Test** — safe `.csv`-only upload (max 2 MB, never loads pickle/model files).
8. **About & Limitations** — disclaimers + AI assistance acknowledgment.

---

## Tests & CI
```powershell
pytest backend/tests/ -v
cd frontend && npm run lint && npm run build
```
GitHub Actions runs both automatically on every push/PR via `.github/workflows/ci.yml`.
