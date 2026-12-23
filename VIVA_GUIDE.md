# CloudShield — Viva Guide (English & Roman Urdu)

Simple, honest answers you can explain clearly in your viva.

---

## Q1: What is CloudShield in one sentence?
- **English:** It is a first prototype of a two-tier cloud intrusion detection system based on my review paper of 96 studies. It uses a fast scanner first and sends only suspicious or unusual traffic to a deeper check.
- **Roman Urdu:** Yeh mere 96 papers ke review par based two-tier cloud intrusion detection system ka pehla prototype hai. Pehle fast scanner har flow check karta hai, aur sirf suspicious ya ajeeb traffic ko deep check ke liye bhejta hai.

## Q2: Why use two tiers instead of one big model?
- **English:** Running a heavy model on every flow is slow and expensive. With two tiers, most safe traffic stops at Tier 1. Total cost follows `C = c1 + p × c2`, where `p` is the fraction escalated to Tier 2.
- **Roman Urdu:** Har flow par heavy model chalana slow aur mehnga hai. Two tiers mein zyada tar safe traffic Tier 1 par hi ruk jata hai. Cost formula hai `C = c1 + p × c2`, jahan `p` wo hissa hai jo Tier 2 tak jata hai.

## Q3: What if Tier 1 misses a brand-new ("zero-day") attack?
- **English:** That is a real weakness of supervised Tier 1 models. We added an `IsolationForest` trained on normal traffic only. If a flow looks unusual, it gets escalated to Tier 2 even if Tier 1 called it normal.
- **Roman Urdu:** Supervised Tier 1 naya attack miss kar sakta hai. Is liye hum ne sirf normal traffic par trained `IsolationForest` add kiya. Agar flow ajeeb lage to woh Tier 2 par zaroor jata hai chahe Tier 1 ne usay normal kaha ho.

## Q4: Why is 97% accuracy misleading?
- **English:** Attacks are rare. In my paper's example (950 normal, 50 attack), flagging 20 normal flows and catching 40 attacks gives 97.0% accuracy, but precision is only 66.7% and MCC is 0.715. At 1 million normal flows/day, 2.1% FPR means ~21,000 false alerts daily.
- **Roman Urdu:** Attacks kam hote hain. Paper ki example mein (950 normal, 50 attack), 40 attacks pakarne aur 20 ghalat alarms par accuracy 97.0% aati hai, lekin precision sirf 66.7% aur MCC 0.715 hai. 1 million flows/day par 2.1% FPR ka matlab ~21,000 false alerts rozana hai.

## Q5: How did you prevent data leakage?
- **English:** We dropped identifiers (IPs, Flow IDs, Timestamps), removed duplicates and `Inf`/`NaN` *before* splitting, split chronologically within each day with a 1% gap buffer, fit `RobustScaler` on training data only, and held out one entire attack family (`Botnet`) for unknown-attack testing.
- **Roman Urdu:** Hum ne IPs, Flow IDs aur Timestamps drop kiye, split se *pehle* duplicates aur `Inf`/`NaN` hataye, har din ke andar time-order mein 1% gap buffer ke saath split kiya, `RobustScaler` sirf train data par fit kiya, aur ek puri attack family (`Botnet`) hold out rakhi.

## Q6: Why didn't you put CICIDS2017 directly into a random split?
- **English:** Random splits leak adjacent or similar flows across train and test, making scores look unrealistically high. Also, Engelen et al. (2021) showed original CICIDS2017 has flow-termination and `Attempted` label bugs, which our cleaning script handles.
- **Roman Urdu:** Random split mein ek jaise flows train aur test dono mein aa jate hain, jis se score jhoota high lagta hai. Engelen et al. (2021) ne CICIDS2017 ke label bugs bhi dikhaye thay, jinko hamara cleaning script handle karta hai.

## Q7: What is Shadow Mode?
- **English:** The detector logs alerts for a human analyst without blocking any traffic. It lets teams tune per-tenant thresholds safely before automating blocks.
- **Roman Urdu:** Shadow Mode mein system sirf alerts record karta hai, koi traffic block nahi karta. Is se team pehle thresholds safely check kar sakti hai.

## Q8: What are the honest limitations of this prototype?
- **English:** Traffic is a recorded dataset replay (not live cloud traffic), tenant names are simulated, the raw CICIDS2017 files are the original UNB ML CSVs (not Engelen et al. fixed PCAPs and have no `Timestamp` column), `BruteForce` recall is still low (~15.3%), unseen `Botnet` recall is 0% at strict `p98` (27.4% at `p90`), the Autoencoder fails cross-dataset shift on 2018 (`ROC-AUC 0.3417`), and adversarial/drift testing (Protocol Step 6) is not yet implemented.
- **Roman Urdu:** Traffic recorded dataset ka replay hai (live cloud nahi), tenant names simulated hain, raw files original UNB ML CSVs hain (jin mein `Timestamp` nahi hai), `BruteForce` recall abhi kam hai (~15.3%), unseen `Botnet` recall strict `p98` par 0% hai (`p90` par 27.4%), Autoencoder 2018 cross-dataset par fail hota hai (`ROC-AUC 0.3417`), aur adversarial/drift testing (Step 6) abhi baqi hai.
