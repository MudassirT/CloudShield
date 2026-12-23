"""Clean CICIDS2017 & CSE-CIC-IDS2018 and build leakage-safe splits.

Designed for clarity and viva explainability:
- Drops identifier columns (IPs, Flow ID, Timestamp, Source Port) from features.
- Handles Engelen et al. (2021) label issues (Attempted flows, duplicates, Inf/NaN).
- Splits chronologically WITHIN each daily file with a small gap buffer between
  train/val/test so adjacent flows don't leak across splits, while still covering
  attacks that occur on only one day of CICIDS2017.
- Holds out one entire attack family (default: Botnet) from train/val so Phase 2
  can measure recall on an unseen ("unknown") attack family.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

# Canonical identifier columns that MUST NEVER be used as model features.
IDENTIFIER_COLUMNS_LOWER = {
    "flow id",
    "id",
    "src ip",
    "source ip",
    "dst ip",
    "destination ip",
    "src port",
    "source port",
    "timestamp",
    "simillarhttp",
    "similarhttp",
}

# Mapping from CSE-CIC-IDS2018 column names -> CICIDS2017 canonical names.
COLUMN_ALIASES_TO_CANONICAL: Dict[str, str] = {
    "dst port": "Destination Port",
    "protocol": "Protocol",
    "flow duration": "Flow Duration",
    "tot fwd pkts": "Total Fwd Packets",
    "tot bwd pkts": "Total Backward Packets",
    "totlen fwd pkts": "Total Length of Fwd Packets",
    "totlen bwd pkts": "Total Length of Bwd Packets",
    "fwd pkt len max": "Fwd Packet Length Max",
    "fwd pkt len min": "Fwd Packet Length Min",
    "fwd pkt len mean": "Fwd Packet Length Mean",
    "fwd pkt len std": "Fwd Packet Length Std",
    "bwd pkt len max": "Bwd Packet Length Max",
    "bwd pkt len min": "Bwd Packet Length Min",
    "bwd pkt len mean": "Bwd Packet Length Mean",
    "bwd pkt len std": "Bwd Packet Length Std",
    "flow byts/s": "Flow Bytes/s",
    "flow pkts/s": "Flow Packets/s",
    "flow iat mean": "Flow IAT Mean",
    "flow iat std": "Flow IAT Std",
    "flow iat max": "Flow IAT Max",
    "flow iat min": "Flow IAT Min",
    "fwd iat tot": "Fwd IAT Total",
    "fwd iat mean": "Fwd IAT Mean",
    "fwd iat std": "Fwd IAT Std",
    "fwd iat max": "Fwd IAT Max",
    "fwd iat min": "Fwd IAT Min",
    "bwd iat tot": "Bwd IAT Total",
    "bwd iat mean": "Bwd IAT Mean",
    "bwd iat std": "Bwd IAT Std",
    "bwd iat max": "Bwd IAT Max",
    "bwd iat min": "Bwd IAT Min",
    "fwd psh flags": "Fwd PSH Flags",
    "bwd psh flags": "Bwd PSH Flags",
    "fwd urg flags": "Fwd URG Flags",
    "bwd urg flags": "Bwd URG Flags",
    "fwd header len": "Fwd Header Length",
    "bwd header len": "Bwd Header Length",
    "fwd pkts/s": "Fwd Packets/s",
    "bwd pkts/s": "Bwd Packets/s",
    "pkt len min": "Min Packet Length",
    "pkt len max": "Max Packet Length",
    "pkt len mean": "Packet Length Mean",
    "pkt len std": "Packet Length Std",
    "pkt len var": "Packet Length Variance",
    "fin flag cnt": "FIN Flag Count",
    "syn flag cnt": "SYN Flag Count",
    "rst flag cnt": "RST Flag Count",
    "psh flag cnt": "PSH Flag Count",
    "ack flag cnt": "ACK Flag Count",
    "urg flag cnt": "URG Flag Count",
    "cwe flag count": "CWE Flag Count",
    "ece flag cnt": "ECE Flag Count",
    "down/up ratio": "Down/Up Ratio",
    "pkt size avg": "Average Packet Size",
    "fwd seg size avg": "Avg Fwd Segment Size",
    "bwd seg size avg": "Avg Bwd Segment Size",
    "fwd byts/b avg": "Fwd Avg Bytes/Bulk",
    "fwd pkts/b avg": "Fwd Avg Packets/Bulk",
    "fwd blk rate avg": "Fwd Avg Bulk Rate",
    "bwd byts/b avg": "Bwd Avg Bytes/Bulk",
    "bwd pkts/b avg": "Bwd Avg Packets/Bulk",
    "bwd blk rate avg": "Bwd Avg Bulk Rate",
    "subflow fwd pkts": "Subflow Fwd Packets",
    "subflow fwd byts": "Subflow Fwd Bytes",
    "subflow bwd pkts": "Subflow Bwd Packets",
    "subflow bwd byts": "Subflow Bwd Bytes",
    "init fwd win byts": "Init_Win_bytes_forward",
    "init bwd win byts": "Init_Win_bytes_backward",
    "fwd act data pkts": "act_data_pkt_fwd",
    "fwd seg size min": "min_seg_size_forward",
    "active mean": "Active Mean",
    "active std": "Active Std",
    "active max": "Active Max",
    "active min": "Active Min",
    "idle mean": "Idle Mean",
    "idle std": "Idle Std",
    "idle max": "Idle Max",
    "idle min": "Idle Min",
    "label": "Label",
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and align CSE-CIC-IDS2018 names to CICIDS2017 names."""
    renamed = {}
    for col in df.columns:
        clean = str(col).strip()
        key = clean.lower()
        renamed[col] = COLUMN_ALIASES_TO_CANONICAL.get(key, clean)
    out = df.rename(columns=renamed)
    # Remove duplicate columns created by CICFlowMeter (e.g. Fwd Header Length.1)
    out = out.loc[:, ~out.columns.duplicated()]
    return out


