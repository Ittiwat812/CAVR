"""Standards-informed justification for CAVR decision rules.

ISO/IEC 27002:2022: information security control guidance (no Annex A prefix).
NIST SP 800-53 Rev. 5: control identifiers.
NIST SP 800-128 (2011, updated 2019): overarching configuration
management guidance, not the source of the NIST control identifiers.

Researcher-selected mappings added for traceability after rule development.
They do not establish formal compliance or prescribe the decision labels.
An empty ISO list means no specific ISO control is assigned to that rule.
"""

RULE_REFERENCES = {

    # L1
    "L1-01": {
        "iso": ['8.9'],
        "nist": ['CM-6'],
        "principle": 'Configuration management',
    },
    "L1-02": {
        "iso": ['8.9', '8.16'],
        "nist": ['CM-6', 'CA-7'],
        "principle": 'Configuration and finding validation',
    },
    "L1-03": {
        "iso": [],
        "nist": ['RA-3'],
        "principle": 'Risk assessment information',
    },
    "L1-04": {
        "iso": ['8.32'],
        "nist": ['CM-3'],
        "principle": 'Controlled manual intervention',
    },
    "L1-05": {
        "iso": ['8.9'],
        "nist": ['CM-6'],
        "principle": 'Configuration baseline enforcement',
    },

    # L2
    "L2-01": {
        "iso": ['8.32'],
        "nist": ['RA-3', 'CM-4'],
        "principle": 'Operational context assessment',
    },
    "L2-02": {
        "iso": ['8.31', '8.32'],
        "nist": ['CM-4'],
        "principle": 'Environment validation',
    },
    "L2-03": {
        "iso": [],
        "nist": ['RA-3'],
        "principle": 'Business criticality information',
    },
    "L2-04": {
        "iso": ['8.32'],
        "nist": ['CM-3', 'CM-4'],
        "principle": 'Change readiness validation',
    },
    "L2-05": {
        "iso": ['8.9', '8.32'],
        "nist": ['CM-6', 'CM-3(2)'],
        "principle": 'Technical prerequisite validation',
    },
    "L2-06": {
        "iso": ['8.32', '5.30'],
        "nist": ['CM-3', 'CM-4', 'CP-10'],
        "principle": 'Change preparation and recovery',
    },
    "L2-07": {
        "iso": ['8.32'],
        "nist": ['CM-3'],
        "principle": 'Human intervention requirements',
    },
    "L2-08": {
        "iso": ['8.9', '8.32'],
        "nist": ['CM-3', 'CM-4', 'CM-6'],
        "principle": 'Validated operational readiness',
    },

    # CAVR
    "CAVR-01": {
        "iso": ['5.19', '5.21'],
        "nist": ['SR-3'],
        "principle": 'Supplier dependency assessment',
    },
    "CAVR-02": {
        "iso": ['5.20', '5.22', '8.32'],
        "nist": ['RA-7', 'CM-3', 'SR-3'],
        "principle": 'Alternative risk treatment review',
    },
    "CAVR-03": {
        "iso": ['5.20', '5.22'],
        "nist": ['CM-6', 'SR-3'],
        "principle": 'Supplier-supported configuration',
    },
    "CAVR-04": {
        "iso": ['5.19', '5.21', '8.32'],
        "nist": ['SR-3', 'CM-4'],
        "principle": 'Control-specific supplier constraints',
    },
    "CAVR-05": {
        "iso": ['5.22', '8.32'],
        "nist": ['SR-6', 'CM-4'],
        "principle": 'Supplier integration validation',
    },
    "CAVR-06": {
        "iso": ['5.30', '8.32'],
        "nist": ['CM-4'],
        "principle": 'Operational requirement validation',
    },
    "CAVR-07": {
        "iso": ['5.20', '5.22'],
        "nist": ['SR-3', 'CM-6'],
        "principle": 'Vendor compatibility assessment',
    },
    "CAVR-08": {
        "iso": ['5.19', '5.21', '5.22', '8.32'],
        "nist": ['SR-3', 'CM-3', 'CM-4'],
        "principle": 'COTS-aware remediation validation',
    },
}


def get_rule_reference(rule_id):
    return RULE_REFERENCES.get(
        rule_id, {"iso": [], "nist": [], "principle": ""}
    )
