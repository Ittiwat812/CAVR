from standards_mapping import get_rule_reference

# A proposed action is researcher-defined from the AWS recommendation.
# Security Hub's remediation text is guidance, NOT an executable action.
ACTIONS = {
    "S3.8": "enable_bucket_block_public_access",
    "S3.9": "enable_s3_server_access_logging",
    "EC2.19": "restrict_unrestricted_security_group_ingress",
    "EC2.3": "migrate_to_encrypted_ebs_volume",
    "IAM.5": "enable_iam_user_mfa",
    "RDS.2": "disable_rds_public_access",
}

# For each control, generic context must confirm these conditions.
# These are researcher-defined and AI criteria based on AWS security guidance, NIST SP 800-128 and AWS operational practices; not AWS policy output.
TECHNICAL_PREREQUISITES = {
    "S3.8": {
        "approved_nonpublic_access_path_tested": True,
        "public_access_required_by_application": False,
    },
    "S3.9": {
        "log_destination_bucket_ready": True,
        "log_delivery_permissions_verified": True,
        "logging_retention_approved": True,
    },
    "EC2.19": {
        "approved_source_ranges_defined": True,
        "out_of_band_management_access_tested": True,
        "replacement_ingress_connectivity_verified": True,
    },
    "EC2.3": {
        "verified_backup_available": True,
        "encrypted_replacement_volume_ready": True,
        "cutover_and_recovery_plan_tested": True,
    },
    "IAM.5": {
        "mfa_enrolment_device_available": True,
        "account_owner_contactable": True,
        "recovery_process_confirmed": True,
    },
    "RDS.2": {
        "private_network_route_tested": True,
        "all_database_clients_private_access_verified": True,
        "public_endpoint_needed_for_application": False,
    },
}

# These activities require human participation in this experimental model.
MANUAL_REQUIREMENTS = {
    "EC2.3": "manual_cutover_required",
    "IAM.5": "user_enrolment_required",
}

DECISIONS = ("Auto-fix", "Guided-fix", "Alert-only")


def result(decision, reason, rule_id=None):

    reference = get_rule_reference(rule_id)

    return {
        "decision": decision,
        "reason": reason,
        "rule_id": rule_id or "",
        "iso_reference": ", ".join(reference["iso"]),
        "nist_reference": ", ".join(reference["nist"]),
        "security_principle": reference["principle"]
    }
