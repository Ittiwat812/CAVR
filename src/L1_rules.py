## Configuration-only
from policy import ACTIONS, MANUAL_REQUIREMENTS, result


def run_l1(finding: dict, proposed_action: str) -> dict:

    control = finding.get("control_id")

    # Check the configurations if it FAILED or incomplete return Alert-only

    # Case 1 : Cannot find or Unclear Actions
    if control not in ACTIONS or proposed_action != ACTIONS[control]:
        return result("Alert-only", "Unknown control or unsupported proposed action.")

    if finding.get("compliance_status") != "FAILED" or not finding.get("resource_present"):
        return result("Alert-only", "FAILED finding or affected resource was not verified.")
    
    if not finding.get("severity"):
        return result("Alert-only", "The finding has no severity label.")
    
    # Case 2: Check the actions that require manual
    if control in MANUAL_REQUIREMENTS:
        return result("Guided-fix", "Action normally needs a human step (EBS cutover or MFA enrolment).") ## Try to linked it on ex ISO 27002
    # Case 3: Auto-fix
    return result("Auto-fix", "Configuration-only baseline")
