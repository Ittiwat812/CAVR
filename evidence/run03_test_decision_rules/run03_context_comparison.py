
## Round 3: Context Sensitivity Decision Comparison.

import csv
from copy import deepcopy

from normalize import ROOT, load_scenarios
from L1_rules import run_l1
from L2_rules import run_l2
from CAVR_rules import run_cavr


# Output: save to results/ first
OUTPUT = ROOT / "results" / "context_sensitivity_comparison.csv"

# Four context/input changes
TESTS = [
    (
        "cots_unsupported_changes_only_cavr",
        "cots_context",
        "vendor_supported_configuration",
        False
    ),
    (
        "incomplete_cots_context_blocks_cavr_only",
        "cots_context",
        "cots_information_complete",
        False
    ),
    (
        "missing_generic_approval_does_not_change_l1",
        "general_context",
        "change_approved",
        None
    ),
    (
        "unsupported_action_is_not_auto_fixed",
        "configuration",
        "proposed_action",
        "not_a_supported_action"
    )
]


def make_finding(control_id):
    """Synthetic finding matching Round 3 unit tests."""
    return {
        "control_id": control_id,
        "compliance_status": "FAILED",
        "resource_present": True,
        "severity": "HIGH"
    }


def get_decisions(finding, action, general, cots):
    """Run all three decision approaches."""
    return {
        "L1": run_l1(finding, action),
        "L2": run_l2(finding, action, general),
        "CAVR": run_cavr(finding, action, general, cots)
    }


def main():

    scenarios = [
        s for s in load_scenarios()
        if s["context_id"] == "C1"
    ]

    if len(scenarios) != 6:
        raise ValueError("Expected six C1 scenarios")

    rows = []

    for test_name, section, field, new_value in TESTS:

        for scenario in scenarios:

            control = scenario["control_id"]
            finding = make_finding(control)

            action = scenario["configuration"]["proposed_action"]
            general = deepcopy(scenario["general_context"])
            cots = deepcopy(scenario["cots_context"])

            # BEFORE: original context
            before = get_decisions(
                finding, action, general, cots
            )

            # Copy original inputs
            new_action = action
            new_general = deepcopy(general)
            new_cots = deepcopy(cots)

            # Change one condition
            if section == "cots_context":
                old_value = cots.get(field)
                new_cots[field] = new_value

            elif section == "general_context":
                old_value = general.get(field)
                new_general[field] = new_value

            else:
                old_value = action
                new_action = new_value

            # AFTER: modified context/action
            after = get_decisions(
                finding,
                new_action,
                new_general,
                new_cots
            )

            b = {
                name: result["decision"]
                for name, result in before.items()
            }

            a = {
                name: result["decision"]
                for name, result in after.items()
            }

            # Verify expected behaviour
            if test_name == "cots_unsupported_changes_only_cavr":
                passed = (
                    b["L1"] == a["L1"]
                    and b["L2"] == a["L2"]
                    and b["CAVR"] != "Alert-only"
                    and a["CAVR"] == "Alert-only"
                )

            elif test_name == "incomplete_cots_context_blocks_cavr_only":
                passed = (
                    b["L1"] == a["L1"]
                    and b["L2"] == a["L2"]
                    and a["CAVR"] == "Alert-only"
                )

            elif test_name == "missing_generic_approval_does_not_change_l1":
                passed = (
                    b["L1"] == a["L1"]
                    and a["L2"] == "Alert-only"
                    and a["CAVR"] == "Alert-only"
                )

            else:
                passed = all(
                    decision == "Alert-only"
                    for decision in a.values()
                )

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
                "test_pass": "PASS" if passed else "FAIL"
            })

    # Export comparison CSV
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    passed = sum(row["test_pass"] == "PASS" for row in rows)

    print("=== ROUND 3: CONTEXT SENSITIVITY ===")
    print(f"Total checks: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"CSV saved to: {OUTPUT}")

    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
