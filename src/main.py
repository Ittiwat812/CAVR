import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINDINGS_DIR = ROOT / "findings"

FILES = [
    "S3-8.json",
    "S3-9.json",
    "EC2-19.json",
    "EC2-3.json",
    "IAM5.json",
    "RDS2.json",
]


def load_finding(filename):
    path = FINDINGS_DIR / filename

    with open(path, "r", encoding="utf-8-sig") as file:
        data = json.load(file)

    # Read relevant fields from AWS ASFF JSON
    compliance = data.get("Compliance", {})
    severity = data.get("Severity", {})
    resources = data.get("Resources", [])
    remediation = data.get("Remediation", {}).get(
        "Recommendation", {}
    )

    resource = resources[0] if resources else {}

    return {
        "control_id": compliance.get("SecurityControlId"),
        "title": data.get("Title"),
        "resource_type": resource.get("Type"),
        "resource_id": resource.get("Id"),
        "severity": severity.get("Label"),
        "compliance_status": compliance.get("Status"),
        "remediation_recommendation": remediation.get("Text"),
        "remediation_url": remediation.get("Url"),
    }


def main():
    findings = []

    for filename in FILES:
        finding = load_finding(filename)
        findings.append(finding)

        print(
            f"{finding['control_id']} | "
            f"{finding['compliance_status']} | "
            f"{finding['severity']} | "
            f"{finding['resource_type']}"
        )

    print(f"\nTotal findings loaded: {len(findings)}")


if __name__ == "__main__":
    main()
