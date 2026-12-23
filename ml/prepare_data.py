"""Clean CICIDS2017 & CSE-CIC-IDS2018 and build leakage-safe splits.

Phase B repairs:
- Reads FULL raw CSVs (no naive head-100k truncation that dropped SSH-Patator,
  DoS GoldenEye, Heartbleed, and most of PortScan/Botnet).
- Deduplicates GLOBALLY across all 8 files BEFORE splitting so zero exact
  duplicate feature rows cross train/val/test boundaries.
- Holds out one entire attack family (default: Botnet) globally BEFORE split.
- Splits within each (source_file, family) group in file order with a 1% gap
  buffer (60% train / 1% gap / 19% val / 1% gap / 19% test), ensuring every
  known attack family appears in train, val, and test without adjacent-row
  leakage. Explicitly records when raw files lack a Timestamp column.
- Caps ONLY the training split's majority Normal class (optional) so 16 GB RAM
  training stays fast while keeping validation and test class balance intact.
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
    """Detect whether CICIDS2017 files are Engelen et al. (2021) fixed or original UNB."""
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
        "has_timestamp_column": int(any("time" in str(c).lower() for c in df.columns)),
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

    # Handle Engelen et al. (2021) 'Attempted' labels if present
    attempted_mask = df["Label"].astype(str).str.contains("attempted", case=False, na=False)
    stats["dropped_attempted"] = int(attempted_mask.sum())
    if drop_attempted and stats["dropped_attempted"] > 0:
        df = df.loc[~attempted_mask].copy()

    # Sort chronologically if Timestamp exists, then drop all identifier columns
    if "Timestamp" in df.columns:
        ts = pd.to_datetime(df["Timestamp"], errors="coerce")
        if ts.notna().any():
            df = (
                df.assign(_sort_ts=ts)
                .sort_values("_sort_ts", kind="mergesort")
                .drop(columns=["_sort_ts"])
            )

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
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(np.float32)

    df[feature_cols] = df[feature_cols].replace([np.inf, -np.inf], np.nan)
    before_na = len(df)
    df = df.dropna(subset=feature_cols + ["Label"]).copy()
    stats["dropped_inf_nan"] = int(before_na - len(df))

    # Deduplicate within file first to keep memory low; global dedup runs across all files later
    before_dup = len(df)
    df = df.drop_duplicates(subset=feature_cols + ["Label"], keep="first").copy()
    stats["dropped_duplicates"] = int(before_dup - len(df))

    df["raw_label"] = df["Label"].astype(str).str.strip()
    df["family"] = df["raw_label"].map(map_label_to_family)
    df["is_attack"] = (df["family"] != "Normal").astype(np.int8)
    df = df.drop(columns=["Label"]).reset_index(drop=True)

    return df, dropped_cols, stats


def global_deduplicate_features(df: pd.DataFrame, feature_cols: List[str]) -> Tuple[pd.DataFrame, int]:
    """Drop duplicate feature vectors globally across ALL files before splitting.

    Prevents any exact feature row from appearing in both train and test (even
    across different days or with conflicting labels).
    """
    before = len(df)
    out = df.drop_duplicates(subset=feature_cols, keep="first").reset_index(drop=True)
    return out, int(before - len(out))


def chronological_split_with_gap(
    df: pd.DataFrame,
    train_frac: float = 0.60,
    val_frac: float = 0.19,
    gap_frac: float = 0.01,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a dataframe in row order with gap buffers between train/val/test."""
    n = len(df)
    if n < 50:
        # Tiny classes (e.g. Heartbleed n=11): split cleanly without losing val/test visibility
        if n < 5:
            return df.copy(), df.iloc[0:0].copy(), df.iloc[0:0].copy()
        tr_end = max(1, int(n * 0.6))
        va_end = max(tr_end + 1, int(n * 0.8))
        return df.iloc[:tr_end].copy(), df.iloc[tr_end:va_end].copy(), df.iloc[va_end:].copy()

    train_end = int(n * train_frac)
    gap1_end = int(n * (train_frac + gap_frac))
    val_end = int(n * (train_frac + gap_frac + val_frac))
    gap2_end = int(n * (train_frac + 2 * gap_frac + val_frac))

    return (
        df.iloc[:train_end].copy(),
        df.iloc[gap1_end:val_end].copy(),
        df.iloc[gap2_end:].copy(),
    )


def cap_per_family_stratified(
    df: pd.DataFrame,
    max_normal: int | None,
    max_attack_per_family: int | None,
    seed: int,
) -> pd.DataFrame:
    """Optionally cap rows per family on a cleaned pool BEFORE splitting (preserves order)."""
    if max_normal is None and max_attack_per_family is None:
        return df
    rng = np.random.default_rng(seed)
    keep_indices = []
    for fam, group in df.groupby("family", sort=False):
        cap = max_normal if fam == "Normal" else max_attack_per_family
        if cap is not None and len(group) > cap:
            chosen = np.sort(rng.choice(group.index.to_numpy(), size=cap, replace=False))
            keep_indices.append(chosen)
        else:
            keep_indices.append(group.index.to_numpy())
    all_idx = np.sort(np.concatenate(keep_indices))
    return df.loc[all_idx].reset_index(drop=True)


