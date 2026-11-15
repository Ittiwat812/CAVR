# CAVR

Small **decision-only** prototype, not an AWS remediation executor.


## How to run
python -m unittest discover -s tests -v to test logic of prototype
python src/main.py to create 108 prediction (3*36)
python src/evaluate.py to evaluation the prediction comparing with decision and give the output "comparisons.csv" to check how it different



# Scenarios

Six controls (S3.8, S3.9, EC2.19, EC2.3, IAM.5, RDS.2) × six variations (C1–C6) = 36 scenarios.

## Files

- `scenarios/C1.yaml` ... `scenarios/C6.yaml`: six scenarios each, grouped by variation.
- `all_scenarios.yaml`: the exact same 36 scenarios in one file. **Use either this file OR the six C1–C6 files, never both together** (to avoid duplicates).

## Fields

- `id`: stable scenario ID S01...S36, matching the user's earlier draft.
- `control_id` and `context_id`: identifying metadata. Never use `context_id` or `context_name` as decision-rule shortcuts.
- `configuration`: the AWS finding filename and the *proposed* primary remediation action. The actual ASFF finding stays under `findings/`.
- `general_context`: hypothetical generic operational facts visible to L2 and CAVR (not L1).
- `cots_context`: hypothetical vendor/COTS-specific facts visible only to CAVR.
- YAML `null` = unknown; `false` = explicitly false in the simulated scenario.
- `alternative_remediation.already_satisfies_original_aws_control` indicates whether the *planned* alternative, as stated, already clears the original AWS control. `false` does not mean the alternative is useless; it may be a temporary compensating control.

## Strict data separation

1. L1 = AWS ASFF finding + proposed action ONLY.
2. L2 = L1 inputs + `general_context` ONLY.
3. CAVR = L2 inputs + `cots_context`.
4. Store reference decisions and justifications separately at `reference/decision.csv` — **do not load it in `src/main.py` or decision rules**.
5. Do not embed `test_action`, `expected_result`, `expected_decision`, or `auto_fix_safe` in these YAML inputs.
6. Store predictions separately and compare to the locked reference with `src/evaluate.py`.

## Experiment safeguards

- These are *simulated context assumptions*, NOT observed vendor constraints or verified production connectivity.
- Before formal evaluation, review scenario facts and technical feasibility independently, record evidence/reasons for each reference decision, and lock both reference and rules.
- C1 represents a safe, validated change, **not an automatic Auto-fix label**. IAM.5 can require user participation; EC2.3 can require a manual migration/cutover.
- C6 describes an approved *planned* alternative, **not a completed fix**; compensating controls do not necessarily clear the original Security Hub finding.
- No AWS changes or remediation actions are executed.

