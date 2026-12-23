# CAVR

Context-Aware Validation of Automated Remediation Decisions (CAVR) is a Python rule-based prototype for validating proposed AWS cloud remediations in simulated COTS application contexts.

The framework compares three approaches:

- **L1:** Security finding and proposed action.
- **L2:** L1 with general operational context.
- **CAVR:** L2 with COTS-specific operational context.

Each approach returns **Auto-fix**, **Guided-fix**, or **Alert-only**. The framework does not modify AWS resources.

## Run Experiments

Run the following commands from the project root.

### Test 01 — Initial Evaluation (36 scenarios)

```bash
python src/main.py --round 01
python src/evaluate.py --round 01
```

### Test 02 — Reproducibility

Repeat Test 01 without changing the inputs or decision rules. Compare the output files from both runs using SHA-256 hashes.

### Test 03 — Context Sensitivity (24 checks)

```bash
python src/main.py --round 03
python src/evaluate.py --round 03
```

Tests vendor support, incomplete COTS information, missing change approval and unsupported remediation actions.

### Test 04 — Additional Evaluation (12 scenarios)

```bash
python src/main.py --round 04
python src/evaluate.py --round 04
```

Evaluates additional mixed-context scenarios without modifying the existing decision rules.

### Test 05 — AI-assisted Researcher Bias Review

Compares 576 responses from ChatGPT, Claude, Gemini and Grok across 144 evaluation entries. Binary and three-class decision agreement are assessed.

## Experimental Evidence

- `results/` — Generated experimental outputs.
- `evidence/` — Saved experimental evidence for each test.

Back up generated outputs before rerunning experiments to avoid overwriting previous results.

## Evaluation Metrics

- Decision appropriateness
- Unsafe auto-fix rate
- Safe automation coverage

## Notes
- Reference decisions are separate from prediction generation.
- ISO/IEC 27002 and NIST SP 800-53 mappings support decision traceability.
- AI-assisted assessment provides supplementary evidence, not independent expert validation.
- Results are based on controlled scenarios and do not establish real-world remediation safety.

## Data Anonymisation

The AWS security findings were collected from a researcher-controlled AWS environment. Account IDs, resource IDs and finding IDs have been replaced with placeholder values. The original security configurations,timestamps, severity levels and compliance results have been retained.

## Notes

- Reference decisions are separate from prediction generation.
- `O-decision.csv` contains the draft reference decisions all created by AI for futher revised and does not use for real experiment.
- `decision.csv` contains the completly revised reference decisions for Tests 01 and 02.
- `test05_expected_decisions.csv` contains the reference decisions for 144 evaluation questions.
- ISO/IEC 27002 and NIST SP 800-53 support decision traceability.
- AI-assisted assessment provides supplementary evidence and does not replace independent expert validation.
- Results are based on controlled scenarios and do not establish real-world remediation safety.
