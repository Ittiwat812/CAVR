
import json
import sys
from pathlib import Path
from collections import Counter

import yaml

# Project directories
ROOT = Path(__file__).resolve().parents[1]
FINDINGS_DIR = ROOT / "findings"
SCENARIOS_DIR = ROOT / "scenarios"

CONTROLS = {
    "S3.8", "S3.9", "EC2.3",
    "EC2.19", "IAM.5", "RDS.2"
}

CONTEXTS = {f"C{i}" for i in range(1, 7)}

FORBIDDEN_FIELDS = {
    "expected_decision",
    "expected_result",
    "reference_decision",
    "auto_fix_safe",
    "test_action"
}


def check_forbidden_fields(data):
    """Prevent reference answers from entering input data."""

    if isinstance(data, dict):
        for key, value in data.items():
            if key in FORBIDDEN_FIELDS:
                raise ValueError(
                    f"Forbidden field in scenario: {key}"
                )
            check_forbidden_fields(value)

    elif isinstance(data, list):
        for item in data:
            check_forbidden_fields(item)


def load_scenarios():
    """Load and validate all six YAML files."""

    scenarios = []

    for context in sorted(CONTEXTS):
        path = SCENARIOS_DIR / f"{context}.yaml"

        if not path.exists():
            raise FileNotFoundError(path)

        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if not isinstance(data, dict):
            raise ValueError(f"Invalid YAML: {path.name}")

        cases = data.get("scenarios")

        if not isinstance(cases, list) or len(cases) != 6:
            raise ValueError(
                f"{path.name} must contain 6 scenarios"
            )

        for scenario in cases:
            sid = scenario["id"]
            control = scenario["control_id"]

            if control not in CONTROLS:
                raise ValueError(
                    f"{sid}: Unknown control {control}"
                )

            if scenario["context_id"] != context:
                raise ValueError(
                    f"{sid}: Incorrect context ID"
                )

            for field in (
                "configuration",
                "general_context",
                "cots_context"
            ):
                if not isinstance(scenario.get(field), dict):
                    raise ValueError(
                        f"{sid}: Missing {field}"
                    )

            configuration = scenario["configuration"]

            if not configuration.get("finding_file"):
                raise ValueError(
                    f"{sid}: Missing finding_file"
                )

            if not configuration.get("proposed_action"):
                raise ValueError(
                    f"{sid}: Missing proposed_action"
                )

            check_forbidden_fields(scenario)
            scenarios.append(scenario)

    return scenarios


def validate_finding(scenario):
    """Check AWS ASFF JSON against the scenario."""

    sid = scenario["id"]
    control = scenario["control_id"]

    filename = scenario["configuration"]["finding_file"]
    path = FINDINGS_DIR / filename

    if not path.exists():
        raise FileNotFoundError(path)

    with open(path, encoding="utf-8-sig") as f:
        finding = json.load(f)

    compliance = finding.get("Compliance", {})
    severity = finding.get("Severity", {})
    resources = finding.get("Resources", [])

    actual_control = compliance.get("SecurityControlId")
    actual_status = compliance.get("Status")

    if actual_control != control:
        raise ValueError(
            f"{sid}: Expected {control}, "
            f"found {actual_control}"
        )

    if actual_status != "FAILED":
        raise ValueError(
            f"{sid}: Expected FAILED, "
            f"found {actual_status}"
        )

    if not resources:
        raise ValueError(
            f"{sid}: No resource information"
        )

    if not severity.get("Label"):
        raise ValueError(
            f"{sid}: Missing severity"
        )

    return {
        "scenario_id": sid,
        "control_id": control,
        "context_id": scenario["context_id"],
        "status": actual_status,
        "severity": severity["Label"],
        "resource_type": resources[0].get("Type"),
        "proposed_action": scenario[
            "configuration"
        ]["proposed_action"]
    }


def main():
    print("=== CAVR INPUT VALIDATION ===\n")

    try:
        scenarios = load_scenarios()

        # Verify unique scenario IDs
        ids = [s["id"] for s in scenarios]

        duplicates = [
            sid for sid, count in Counter(ids).items()
            if count > 1
        ]

        if duplicates:
            raise ValueError(
                f"Duplicate scenario IDs: {duplicates}"
            )

        # Verify 36 unique control/context pairs
        pairs = [
            (s["control_id"], s["context_id"])
            for s in scenarios
        ]

        expected_pairs = {
            (control, context)
            for control in CONTROLS
            for context in CONTEXTS
        }

        if (
            len(scenarios) != 36
            or set(pairs) != expected_pairs
        ):
            raise ValueError(
                "Expected exactly 36 control/context pairs"
            )

        validated = []

        for scenario in scenarios:
            result = validate_finding(scenario)
            validated.append(result)

            print(
                f"[PASS] {result['scenario_id']} | "
                f"{result['control_id']} | "
                f"{result['context_id']} | "
                f"{result['status']}"
            )

        print("\n=== VALIDATION SUMMARY ===")
        print(f"Total scenarios: {len(validated)}")
        print(f"Unique controls: {len(CONTROLS)}")
        print(f"Context variations: {len(CONTEXTS)}")
        print("Reference decisions: NOT LOADED")
        print("\nINPUT VALIDATION PASSED")

    except (ValueError, KeyError, FileNotFoundError,
            json.JSONDecodeError, yaml.YAMLError) as error:
        print(f"\nINPUT VALIDATION FAILED: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
