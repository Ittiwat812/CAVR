"""Minimal, decision-only CAVR experiment. Never changes AWS resources."""
import argparse
import csv
from pathlib import Path

import yaml

ACTIONS = {
    "S3.8": "block_public_access",
    "EC2.13": "restrict_ssh",
}
AUTO, GUIDED, ALERT = "auto-fix", "guided-fix", "alert-only"


def baseline(scenario):
    """Simple, declared configuration-only baseline (NOT AWS CSPM's decision)."""
    finding = scenario["finding"]
    control = finding.get("control_id")
    if ACTIONS.get(control) == finding.get("proposed_action"):
        return AUTO
    return ALERT


def cavr(scenario):
    """Same finding/action as baseline plus organisation context."""
    if baseline(scenario) == ALERT:
        return ALERT
    ctx = scenario.get("context") or {}
    environment = ctx.get("environment")
    dependency = ctx.get("dependency")
    tested = ctx.get("change_prevalidated")

    # Unknown/malformed context: don't approve a change.
    if environment not in ("test", "production"):
        return ALERT
    if dependency not in ("none", "required", "unknown"):
        return ALERT
    if dependency == "unknown" or not isinstance(tested, bool):
        return ALERT

    if dependency == "required" or not tested:
        return GUIDED
    return AUTO


def score(rows, name):
    predicted = [row[name] for row in rows]
    correct = sum(p == r["expected"] for p, r in zip(predicted, rows))
    auto_count = sum(p == AUTO for p in predicted)
    unsafe_auto = sum(p == AUTO and r["expected"] != AUTO for p, r in zip(predicted, rows))
    safe_total = sum(r["expected"] == AUTO for r in rows)
    safe_auto = sum(p == AUTO and r["expected"] == AUTO for p, r in zip(predicted, rows))
    return {
        "decision_appropriateness": f"{correct}/{len(rows)} = {correct/len(rows):.1%}",
        "unsafe_auto_fix_rate": (f"{unsafe_auto}/{auto_count} = {unsafe_auto/auto_count:.1%}" if auto_count else "N/A (no auto-fix decisions)"),
        "safe_automation_coverage": (f"{safe_auto}/{safe_total} = {safe_auto/safe_total:.1%}" if safe_total else "N/A (no safe-auto scenarios)"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenarios", default="scenarios.yaml")
    parser.add_argument("--expected", default="expected.csv")
    parser.add_argument("--output", default="results.csv")
    args = parser.parse_args()

    scenarios = yaml.safe_load(Path(args.scenarios).read_text(encoding="utf-8"))
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("scenarios.yaml must be a nonempty YAML list")

    with open(args.expected, encoding="utf-8-sig", newline="") as f:
        refs = {r["scenario_id"]: r["expected_decision"] for r in csv.DictReader(f)}

    rows = []
    seen = set()
    for s in scenarios:
        sid = s["scenario_id"]
        if sid in seen:
            raise ValueError(f"Duplicate scenario_id: {sid}")
        seen.add(sid)
        if sid not in refs:
            raise ValueError(f"Missing independent expected decision: {sid}")
        if refs[sid] not in (AUTO, GUIDED, ALERT):
            raise ValueError(f"Invalid expected decision for {sid}")
        rows.append({
            "scenario_id": sid,
            "control_id": s["finding"]["control_id"],
            "expected": refs[sid],
            "baseline": baseline(s),
            "cavr": cavr(s),
        })
    if set(refs) != seen:
        raise ValueError(f"Labels without matching scenario: {sorted(set(refs) - seen)}")

    with open(args.output, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Evaluated {len(rows)} scenarios -> {args.output}")
    for col in ("baseline", "cavr"):
        print(f"\n{col.upper()}")
        for key, value in score(rows, col).items():
            print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
