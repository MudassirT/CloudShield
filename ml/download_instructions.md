# Dataset Download Instructions, Licences & Citations

All traffic shown in CloudShield is a **replay of recorded public benchmark datasets**, never live cloud traffic.
Do **not** commit raw CSV files to git (`data/raw/` is gitignored).

---

## 1. CICIDS2017 (Training, Validation & In-Dataset Testing)

### Option A (Recommended): Engelen et al. (2021) Fixed Version
Original CICIDS2017 CSVs have known CICFlowMeter bugs (improper TCP `FIN`/`RST` flow termination, mislabelled `Attempted` flows, duplicates, NaN/Inf values).

- **Research page:** https://intrusion-detection.distrinet-research.be/
- **Fixed CICFlowMeter:** https://github.com/GintsEngelen/CICFlowMeter
- **Labelling & reproduction code:** https://github.com/GintsEngelen/WTMC2021-Code
- **Raw PCAPs (from UNB):** https://www.unb.ca/cic/datasets/ids-2017.html

> If you download the DistriNet fixed CSVs (often named `cicids2017_improved` / `monday.csv` … `friday.csv`), place them in `data/raw/cicids2017/`.

### Option B: Official UNB Pre-processed CSVs (`MachineLearningCSV.zip`)
- **Official page:** https://www.unb.ca/cic/datasets/ids-2017.html
- **Mirror:** `http://205.174.165.80/CICDataset/CIC-IDS-2017/Dataset/`
- Download `MachineLearningCSV.zip`, extract the 8 daily CSV files into:
  ```text
  CloudShield/data/raw/cicids2017/
  ```
- Expected filenames (original UNB):
  - `Monday-WorkingHours.pcap_ISCX.csv`
  - `Tuesday-WorkingHours.pcap_ISCX.csv`
  - `Wednesday-workingHours.pcap_ISCX.csv`
  - `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv`
  - `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv`
  - `Friday-WorkingHours-Morning.pcap_ISCX.csv`
  - `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv`
  - `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`

*(Note: `prepare_data.py` auto-detects both Option A and Option B schemas and records which version was used in `data/processed/dataset_manifest.json`.)*

### Licence & Citation (CICIDS2017)
UNB CIC permits redistribution and research use with proper citation:
- Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.* 4th ICISSP, pp. 108–116. DOI: `10.5220/0006639901080116`
- Canadian Institute for Cybersecurity (2017). *Intrusion Detection Evaluation Dataset (CICIDS2017).* University of New Brunswick. https://www.unb.ca/cic/datasets/ids-2017.html
- If using the fixed version, also cite: Engelen, G., Rimmer, V., & Joosen, W. (2021). *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study.* IEEE SPW (WTMC).

---

## 2. CSE-CIC-IDS2018 (Cross-Dataset Testing Sample)

- **Official UNB page:** https://www.unb.ca/cic/datasets/ids-2018.html
- **AWS Open Data Registry:** https://registry.opendata.aws/cse-cic-ids2018
- **S3 Bucket (no AWS account required):** `s3://cse-cic-ids2018/` (region `ca-central-1`)

### Download Just One or Two Processed CSVs (Save Disk & RAM)
List files:
```bash
aws s3 ls --no-sign-request "s3://cse-cic-ids2018/Processed Traffic Data for ML Algorithms/"
```
Example downloads (a mix of DDoS, Brute Force, Web Attack, Botnet — pick 2 files, ~300–500 MB each):
```bash
aws s3 cp --no-sign-request "s3://cse-cic-ids2018/Processed Traffic Data for ML Algorithms/Friday-02-03-2018_TrafficForML_CICFlowMeter.csv" data/raw/cse-cic-ids2018/
aws s3 cp --no-sign-request "s3://cse-cic-ids2018/Processed Traffic Data for ML Algorithms/Friday-16-02-2018_TrafficForML_CICFlowMeter.csv" data/raw/cse-cic-ids2018/
```
Place downloaded CSV(s) into:
```text
CloudShield/data/raw/cse-cic-ids2018/
```

### Licence & Citation (CSE-CIC-IDS2018)
UNB CIC permits redistribution and research use with proper citation and link back:
- *A Realistic Cyber Defense Dataset (CSE-CIC-IDS2018)*, Canadian Institute for Cybersecurity (CIC), University of New Brunswick (UNB), accessed via https://registry.opendata.aws/cse-cic-ids2018

---

## 3. Running Data Preparation

Once at least the CICIDS2017 CSVs are in `data/raw/cicids2017/`:
```bash
python ml/prepare_data.py --max-rows-per-file 100000 --holdout-family Botnet
```
Outputs written to `data/processed/`:
- `train.parquet` (or `.csv`), `val.parquet`, `test.parquet`
- `unknown_holdout.parquet` (held-out attack family never seen in training)
- `cross_test_2018.parquet` (if CSE-CIC-IDS2018 CSVs are present)
- `replay_pool.json` (small stratified test-set slice for the Live Lab replay buttons)
- `dataset_manifest.json` (exact row counts, class balance, version, dropped columns, split boundaries, random seed)
