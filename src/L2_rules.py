
# Generic Context-aware

from L1_rules import run_l1
from policy import (
    TECHNICAL_PREREQUISITES,
    MANUAL_REQUIREMENTS,
    result
)


GENERIC_FLAGS = (
    "change_approved",
    "change_window_available",
    "rollback_plan_available",
    "application_dependencies_checked",
)


def run_l2(finding: dict, proposed_action: str,
           general_context: dict) -> dict:

    baseline = run_l1(finding, proposed_action)

    if baseline["decision"] == "Alert-only":
        return baseline

    # Case 1: Operational context validation

    if not isinstance(general_context, dict):
        return result(
            "Alert-only",
            "Generic operational context is absent.",
            rule_id="L2-01"
        )

    environment = general_context.get("environment")
    criticality = general_context.get("business_criticality")

    if environment not in ("testing", "staging", "production"):
        return result(
            "Alert-only",
            "Generic environment is missing or unrecognised.",
            rule_id="L2-02"
        )

    if criticality not in ("low", "medium", "high"):
        return result(
            "Alert-only",
            "Business criticality is missing or unrecognised.",
            rule_id="L2-03"
        )

    # Case 2: Generic flags

    for key in GENERIC_FLAGS:

        value = general_context.get(key)

        if value is None:
            return result(
                "Alert-only",
                f"Missing generic context: {key}.",
                rule_id="L2-04"
            )

        if type(value) is not bool:
            return result(
                "Alert-only",
                f"Invalid boolean for generic context: {key}.",
                rule_id="L2-04"
            )

    # Case 3: Technical prerequisites

    control = finding["control_id"]

    prereqs = general_context.get(
        "technical_prerequisites"
    ) or {}

    for key, safe_value in TECHNICAL_PREREQUISITES[control].items():

        value = prereqs.get(key)

        if value is None:
            return result(
                "Alert-only",
                f"Cannot validate generic technical prerequisite: {key}.",
                rule_id="L2-05"
            )

        if type(value) is not bool:
            return result(
                "Alert-only",
                f"Invalid boolean for prerequisite: {key}.",
                rule_id="L2-05"
            )

        if value != safe_value:
            return result(
                "Guided-fix",
                f"Technical prerequisite requires review: {key}.",
                rule_id="L2-05"
            )

    # Case 4: Change readiness

    incomplete = [
        key for key in GENERIC_FLAGS
        if general_context[key] is False
    ]

    if incomplete:
        return result(
            "Guided-fix",
            "Change preparation needed: "
            + ", ".join(incomplete) + ".",
            rule_id="L2-06"
        )

    # Case 5: Manual requirements

    manual_key = MANUAL_REQUIREMENTS.get(control)

    if manual_key:

        val = prereqs.get(manual_key)

        if val is None:
            return result(
                "Alert-only",
                f"Manual work status not known: {manual_key}.",
                rule_id="L2-07"
            )

        if val is True:
            return result(
                "Guided-fix",
                f"Human participation is required: {manual_key}.",
                rule_id="L2-07"
            )

    return result(
        "Auto-fix",
        f"Generic readiness confirmed for {environment} / "
        f"{criticality} criticality: approvals, dependencies, "
        "recovery and technical prerequisites.",
        rule_id="L2-08"
    )
