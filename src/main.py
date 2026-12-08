"""CAVR evaluation runner for Rounds 01, 03 and 04.

Round 01,02: 36 original scenarios -> results/predictions.csv
Round 03: 4 rule/input sensitivity checks x 6 C1 controls -> results/context_sensitivity_comparison.csv
Round 04: 12 held-out scenarios -> evidence/test04/predictions.csv

Predictions do not read reference labels. No round changes AWS resources.

"""

import argparse
import csv
from collections import Counter
from copy import deepcopy

import yaml

from normalize import ROOT, load_scenarios, load_finding
from L1_rules import run_l1
from L2_rules import run_l2
from CAVR_rules import run_cavr


TRACE_FIELDS = (
    "rule_id", "iso_reference", "nist_reference", "security_principle",
)

FIELDS = [
    "scenario_id", "control_id", "context_id", "proposed_action",
    "approach", "decision", "reason",
    *TRACE_FIELDS,
]

RUN03_OUTPUT = ROOT / "results" / "context_sensitivity_comparison.csv"
RUN04_DIR = ROOT / "evidence" / "test04"
RUN04_SCENARIOS = RUN04_DIR / "scenarios" / "unseen_scenarios.yaml"

EXPECTED_CONTROLS = {
    "S3.8", "S3.9", "EC2.19", "EC2.3", "IAM.5", "RDS.2",
}

REFERENCE_KEYS = {
    "expected_decision", "expected_result", "reference_decision", "auto_fix_safe",
}

# Round 03 changes a single input in each of six C1 cases.
ROUND03_TESTS = [
    ("cots_unsupported_changes_only_cavr", "cots_context",
     "vendor_supported_configuration", False),
    ("incomplete_cots_context_blocks_cavr_only", "cots_context",
     "cots_information_complete", False),
    ("missing_generic_approval_does_not_change_l1", "general_context",
     "change_approved", None),
    ("unsupported_action_is_not_auto_fixed", "configuration",
     "proposed_action", "not_a_supported_action"),
]


def reject_reference_fields(data):
    """Ensure held-out predictions cannot read expected reference decisions."""
    if isinstance(data, dict):
        for key, value in data.items():
            if key in REFERENCE_KEYS:
                raise ValueError(f"Reference field '{key}' is not allowed in scenarios")
            reject_reference_fields(value)
    elif isinstance(data, list):
        for value in data:
            reject_reference_fields(value)


def load_run04_scenarios():
    """Load the 12 separate unseen scenarios without reading reference labels."""
    if not RUN04_SCENARIOS.is_file():
        raise FileNotFoundError(RUN04_SCENARIOS)

    with RUN04_SCENARIOS.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)

    scenarios = data.get("scenarios") if isinstance(data, dict) else None
    if not isinstance(scenarios, list) or len(scenarios) != 12:
        raise ValueError("Round 04 requires exactly 12 scenarios")

    reject_reference_fields(scenarios)
    ids = set()
    control_counts = Counter()

    for scenario in scenarios:
        if not isinstance(scenario, dict):
            raise ValueError("Each scenario must be a dictionary")

        sid = scenario.get("id")
        control = scenario.get("control_id")
        context = scenario.get("context_id")

        if not isinstance(sid, str) or not sid.startswith("U") or sid in ids:
            raise ValueError(f"Invalid or duplicate scenario ID: {sid}")
        if control not in EXPECTED_CONTROLS:
            raise ValueError(f"Invalid AWS Control: {control}")
        if context not in ("U1", "U2"):
            raise ValueError(f"Invalid context: {context}")

        for field in ("configuration", "general_context", "cots_context"):
            if not isinstance(scenario.get(field), dict):
                raise ValueError(f"Missing {field} in {sid}")

        config = scenario["configuration"]
        if (not isinstance(config.get("finding_file"), str)
                or not isinstance(config.get("proposed_action"), str)):
            raise ValueError(f"Missing configuration in {sid}")

        ids.add(sid)
        control_counts[control] += 1

    for control in EXPECTED_CONTROLS:
        if control_counts[control] != 2:
            raise ValueError(f"{control}: expected 2 held-out scenarios")

    return scenarios


def get_decisions(finding, action, general, cots):
    """Enforce the separate inputs permitted to each approach."""
    return {
        "L1": run_l1(finding, action),
        "L2": run_l2(finding, action, general),
        "CAVR": run_cavr(finding, action, general, cots),
    }


def make_predictions(scenarios):
    """Generate predictions from original AWS ASFF findings (Rounds 01/04)."""
    cache = {}
    predictions = []

    for scenario in scenarios:
        config = scenario["configuration"]
        control = scenario["control_id"]
        file_name = config["finding_file"]
        key = (file_name, control)

        if key not in cache:
            cache[key] = load_finding(file_name, control)
        finding = cache[key]

        if finding["control_id"] != control:
            raise ValueError(f"{scenario['id']}: AWS Finding mismatch")

        action = config["proposed_action"]
        decisions = get_decisions(
            finding, action, scenario["general_context"], scenario["cots_context"]
        )

        for approach, result in decisions.items():
            predictions.append({
                "scenario_id": scenario["id"],
                "control_id": control,
                "context_id": scenario["context_id"],
                "proposed_action": action,
                "approach": approach,
                **result,
            })

    if len(predictions) != len(scenarios) * 3:
        raise ValueError("Expected 3 predictions per scenario")

    return predictions


