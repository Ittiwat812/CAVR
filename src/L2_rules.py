## Generic Context-aware
from L1_rules import run_l1
from policy import TECHNICAL_PREREQUISITES, MANUAL_REQUIREMENTS, result

GENERIC_FLAGS = (
    "change_approved",
    "change_window_available",
    "rollback_plan_available",
    "application_dependencies_checked",
)

def run_l2(finding: dict, proposed_action: str, general_context: dict) -> dict:

    # L1 baseline
    baseline = run_l1(finding, proposed_action)
    if baseline["decision"] == "Alert-only":
        return baseline

    # Analyse general_context
    if not isinstance(general_context, dict):
        return result("Alert-only", "Generic operational context is absent.")
    environment = general_context.get("environment")
    criticality = general_context.get("business_criticality")

    # Case 1 : Contexts are unclear
    if environment not in ("testing", "staging", "production"):
        return result("Alert-only", "Generic environment is missing or unrecognised.")
    if criticality not in ("low", "medium", "high"):
        return result("Alert-only", "Business criticality is missing or unrecognised.")

    # Case 2 : Check Generic_flags whether is clear or not
    for key in GENERIC_FLAGS:
        value = general_context.get(key)
        if value is None:
            return result("Alert-only", f"Missing generic context: {key}.")
        if type(value) is not bool:
            return result("Alert-only", f"Invalid boolean for generic context: {key}.")

    # Case 3 : Check for Technical Prerequisities    
    control = finding["control_id"]
    prereqs = general_context.get("technical_prerequisites") or {}
    for key, safe_value in TECHNICAL_PREREQUISITES[control].items():
        value = prereqs.get(key)
        if value is None:
            return result("Alert-only", f"Cannot validate generic technical prerequisite: {key}.")
        if type(value) is not bool:
            return result("Alert-only", f"Invalid boolean for prerequisite: {key}.")
        if value != safe_value:
            return result("Guided-fix", f"Technical prerequisite requires review: {key}.")
        
    # Case 4 : Incomplete information    
    incomplete = [key for key in GENERIC_FLAGS if general_context[key] is False]
    if incomplete:
        return result("Guided-fix", "Change preparation needed: " + ", ".join(incomplete) + ".")
    
    # Case 5: Check Manual Requirement
    manual_key = MANUAL_REQUIREMENTS.get(control)
    if manual_key:
        val = prereqs.get(manual_key)
        if val is None:
            return result("Alert-only", f"Manual work status not known: {manual_key}.")
        if val is True:
            return result("Guided-fix", f"Human participation is required: {manual_key}.")
    return result("Auto-fix", f"Generic readiness confirmed for {environment} / {criticality} criticality: "
                  "approvals, dependencies, recovery and technical prerequisites.")
