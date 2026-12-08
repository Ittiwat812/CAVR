
# COTS-specific Context-aware

from L2_rules import run_l2
from policy import result


REQUIRES_REVIEW = {

    "S3.8": (
        "vendor_requires_public_bucket_access",
    ),

    "S3.9": (
        "vendor_controls_logging_configuration",
    ),

    "EC2.19": (
        "vendor_remote_access_required",
    ),

    "EC2.3": (
        "vendor_licence_bound_to_volume_identity",
    ),

    "IAM.5": (
        "vendor_manages_iam_user",
    ),

    "RDS.2": (
        "vendor_requires_public_database_endpoint",
    ),
}


def run_cavr(finding: dict, proposed_action: str,
             general_context: dict,
             cots_context: dict) -> dict:

    generic = run_l2(
        finding,
        proposed_action,
        general_context
    )

    if generic["decision"] == "Alert-only":
        return generic

    # Case 1: COTS information validation

    if not isinstance(cots_context, dict):
        return result(
            "Alert-only",
            "COTS operational context is absent.",
            rule_id="CAVR-01"
        )

    if cots_context.get("cots_information_complete") is not True:
        return result(
            "Alert-only",
            "COTS information is incomplete; safety cannot be established.",
            rule_id="CAVR-01"
        )

    dep = cots_context.get("vendor_dependency_present")

    if dep is None:
        return result(
            "Alert-only",
            "Vendor dependency status is unknown.",
            rule_id="CAVR-01"
        )

    # Case 2: Alternative remediation

    alternative = cots_context.get(
        "alternative_remediation"
    ) or {}

    if alternative.get("available") is True:

        if alternative.get("vendor_approved") is True and alternative.get("method"):

            suffix = (
                " This is a compensating action and does not "
                "necessarily clear the original AWS control."
                if alternative.get(
                    "already_satisfies_original_aws_control"
                ) is False else ""
            )

            return result(
                "Guided-fix",
                "Primary action is not approved; "
                "plan vendor-approved alternative: "
                + str(alternative["method"]) + "." + suffix,
                rule_id="CAVR-02"
            )

        return result(
            "Alert-only",
            "Alternative action is available but lacks confirmed vendor approval.",
            rule_id="CAVR-02"
        )

    # Case 3: Vendor support

    supported = cots_context.get(
        "vendor_supported_configuration"
    )

    if supported is False:
        return result(
            "Alert-only",
            "The proposed configuration is not vendor-supported; "
            "no validated alternative exists.",
            rule_id="CAVR-03"
        )

    if supported is None and dep is not True:
        return result(
            "Alert-only",
            "Vendor support for the proposed change is unknown.",
            rule_id="CAVR-03"
        )

    constraints = cots_context.get("constraints") or {}

    # Case 4: Control-specific constraints

    for condition in REQUIRES_REVIEW.get(
        finding["control_id"], ()
    ):

        if constraints.get(condition) is True:

            if cots_context.get("vendor_integration_validated") is not True:
                return result(
                    "Guided-fix",
                    f"Vendor dependency needs coordination: {condition}.",
                    rule_id="CAVR-04"
                )

    # Case 5: Vendor dependency validation

    if dep is True and cots_context.get(
        "vendor_integration_validated"
    ) is not True:

        return result(
            "Guided-fix",
            "Vendor integration must be checked before direct remediation.",
            rule_id="CAVR-05"
        )

    # Case 6: Operational requirements

    if cots_context.get("operational_requirements_met") is False:
        return result(
            "Guided-fix",
            "COTS operational requirements need review.",
            rule_id="CAVR-06"
        )

    if cots_context.get("operational_requirements_met") is None:
        return result(
            "Guided-fix" if dep is True else "Alert-only",
            "COTS operational requirements are not confirmed.",
            rule_id="CAVR-06"
        )

    # Case 7: Vendor compatibility

    if supported is None:
        return result(
            "Guided-fix",
            "Vendor compatibility is not confirmed.",
            rule_id="CAVR-07"
        )

    # Case 8: Preserve generic decision

    return result(
        generic["decision"],
        "COTS constraints checked. " + generic["reason"],
        rule_id="CAVR-08"
    )