def map_label_to_family(raw_label: str) -> str:
    """Map raw CICIDS2017/2018 attack names into clean CloudShield families."""
    text = str(raw_label).strip().lower()
    if text == "benign" or text == "normal":
        return "Normal"
    if "ddos" in text:
        return "DDoS"
    if "dos" in text:
        return "DoS"
    if "portscan" in text or "port scan" in text:
        return "PortScan"
    if "patator" in text or "brute force" in text or "bruteforce" in text:
        return "BruteForce"
    if "web attack" in text or "xss" in text or "sql injection" in text:
        return "WebAttack"
    if "bot" in text:
        return "Botnet"
    if "infilt" in text:
        return "Infiltration"
    if "heartbleed" in text:
        return "Heartbleed"
    return "OtherAttack"


def detect_dataset_version(labels: pd.Series, columns: List[str]) -> str:
    """Guess whether CICIDS2017 files are Engelen et al. (2021) fixed or original UNB."""
    has_attempted = labels.astype(str).str.contains("attempted", case=False, na=False).any()
    if has_attempted or "Src Port" in columns or "Flow ID" in columns:
        return "cicids2017_engelen2021_improved_or_labelled"
    return "cicids2017_unb_original_ml_csv"


def clean_dataframe(
    df: pd.DataFrame,
    drop_attempted: bool = True,
) -> Tuple[pd.DataFrame, List[str], Dict[str, int]]:
    """Clean one CSV dataframe: normalize cols, drop IDs, clean Inf/NaN, deduplicate."""
    stats = {
        "raw_rows": int(len(df)),
        "dropped_header_rows": 0,
        "dropped_attempted": 0,
        "dropped_inf_nan": 0,
        "dropped_duplicates": 0,
    }
    df = normalize_columns(df)
    if "Label" not in df.columns:
        raise ValueError("Missing 'Label' column after normalization.")

    # Drop repeated header rows (known issue in CSE-CIC-IDS2018 CSVs)
    header_mask = df["Label"].astype(str).str.strip().str.lower() == "label"
    stats["dropped_header_rows"] = int(header_mask.sum())
    df = df.loc[~header_mask].copy()

    # Handle Engelen et al. (2021) 'Attempted' labels
    attempted_mask = df["Label"].astype(str).str.contains("attempted", case=False, na=False)
    stats["dropped_attempted"] = int(attempted_mask.sum())
    if drop_attempted and stats["dropped_attempted"] > 0:
        df = df.loc[~attempted_mask].copy()

    # Sort chronologically if Timestamp exists, then drop all identifier columns
    if "Timestamp" in df.columns:
        ts = pd.to_datetime(df["Timestamp"], errors="coerce")
        if ts.notna().any():
            df = df.assign(_sort_ts=ts).sort_values("_sort_ts", kind="mergesort").drop(columns=["_sort_ts"])

    dropped_cols: List[str] = []
    keep_cols: List[str] = []
    for col in df.columns:
        if col == "Label":
            keep_cols.append(col)
        elif col.lower() in IDENTIFIER_COLUMNS_LOWER or col.endswith(".1"):
            dropped_cols.append(col)
        else:
            keep_cols.append(col)
    df = df[keep_cols].copy()

    feature_cols = [c for c in df.columns if c != "Label"]
    for col in feature_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df[feature_cols] = df[feature_cols].replace([np.inf, -np.inf], np.nan)
    before_na = len(df)
    df = df.dropna(subset=feature_cols + ["Label"]).copy()
    stats["dropped_inf_nan"] = int(before_na - len(df))

    # Deduplicate on feature values BEFORE splitting to prevent duplicate leakage
    before_dup = len(df)
    df = df.drop_duplicates(subset=feature_cols + ["Label"], keep="first").copy()
    stats["dropped_duplicates"] = int(before_dup - len(df))

    df["raw_label"] = df["Label"].astype(str).str.strip()
    df["family"] = df["raw_label"].map(map_label_to_family)
    df["is_attack"] = (df["family"] != "Normal").astype(int)
    df = df.drop(columns=["Label"]).reset_index(drop=True)

    return df, dropped_cols, stats