def run_prediction_round(round_id):
    if round_id == "01":
        scenarios = load_scenarios()
        output = ROOT / "results" / "predictions.csv"
        if len(scenarios) != 36:
            raise ValueError("Round 01 requires 36 scenarios")
    else:
        scenarios = load_run04_scenarios()
        output = RUN04_DIR / "predictions.csv"

    predictions = make_predictions(scenarios)
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(predictions)

    print(f"\n=== ROUND {round_id}: CAVR PREDICTIONS ===")
    print(f"Scenarios: {len(scenarios)}")
    print(f"Predictions: {len(predictions)}")
    print(f"Output: {output}\n")

    for row in predictions[:9]:
        print(
            f"{row['scenario_id']} {row['approach']:<4} "
            f"{row['decision']:<11} {row['reason']}"
        )

    print("\nNo AWS resources modified.")
    print("Reference decisions were NOT loaded.")


def make_test_finding(control_id):
    """Synthetic finding: used for Round 03 rule tests, not AWS evaluation."""
    return {
        "control_id": control_id,
        "compliance_status": "FAILED",
        "resource_present": True,
        "severity": "HIGH",
    }


def run_context_sensitivity():
    """Perform 4 input-change checks across six C1 cases and export 24 rows."""
    scenarios = [s for s in load_scenarios() if s["context_id"] == "C1"]
    if (len(scenarios) != 6
            or {s["control_id"] for s in scenarios} != EXPECTED_CONTROLS):
        raise ValueError("Round 03 requires one C1 scenario for each of the 6 controls")

    rows = []

    for test_name, section, field, new_value in ROUND03_TESTS:
        for scenario in scenarios:
            control = scenario["control_id"]
            finding = make_test_finding(control)
            action = scenario["configuration"]["proposed_action"]
            general = deepcopy(scenario["general_context"])
            cots = deepcopy(scenario["cots_context"])

            before = get_decisions(finding, action, general, cots)

            new_action = action
            new_general = deepcopy(general)
            new_cots = deepcopy(cots)

            if section == "cots_context":
                old_value = cots.get(field)
                new_cots[field] = new_value
            elif section == "general_context":
                old_value = general.get(field)
                new_general[field] = new_value
            else:
                old_value = action
                new_action = new_value

            after = get_decisions(finding, new_action, new_general, new_cots)
            b = {name: result["decision"] for name, result in before.items()}
            a = {name: result["decision"] for name, result in after.items()}

            # These assertions match the intended behaviours in the original
            # Round 03 unit tests, without requiring a second entry point.

            # Test 1 : unsupported changes COTS context
            if test_name == "cots_unsupported_changes_only_cavr":
                passed = (
                    b["L1"] == a["L1"]
                    and b["L2"] == a["L2"]
                    and b["CAVR"] != "Alert-only"
                    and a["CAVR"] == "Alert-only"
                )

            # Test 2 : Incomplete/unclear COTS context
            elif test_name == "incomplete_cots_context_blocks_cavr_only":
                passed = (
                    b["L1"] == a["L1"]
                    and b["L2"] == a["L2"]
                    and a["CAVR"] == "Alert-only"
                )

            # Test 3 : Generic-context   
            elif test_name == "missing_generic_approval_does_not_change_l1":
                passed = (
                    b["L1"] == a["L1"]
                    and a["L2"] == "Alert-only"
                    and a["CAVR"] == "Alert-only"
                )

            # Test 4 : Unspported Changes
            else: 
                passed = all(decision == "Alert-only" for decision in a.values())

            rows.append({
                "test_name": test_name,
                "scenario_id": scenario["id"],
                "control_id": control,
                "changed_field": section + "." + field,
                "before_value": str(old_value),
                "after_value": str(new_value),
                "L1_before": b["L1"],
                "L1_after": a["L1"],
                "L2_before": b["L2"],
                "L2_after": a["L2"],
                "CAVR_before": b["CAVR"],
                "CAVR_after": a["CAVR"],
                "CAVR_after_reason": after["CAVR"]["reason"],
                **{
                    f"{approach}_{phase}_{field}": outcomes[approach].get(field, "")
                    for approach in ("L1", "L2", "CAVR")
                    for phase, outcomes in (("before", before), ("after", after))
                    for field in TRACE_FIELDS
                },
                "test_pass": "PASS" if passed else "FAIL",
            })

    RUN03_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with RUN03_OUTPUT.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    passed_count = sum(row["test_pass"] == "PASS" for row in rows)
    passed_types = sum(
        all(row["test_pass"] == "PASS" for row in rows if row["test_name"] == name)
        for name, *_ in ROUND03_TESTS
    )

    print("\n=== ROUND 03: CONTEXT SENSITIVITY & INPUT VALIDATION ===")
    print(f"Test methods passed: {passed_types}/{len(ROUND03_TESTS)}")
    print(f"Control-test checks passed: {passed_count}/{len(rows)}")
    print(f"CSV saved to: {RUN03_OUTPUT}")
    print("Synthetic findings used; no AWS resources modified.")
    print("Reference decisions were NOT loaded.")

    if passed_count != len(rows):
        for row in rows:
            if row["test_pass"] == "FAIL":
                print(f"FAIL: {row['test_name']} / {row['control_id']}")
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--round",
        choices=("01", "03", "04"),
        default="01",
        help="01 = initial predictions; 03 = context tests; 04 = held-out predictions",
    )
    args = parser.parse_args()

    if args.round == "03":
        run_context_sensitivity()
    else:
        run_prediction_round(args.round)


if __name__ == "__main__":
    main()
