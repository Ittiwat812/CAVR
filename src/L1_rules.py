
# Configuration-only

from policy import ACTIONS, MANUAL_REQUIREMENTS, result


def run_l1(finding: dict, proposed_action: str) -> dict:

    control = finding.get("control_id")

    # Case 1: Unsupported control or action
    if control not in ACTIONS or proposed_action != ACTIONS[control]:
        return result(
            "Alert-only",
            "Unknown control or unsupported proposed action.",
            rule_id="L1-01"
        )

    # Finding and resource validation
    if finding.get("compliance_status") != "FAILED" or not finding.get("resource_present"):
        return result(
            "Alert-only",
            "FAILED finding or affected resource was not verified.",
            rule_id="L1-02"
        )

    # Severity validation
    if not finding.get("severity"):
        return result(
            "Alert-only",
            "The finding has no severity label.",
            rule_id="L1-03"
        )

    # Case 2: Manual requirements
    if control in MANUAL_REQUIREMENTS:
        return result(
            "Guided-fix",
            "Action normally needs a human step (EBS cutover or MFA enrolment).",
            rule_id="L1-04"
        )

    # Case 3: Configuration-only remediation
    return result(
        "Auto-fix",
        "Configuration-only baseline",
        rule_id="L1-05"
    )