def chronological_split_with_gap(
    df: pd.DataFrame,
    train_frac: float = 0.60,
    val_frac: float = 0.19,
    gap_frac: float = 0.01,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a single day's dataframe in time order with gap buffers between splits."""
    n = len(df)
    if n < 50:
        # Too small to apply a meaningful gap buffer; put into train only.
        return df.copy(), df.iloc[0:0].copy(), df.iloc[0:0].copy()

    train_end = int(n * train_frac)
    gap1_end = int(n * (train_frac + gap_frac))
    val_end = int(n * (train_frac + gap_frac + val_frac))
    gap2_end = int(n * (train_frac + 2 * gap_frac + val_frac))

    train_df = df.iloc[:train_end].copy()
    val_df = df.iloc[gap1_end:val_end].copy()
    test_df = df.iloc[gap2_end:].copy()
    return train_df, val_df, test_df


def process_cicids2017(
    raw_dir: Path,
    out_dir: Path,
    max_rows_per_file: int | None,
    holdout_family: str,
    drop_attempted: bool,
    seed: int,
) -> dict:
    """Load all CICIDS2017 CSVs, clean, split chronologically, and hold out one family."""
    csv_files = sorted(raw_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in {raw_dir}. See ml/download_instructions.md."
        )

    train_parts, val_parts, test_parts, holdout_parts = [], [], [], []
    file_stats = []
    all_dropped_cols = set()
    detected_versions = set()

    for csv_path in csv_files:
        raw_df = pd.read_csv(csv_path, nrows=max_rows_per_file, low_memory=False)
        detected_versions.add(detect_dataset_version(raw_df.iloc[:, -1], [str(c).strip() for c in raw_df.columns]))
        cleaned, dropped_cols, stats = clean_dataframe(raw_df, drop_attempted=drop_attempted)
        cleaned["source_file"] = csv_path.name
        all_dropped_cols.update(dropped_cols)

        # Pull held-out attack family out BEFORE splitting so it never enters train/val
        is_holdout = cleaned["family"].str.lower() == holdout_family.lower()
        if is_holdout.any():
            holdout_parts.append(cleaned.loc[is_holdout].copy())
            cleaned = cleaned.loc[~is_holdout].copy()

        tr, va, te = chronological_split_with_gap(cleaned)
        train_parts.append(tr)
        val_parts.append(va)
        test_parts.append(te)

        stats["file"] = csv_path.name
        stats["kept_rows"] = int(len(cleaned))
        stats["holdout_rows"] = int(is_holdout.sum())
        file_stats.append(stats)

    train_df = pd.concat(train_parts, ignore_index=True)
    val_df = pd.concat(val_parts, ignore_index=True)
    test_df = pd.concat(test_parts, ignore_index=True)
    holdout_df = pd.concat(holdout_parts, ignore_index=True) if holdout_parts else train_df.iloc[0:0].copy()

    # Keep only common numeric feature columns across all files
    meta_cols = {"raw_label", "family", "is_attack", "source_file"}
    feature_cols = sorted([c for c in train_df.columns if c not in meta_cols])

    out_dir.mkdir(parents=True, exist_ok=True)
    save_cols = feature_cols + ["raw_label", "family", "is_attack", "source_file"]
    train_df[save_cols].to_csv(out_dir / "train.csv", index=False)
    val_df[save_cols].to_csv(out_dir / "val.csv", index=False)
    test_df[save_cols].to_csv(out_dir / "test.csv", index=False)
    holdout_df[save_cols].to_csv(out_dir / "unknown_holdout.csv", index=False)

    # Save a small stratified replay pool for Phase 3/4 Live Lab (from test + holdout only!)
    replay_source = pd.concat([test_df, holdout_df], ignore_index=True)
    replay_samples = []
    rng = np.random.default_rng(seed)
    for fam, group in replay_source.groupby("family"):
        n_pick = min(len(group), 40)
        idx = rng.choice(group.index.to_numpy(), size=n_pick, replace=False)
        for row in group.loc[idx, save_cols].to_dict(orient="records"):
            replay_samples.append(row)
    with open(out_dir / "replay_pool.json", "w", encoding="utf-8") as f:
        json.dump(replay_samples, f)

    manifest = {
        "dataset_version": sorted(detected_versions),
        "seed": seed,
        "holdout_family": holdout_family,
        "drop_attempted": drop_attempted,
        "split_method": "chronological_within_day_with_1pct_gap_buffer",
        "dropped_identifier_columns": sorted(all_dropped_cols),
        "feature_count": len(feature_cols),
        "feature_columns": feature_cols,
        "splits": {
            "train": {"rows": int(len(train_df)), "families": train_df["family"].value_counts().to_dict()},
            "val": {"rows": int(len(val_df)), "families": val_df["family"].value_counts().to_dict()},
            "test": {"rows": int(len(test_df)), "families": test_df["family"].value_counts().to_dict()},
            "unknown_holdout": {"rows": int(len(holdout_df)), "families": holdout_df["family"].value_counts().to_dict()},
        },
        "files": file_stats,
    }
    return manifest


def process_cross_dataset_2018(
    raw_dir: Path,
    out_dir: Path,
    feature_cols: List[str],
    max_rows_per_file: int | None,
) -> dict | None:
    """Clean CSE-CIC-IDS2018 CSV(s) and align columns to CICIDS2017 feature schema."""
    csv_files = sorted(raw_dir.glob("*.csv"))
    if not csv_files:
        return None

    parts = []
    for csv_path in csv_files:
        raw_df = pd.read_csv(csv_path, nrows=max_rows_per_file, low_memory=False)
        cleaned, _, _ = clean_dataframe(raw_df, drop_attempted=True)
        cleaned["source_file"] = csv_path.name
        parts.append(cleaned)

    df = pd.concat(parts, ignore_index=True)
    common_cols = [c for c in feature_cols if c in df.columns]
    missing_cols = [c for c in feature_cols if c not in df.columns]
    for col in missing_cols:
        df[col] = 0.0

    save_cols = feature_cols + ["raw_label", "family", "is_attack", "source_file"]
    df[save_cols].to_csv(out_dir / "cross_test_2018.csv", index=False)
    return {
        "files": [p.name for p in csv_files],
        "rows": int(len(df)),
        "matched_features": len(common_cols),
        "missing_features_zero_filled": missing_cols,
        "families": df["family"].value_counts().to_dict(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and split CICIDS2017 / CSE-CIC-IDS2018.")
    parser.add_argument("--cicids2017-dir", type=Path, default=Path("data/raw/cicids2017"))
    parser.add_argument("--cicids2018-dir", type=Path, default=Path("data/raw/cse-cic-ids2018"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--max-rows-per-file", type=int, default=100000)
    parser.add_argument("--holdout-family", type=str, default="Botnet")
    parser.add_argument("--keep-attempted", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    manifest = process_cicids2017(
        raw_dir=args.cicids2017_dir,
        out_dir=args.out_dir,
        max_rows_per_file=args.max_rows_per_file,
        holdout_family=args.holdout_family,
        drop_attempted=not args.keep_attempted,
        seed=args.seed,
    )
    cross = process_cross_dataset_2018(
        raw_dir=args.cicids2018_dir,
        out_dir=args.out_dir,
        feature_cols=manifest["feature_columns"],
        max_rows_per_file=args.max_rows_per_file,
    )
    manifest["cross_dataset_2018"] = cross

    with open(args.out_dir / "dataset_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Done. Wrote splits and dataset_manifest.json to {args.out_dir}")


if __name__ == "__main__":
    main()
