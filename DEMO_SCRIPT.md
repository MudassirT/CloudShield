# CloudShield — 5-Minute Demo Script

1. **0:00–0:45 — Home / Story (Simple Mode)**
   - Point out the top honesty banner (*recorded replay, simulated tenants, conceptual prototype*).
   - Explain the airport analogy: Tier 1 = quick walk-through scanner, Tier 2 = detailed bag check.
   - Toggle **IaaS / PaaS / SaaS** in **Who's Who** to show what Provider, Tenant, Detector, and Analyst can see.

2. **0:45–1:45 — Why Accuracy Lies**
   - Show the paper's exact default: `TP 40, FN 10, FP 20, TN 930` → Accuracy `97.0%`, Precision `66.7%`, MCC `0.715`.
   - Click **Try 2.1% (~21,000)** vs. **Try 0.02% (~200)** on the 1M normal flows/day slider.

3. **1:45–2:45 — Research Page**
   - Show the 96-study category and year charts (76% from 2025–2026).
   - Point to **Table III** and explain why `†` and `Not confirmed` are kept verbatim.
   - Click one option in the **Where to Start** chooser.

4. **2:45–3:45 — Live Lab & Analyst Desk**
   - Switch to **Expert** mode to show technical labels (`RF`, `IsolationForest`, `HGB + PyTorch AE`, `SHAP`).
   - Show the 6-stage pipeline and replay buttons (note: requires prepared `replay_pool.json` + trained model for live scores).
   - Open **Analyst Desk**: adjust a tenant threshold slider and show Shadow Mode + `Correct / False alarm` SQLite feedback.

5. **3:45–4:30 — Our Results & Upload & Test**
   - Show **Our Results** (strictly reads `ml/metrics.json`) and the 7-step protocol checklist (highlight Step 6 honestly as not yet done).
   - Show **Upload & Test**: point out 2 MB `.csv`-only security rule (never loads pickle/model files).

6. **4:30–5:00 — About & Wrap-up**
   - Briefly mention DevOps: Docker Compose, GitHub Actions CI, pytest suite, and AI assistance acknowledgment.
