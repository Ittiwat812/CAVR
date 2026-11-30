# CAVR

CAVR is a Python rule-based prototype for validating proposed AWS cloud misconfiguration remediations in simulated COTS application contexts. It **does not change AWS resources**.

It compares three decision approaches:
- **L1:** Security finding + proposed action
- **L2:** L1 + general operational context
- **CAVR:** L2 + COTS/vendor context

Each approach returns **Auto-fix**, **Guided-fix**, or **Alert-only**.

## Run experiments

Run these commands from the `CAVR` project folder.

### Round 01 — Initial evaluation (36 scenarios)
```bash
python src/main.py --round 01
python src/evaluate.py --round 01
```
Outputs: `results/predictions.csv`, `results/comparisons.csv`, `results/metrics.csv`.

### Round 02 — Reproducibility
Save Round 01 outputs in `evidence/run01/`, repeat the Round 01 commands **without changing inputs or rules**, then save the new outputs in `evidence/run02/`. Compare corresponding files using `sha256sum`.

### Round 03 — Context sensitivity (24 checks)
```bash
python src/main.py --round 03
python src/evaluate.py --round 03
```
Tests changes to vendor support, COTS information, change approval, and proposed actions. Outputs: `results/context_sensitivity_comparison.csv` and `results/context_sensitivity_summary.csv`.

Note : Note: Outputs from Rounds 01–03 are saved in the results/ folder. Before rerunning experiments or proceeding to the next round, copy the relevant output files to their corresponding evidence/runXX/ folders to prevent overwriting previous results. 

### Round 04 — Additional scenarios (12 scenarios)
```bash
python src/main.py --round 04
python src/evaluate.py --round 04
```
Outputs: `evidence/run04_unseen_scenarios/predictions.csv`, `comparisons.csv`, and `metrics.csv`.

### Round 05 - Professor / Specialist Reference Review 

## Notes
- Reference decisions are stored separately from predictions and are used only during evaluation.
- Evaluation results are based on researcher-defined scenarios and references, not independent proof of real-world remediation safety.

