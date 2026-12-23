"""Cited data extracted verbatim from the author's research paper (.docx).

Source: Cloud_Based_Intrusion_Detection_IEEE_Paper.docx
Title: "Cloud-Based Intrusion Detection Using Machine Learning: A Systematic
        Review, Comparative Analysis, and Research Roadmap"
Author: Mudassir Ahmed, Department of Computer Science, SMIU Karachi.

Every qualitative rating is marked as the author's judgement.
Every unverified reported figure keeps its exact † mark and "Not confirmed" text.
"""

from __future__ import annotations

PAPER_DATA = {
    "title": "Cloud-Based Intrusion Detection Using Machine Learning: A Systematic Review, Comparative Analysis, and Research Roadmap",
    "author": "Mudassir Ahmed",
    "affiliation": "Department of Computer Science, Sindh Madressatul Islam University, Karachi, Pakistan",
    "status_note": "Conceptual architecture proposal — not validated in the original paper. This website is a first prototype, not proof that it works.",
    "acknowledgment": "An AI assistant (Claude, Anthropic) helped organise the literature list, draft the text, and format this paper, with instructor permission. The author reviewed the content and is responsible for it. This demo website was also built with AI assistance.",
    "corpus_summary": {
        "initial_records": 100,
        "duplicates_removed": 3,
        "off_topic_removed": 1,
        "off_topic_reason": "water-quality prediction (not intrusion detection)",
        "unique_studies": 96,
        "years_span": "2021–2026",
        "pct_2025_2026": 76.0,
    },
    "table_1_corpus_by_category": [
        {"category": "Surveys and systematic reviews", "refs": "[1]–[20]", "count": 20},
        {"category": "Classical ML (SVM, RF, KNN)", "refs": "[21]–[39]", "count": 19},
        {"category": "Deep learning", "refs": "[40]–[64]", "count": 25},
        {"category": "Ensemble and hybrid", "refs": "[65]–[78]", "count": 14},
        {"category": "Federated and multi-cloud", "refs": "[79]–[89]", "count": 11},
        {"category": "DDoS and benchmark studies", "refs": "[90]–[94], [95], [96]", "count": 7},
    ],
    "studies_by_year": [
        {"year": "2021", "count": 2},
        {"year": "2022", "count": 5},
        {"year": "2023", "count": 5},
        {"year": "2024", "count": 11},
        {"year": "2025", "count": 44},
        {"year": "2026", "count": 29},
    ],
    "taxonomy_four_axes": [
        {"axis": "Detection paradigm", "values": ["Signature", "Anomaly", "Hybrid"]},
        {"axis": "Learning method", "values": ["Classical", "Deep", "Ensemble", "Federated"]},
        {"axis": "Feature strategy", "values": ["None", "Filter", "Wrapper", "Metaheuristic", "Learned"]},
        {"axis": "Deployment setting", "values": ["Single cloud", "Multi-tenant", "Multi-cloud", "Cloud-IoT"]},
    ],
    "table_2_datasets": [
        {"dataset": "KDD'99 / NSL-KDD", "note": "KDD'99 contains many redundant records. NSL-KDD was created to fix this, but its authors note it may not represent real networks [97]."},
        {"dataset": "UNSW-NB15", "note": "Real normal traffic mixed with synthetic attacks; nine attack types; 49 features [98]."},
        {"dataset": "CICIDS2017", "note": "Introduced in [99]. Used in [35], [38]; [35] studies preprocessing on its imbalanced traffic."},
        {"dataset": "CSE-CIC-IDS2018", "note": "Named in survey [10]; not verified here."},
        {"dataset": "TON-IoT", "note": "Named in [10]; used in cloud-IoT studies [41], [46]."},
    ],
    "worked_example": {
        "note": "Paper Section IV.B illustrative example (not a measured benchmark).",
        "normal_flows": 950,
        "attack_flows": 50,
        "tp": 40,
        "fn": 10,
        "fp": 20,
        "tn": 930,
        "accuracy": 97.0,
        "precision": 66.7,
        "recall": 80.0,
        "fpr": 2.1,
        "mcc": 0.715,
        "scale_example": "At 1,000,000 normal flows/day: 2.1% FPR ≈ 21,000 false alerts/day; 0.02% FPR ≈ 200 false alerts/day.",
    },
    "table_3_reported_results": {
        "section_label": "Results reported by other studies (as stated by authors — NOT our measurements)",
        "footnote": "† Taken from the compiled source list; not checked against the full paper. [22] was confirmed. [47] appears to be a PeerJ Computer Science article. Values were not reproduced.",
        "rows": [
            {"ref": "[22]", "method": "RF, reduced features", "result": "98.3% / 99.99%", "setting": "NSL-KDD / Bot-IoT", "verified": True},
            {"ref": "[26] †", "method": "Random Forest", "result": "99.5% acc.", "setting": "Cloud comm.", "verified": False},
            {"ref": "[76]", "method": "AdaBoost select. + RBFNN", "result": "Not confirmed", "setting": "NSL-KDD, CICIDS2017", "verified": False},
            {"ref": "[39] †", "method": "Ensemble IDS/IPS", "result": "99.2% acc.; 0.02% FPR", "setting": "Cloud", "verified": False},
            {"ref": "[44] †", "method": "CapsNet–LSTM", "result": "99.9% acc.", "setting": "Multi-tenant DDoS", "verified": False},
            {"ref": "[46] †", "method": "LSTM + GRU", "result": "98.68% acc.; 0.01% FNR", "setting": "Cloud IIoT", "verified": False},
            {"ref": "[47] †", "method": "Siamese Bi-LSTM + SHAP", "result": "99.45% F1", "setting": "IoT networks", "verified": False},
            {"ref": "[49] †", "method": "ML + DL + autoencoder", "result": "99.99% acc.", "setting": "Zero-day", "verified": False},
            {"ref": "[82] †", "method": "Federated tenant-aware", "result": "99.0% acc.; 0.8% FPR", "setting": "Multi-tenant", "verified": False},
        ],
    },
    "table_4_family_comparison": {
        "disclaimer": "Author's general judgement based on reported results; not measured in the paper.",
        "rows": [
            {"family": "Classical ML", "accuracy": "Med–high", "cost": "Low", "explainable": "High", "main_weakness": "Depends on good features"},
            {"family": "Deep learning", "accuracy": "High", "cost": "Med–high", "explainable": "Low", "main_weakness": "Needs much data and tuning"},
            {"family": "Ensemble / hybrid", "accuracy": "Very high", "cost": "High", "explainable": "Low–med", "main_weakness": "Many parts; may overfit one dataset"},
            {"family": "Federated", "accuracy": "Med–high", "cost": "High (comm.)", "explainable": "Varies", "main_weakness": "Uneven client data; cost of privacy"},
        ],
    },
    "table_5_attention_by_topic": {
        "disclaimer": "Author's judgement from titles and summaries, not a quantitative count.",
        "rows": [
            {"topic": "Feature selection and tuning", "attention": "High"},
            {"topic": "Ensembles and hybrids", "attention": "High"},
            {"topic": "DDoS detection", "attention": "High"},
            {"topic": "Federated learning", "attention": "Medium, growing"},
            {"topic": "Zero-day / unsupervised detection", "attention": "Medium"},
            {"topic": "Explainability", "attention": "Low"},
            {"topic": "Adversarial testing", "attention": "Low"},
            {"topic": "Drift and continual learning", "attention": "Low"},
            {"topic": "Realistic cloud data", "attention": "Low"},
            {"topic": "Cost and latency reporting", "attention": "Low"},
            {"topic": "Reproducibility", "attention": "Low"},
        ],
    },
    "table_6_where_to_start": {
        "disclaimer": "Author's judgement, not an experimental result.",
        "rows": [
            {"situation": "Limited compute", "start_with": "RF or boosted trees [26], [37]"},
            {"situation": "Unknown (zero-day) attacks", "start_with": "Autoencoder plus RF [51]"},
            {"situation": "Many different tenants", "start_with": "Tenant-aware model [44], [82]"},
            {"situation": "Data cannot leave sites", "start_with": "FL with privacy protection [79], [83], [84]"},
            {"situation": "Alerts must be explained", "start_with": "Trees plus SHAP or LIME [47], [70]"},
            {"situation": "Mainly DDoS", "start_with": "CNN or GRU models [88], [92]"},
            {"situation": "Several clouds", "start_with": "Cross-cloud log correlation [86], [87]"},
        ],
    },
    "evaluation_protocol_7_steps": [
        {"step": 1, "label": "Use at least two modern datasets and test across datasets", "status": "implemented_awaiting_data", "note": "CICIDS2017 + CSE-CIC-IDS2018 pipeline implemented; run after downloading CSVs."},
        {"step": 2, "label": "Split by time or capture session", "status": "done", "note": "Chronological split within each day with 1% gap buffer + full holdout family."},
        {"step": 3, "label": "Report per-class precision/recall, macro-F1, FPR at fixed recall, PR-AUC, MCC (mean ± std over runs)", "status": "implemented_awaiting_data", "note": "Computed over ≥3 seeds in train_evaluate.py."},
        {"step": 4, "label": "Report latency, throughput, and memory on named hardware", "status": "implemented_awaiting_data", "note": "p50/p95 ms/flow, flows/sec, peak RAM, CPU metadata saved to metrics.json."},
        {"step": 5, "label": "Run ablation tests on selectors, optimisers, and ensemble members", "status": "partial", "note": "Compares Tier 1 only vs Tier 2 only vs Two-tier, and anomaly route off vs on. Feature-selector ablation left for future work."},
        {"step": 6, "label": "Test with adversarial inputs and simulated drift", "status": "not_done", "note": "Not yet implemented in this first prototype; documented as a limitation."},
        {"step": 7, "label": "Share code, seeds, and settings", "status": "done", "note": "All scripts, default seeds [42, 100, 2026], and dataset_manifest.json are committed/generated."},
    ],
    "key_references": [
        "[22] H. Attou, A. Guezzaz, S. Benkirane, M. Azrour, and Y. Farhaoui, 'Cloud-based intrusion detection approach using machine learning techniques,' Big Data Min. Anal., vol. 6, no. 3, pp. 311–320, 2023, doi: 10.26599/BDMA.2022.9020038.",
        "[76] H. Attou, A. Guezzaz, S. Benkirane, and M. Azrour, 'A new secure model for cloud environments using RBFNN and AdaBoost,' SN Comput. Sci., vol. 6, no. 2, 2025, doi: 10.1007/s42979-025-03691-1.",
        "[97] M. Tavallaee, E. Bagheri, W. Lu, and A. A. Ghorbani, 'A detailed analysis of the KDD CUP 99 data set,' IEEE CISDA, 2009, pp. 1–6, doi: 10.1109/CISDA.2009.5356528.",
        "[98] N. Moustafa and J. Slay, 'UNSW-NB15: A comprehensive data set for network intrusion detection systems,' MilCIS, 2015, pp. 1–6.",
        "[99] I. Sharafaldin, A. H. Lashkari, and A. A. Ghorbani, 'Toward generating a new intrusion detection dataset and intrusion traffic characterization,' ICISSP, 2018, pp. 108–116.",
    ],
}