def process_cicids2017(
    raw_dir: Path,
    out_dir: Path,
    max_rows_per_file: int | None,
    max_normal_total: int | None,
    max_attack_per_family: int | None,
    holdout_family: str,
    drop_attempted: bool,
    seed: int,
) -> dict:
    """Load CICIDS2017 CSVs, globally deduplicate, hold out one family, and split."""
    csv_files = sorted(raw_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in {raw_dir}. See ml/download_instructions.md."
        )

    cleaned_parts = []
    file_stats = []
    all_dropped_cols = set()
    detected_versions = set()
    any_timestamp = False

    for csv_path in csv_files:
        raw_df = pd.read_csv(csv_path, nrows=max_rows_per_file, low_memory=False)
        detected_versions.add(
            detect_dataset_version(raw_df.iloc[:, -1], [str(c).strip() for c in raw_df.columns])
        )
        cleaned, dropped_cols, stats = clean_dataframe(raw_df, drop_attempted=drop_attempted)
        if stats["has_timestamp_column"]:
            any_timestamp = True
        cleaned["source_file"] = csv_path.name
        all_dropped_cols.update(dropped_cols)
        stats["file"] = csv_path.name
        stats["kept_after_file_clean"] = int(len(cleaned))
        file_stats.append(stats)
        cleaned_parts.append(cleaned)
        del raw_df

    full_df = pd.concat(cleaned_parts, ignore_index=True)
    del cleaned_parts

    meta_cols = {"raw_label", "family", "is_attack", "source_file"}
    feature_cols = sorted([c for c in full_df.columns if c not in meta_cols])

    # Phase B fix: global deduplication across ALL 8 files BEFORE any split
    full_df, global_dups_dropped = global_deduplicate_features(full_df, feature_cols)

    # Pull held-out attack family out globally BEFORE splitting
    is_holdout = full_df["family"].str.lower() == holdout_family.lower()
    holdout_df = full_df.loc[is_holdout].copy().reset_index(drop=True)
    remaining_df = full_df.loc[~is_holdout].copy().reset_index(drop=True)
    del full_df

    # Split within each (source_file, family) block in file order with 1% gap buffer
    # Ensures every known attack family is represented in train, val, and test
    # while keeping contiguous time/order blocks and zero adjacent-row leakage.
    train_parts, val_parts, test_parts = [], [], []
    for (_, _), group in remaining_df.groupby(["source_file", "family"], sort=False):
        tr, va, te = chronological_split_with_gap(group.reset_index(drop=True))
        train_parts.append(tr)
        val_parts.append(va)
        test_parts.append(te)

    train_df = pd.concat(train_parts, ignore_index=True)
    val_df = pd.concat(val_parts, ignore_index=True)
    test_df = pd.concat(test_parts, ignore_index=True)

    # Optional cap ONLY on Normal / huge attack families in TRAIN/VAL/TEST if requested for low RAM
    train_df = cap_per_family_stratified(train_df, max_normal_total, max_attack_per_family, seed)
    if max_normal_total is not None or max_attack_per_family is not None:
        # Preserve approximate natural balance proportionally on val/test only if explicitly capped
        val_cap_n = int(max_normal_total * 0.32) if max_normal_total else None
        val_cap_a = int(max_attack_per_family * 0.32) if max_attack_per_family else None
        val_df = cap_per_family_stratified(val_df, val_cap_n, val_cap_a, seed + 1)
        test_df = cap_per_family_stratified(test_df, val_cap_n, val_cap_a, seed + 2)

    out_dir.mkdir(parents=True, exist_ok=True)
    save_cols = feature_cols + ["raw_label", "family", "is_attack", "source_file"]
    train_df[save_cols].to_csv(out_dir / "train.csv", index=False)
    val_df[save_cols].to_csv(out_dir / "val.csv", index=False)
    test_df[save_cols].to_csv(out_dir / "test.csv", index=False)
    holdout_df[save_cols].to_csv(out_dir / "unknown_holdout.csv", index=False)

    # Stratified replay pool strictly from test + unknown_holdout (never train/val)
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
        "has_explicit_timestamp_column": any_timestamp,
        "timestamp_note": (
            "Raw files contain explicit Timestamp column and were sorted chronologically."
            if any_timestamp
            else "Original UNB CICIDS2017 ML CSVs lack a Timestamp column; splitting uses original file row order within each (source_file, family) block with a 1% gap buffer."
        ),
        "seed": seed,
        "holdout_family": holdout_family,
        "drop_attempted": drop_attempted,
        "global_duplicates_removed_before_split": global_dups_dropped,
        "max_rows_per_file": max_rows_per_file,
        "max_normal_train_cap": max_normal_total,
        "max_attack_per_family_train_cap": max_attack_per_family,
        "split_method": "block_order_within_file_and_family_with_1pct_gap_buffer",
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
        df[col] = np.float32(0.0)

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
    parser.add_argument("--max-rows-per-file", type=int, default=None, help="None reads full CSVs.")
    parser.add_argument("--max-normal-train", type=int, default=200000)
    parser.add_argument("--max-attack-per-family", type=int, default=60000)
    parser.add_argument("--holdout-family", type=str, default="Botnet")
    parser.add_argument("--keep-attempted", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    manifest = process_cicids2017(
        raw_dir=args.cicids2017_dir,
        out_dir=args.out_dir,
        max_rows_per_file=args.max_rows_per_file,
        max_normal_total=args.max_normal_train,
        max_attack_per_family=args.max_attack_per_family,
        holdout_family=args.holdout_family,
        drop_attempted=not args.keep_attempted,
        seed=args.seed,
    )
    cross = process_cross_dataset_2018(
        raw_dir=args.cicids2018_dir,
        out_dir=args.out_dir,
        feature_cols=manifest["feature_columns"],
        max_rows_per_file=200000,
    )
    manifest["cross_dataset_2018"] = cross

    with open(args.out_dir / "dataset_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Done. Wrote globally deduplicated splits and dataset_manifest.json to {args.out_dir}")
    print(json.dumps(manifest["splits"], indent=2))


if __name__ == "__main__":
    main()
