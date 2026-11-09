"""Optional: read-only AWS Security Hub CSPM (ASFF) findings exporter."""
import argparse
import csv

import boto3

ACTIONS = {"S3.8": "block_public_access", "EC2.13": "restrict_ssh"}

parser = argparse.ArgumentParser()
parser.add_argument("--profile", required=True)
parser.add_argument("--region", default="eu-west-2")
parser.add_argument("--limit", type=int, default=50)
parser.add_argument("--output", default="aws_candidates.csv")
args = parser.parse_args()

client = boto3.Session(profile_name=args.profile, region_name=args.region).client("securityhub")
page_iterator = client.get_paginator("get_findings").paginate(
    Filters={
        "ComplianceStatus": [{"Value": "FAILED", "Comparison": "EQUALS"}],
        "RecordState": [{"Value": "ACTIVE", "Comparison": "EQUALS"}],
    },
    PaginationConfig={"MaxItems": args.limit},
)
rows = []
for page in page_iterator:
    for finding in page["Findings"]:
        control = finding.get("Compliance", {}).get("SecurityControlId")
        if control not in ACTIONS:
            continue
        for resource in finding.get("Resources", []):
            rows.append({
                "finding_id": finding["Id"],
                "control_id": control,
                "resource_id": resource.get("Id", ""),
                "proposed_action": ACTIONS[control],
                "finding_title": finding.get("Title", ""),
            })

with open(args.output, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["finding_id", "control_id", "resource_id", "proposed_action", "finding_title"])
    writer.writeheader()
    writer.writerows(rows)
print(f"Exported {len(rows)} candidate records -> {args.output}")
print("Manually select lab-only resources and add simulated organisation context to scenarios.yaml.")
