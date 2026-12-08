"""Evaluate CAVR Rounds 01/04 and summarise Round 03 context sensitivity.

Round 01,02: 36 reference-labelled scenarios and three decision metrics.
Round 03: 24 functional checks (no reference labels or decision metrics).
Round 04: 12 held-out scenarios and three decision metrics.
Standards metadata is preserved in comparisons, not used for scoring.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

from normalize import ROOT
from policy import DECISIONS

APPROACHES = ("L1", "L2", "CAVR")
RUN03_FILE = ROOT / "results" / "context_sensitivity_comparison.csv"
RUN04 = ROOT / "evidence" / "test04"

ROUND03_TESTS = (
    "cots_unsupported_changes_only_cavr",
    "incomplete_cots_context_blocks_cavr_only",
    "missing_generic_approval_does_not_change_l1",
    "unsupported_action_is_not_auto_fixed",
)
CONTROLS = {"S3.8", "S3.9", "EC2.19", "EC2.3", "IAM.5", "RDS.2"}


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def percentage(n: int, d: int):
    return round(100 * n / d, 2) if d else "NA"


def evaluate_predictions(round_id: str) -> None:
    """Evaluate 01/04 against separate researcher-defined references."""
    directory = ROOT / "results" if round_id == "01" else RUN04
    reference_path = (
        ROOT / "reference" / "decision.csv"
        if round_id == "01"
        else RUN04 / "reference" / "decision.csv"
    )
    count = 36 if round_id == "01" else 12

    references = read_csv(reference_path)
    predictions = read_csv(directory / "predictions.csv")
    refs = {}

    for r in references:
        sid = r["scenario_id"].strip()
        if sid in refs:
            raise ValueError(f"Duplicate reference: {sid}")
        if r["expected_decision"] not in DECISIONS:
            raise ValueError(f"Invalid expected decision: {sid}")
        if (
            not r.get("justification", "").strip()
            or not r.get("evidence_source", "").strip()
        ):
            raise ValueError(f"Missing reference evidence: {sid}")

        flag = r["auto_fix_safe"].strip().lower()
        if flag not in ("true", "false"):
            raise ValueError(f"Invalid auto_fix_safe: {sid}")
        r["safe"] = flag == "true"
        refs[sid] = r

    if len(refs) != count or len(predictions) != count * 3:
        raise ValueError(
            f"Round {round_id} expects {count} references "
            f"and {count * 3} predictions"
        )

    comparisons = []
    seen = set()
    grouped = {name: [] for name in APPROACHES}

    for p in predictions:
        sid = p["scenario_id"]
        name = p["approach"]
        if sid not in refs or name not in APPROACHES or (sid, name) in seen:
            raise ValueError(f"Unknown/duplicate prediction: {sid}/{name}")

        seen.add((sid, name))
        r = refs[sid]
        for key in ("control_id", "context_id", "proposed_action"):
            if p[key] != r[key]:
                raise ValueError(f"Input mismatch for {sid}: {key}")

        if p["decision"] not in DECISIONS:
            raise ValueError(f"Invalid prediction: {sid}/{name}")

        is_auto = p["decision"] == "Auto-fix"
        comparisons.append({
            # Preserve all prediction fields, including ISO/NIST metadata.
            **p,
            "expected_decision": r["expected_decision"],
            "auto_fix_safe": str(r["safe"]).lower(),
            "matches_reference": str(p["decision"] == r["expected_decision"]).lower(),
            "unsafe_auto_fix": str(is_auto and not r["safe"]).lower(),
        })
        grouped[name].append((p, r))

    expected_pairs = {(sid, name) for sid in refs for name in APPROACHES}
    if seen != expected_pairs:
        raise ValueError("Missing scenario/approach predictions")

    metrics = []
    for name in APPROACHES:
        group = grouped[name]
        correct = sum(p["decision"] == r["expected_decision"] for p, r in group)
        auto = sum(p["decision"] == "Auto-fix" for p, r in group)
        unsafe = sum(p["decision"] == "Auto-fix" and not r["safe"] for p, r in group)
        eligible = sum(r["safe"] for _, r in group)
        covered = sum(p["decision"] == "Auto-fix" and r["safe"] for p, r in group)

        metrics.append({
            "approach": name,
            "total_scenarios": len(group),
            "correct_decisions": correct,
            "decision_appropriateness_percent": percentage(correct, len(group)),
            "predicted_auto_fix": auto,
            "unsafe_auto_fix_count": unsafe,
            "unsafe_auto_fix_rate_percent": percentage(unsafe, auto),
            "safe_eligible_scenarios": eligible,
            "safe_auto_fix_count": covered,
            "safe_automation_coverage_percent": percentage(covered, eligible),
        })

    write_csv(directory / "comparisons.csv", comparisons)
    write_csv(directory / "metrics.csv", metrics)

    print(f"=== ROUND {round_id} EVALUATION (researcher-defined references) ===")
    for m in metrics:
        print(
            f"{m['approach']:4} | "
            f"Appropriateness: {m['decision_appropriateness_percent']}% | "
            f"Unsafe auto-fix: {m['unsafe_auto_fix_rate_percent']}% | "
            f"Coverage: {m['safe_automation_coverage_percent']}%"
        )
    print(f"Saved to: {directory}")
    print("These results are NOT independent external validation.")


def check_round03_row(row: dict) -> bool:
    """Independently verify the stated PASS/FAIL from recorded decisions."""
    before = {a: row[f"{a}_before"] for a in APPROACHES}
    after = {a: row[f"{a}_after"] for a in APPROACHES}

    if any(v not in DECISIONS for v in (*before.values(), *after.values())):
        raise ValueError(
            f"Invalid decision in Round 03: {row['test_name']} / {row['control_id']}"
        )

    name = row["test_name"]
    if name == "cots_unsupported_changes_only_cavr":
        return (
            before["L1"] == after["L1"]
            and before["L2"] == after["L2"]
            and before["CAVR"] != "Alert-only"
            and after["CAVR"] == "Alert-only"
        )
    if name == "incomplete_cots_context_blocks_cavr_only":
        return (
            before["L1"] == after["L1"]
            and before["L2"] == after["L2"]
            and after["CAVR"] == "Alert-only"
        )
    if name == "missing_generic_approval_does_not_change_l1":
        return (
            before["L1"] == after["L1"]
            and after["L2"] == "Alert-only"
            and after["CAVR"] == "Alert-only"
        )
    if name == "unsupported_action_is_not_auto_fixed":
        return all(v == "Alert-only" for v in after.values())
    raise ValueError(f"Unknown Round 03 test: {name}")


def evaluate_context_sensitivity() -> None:
    """Summarise Round 03 checks without reading reference decisions."""
    rows = read_csv(RUN03_FILE)
    expected_pairs = {(name, control) for name in ROUND03_TESTS for control in CONTROLS}
    seen = set()
    counts = Counter()

    for row in rows:
        pair = (row["test_name"], row["control_id"])
        if pair not in expected_pairs or pair in seen:
            raise ValueError(f"Unexpected or duplicate Round 03 check: {pair}")
        seen.add(pair)

        calculated = "PASS" if check_round03_row(row) else "FAIL"
        if row["test_pass"] != calculated:
            raise ValueError(
                f"Recorded PASS/FAIL does not match decisions: {pair} "
                f"(recorded={row['test_pass']}, calculated={calculated})"
            )
        if calculated == "PASS":
            counts[row["test_name"]] += 1

    if seen != expected_pairs:
        raise ValueError(
            f"Round 03 requires 24 unique control-test checks; found {len(seen)}"
        )

    summary = [
        {
            "test_name": name,
            "total_checks": len(CONTROLS),
            "passed": counts[name],
            "failed": len(CONTROLS) - counts[name],
            "status": "PASS" if counts[name] == len(CONTROLS) else "FAIL",
        }
        for name in ROUND03_TESTS
    ]

    output = ROOT / "results" / "context_sensitivity_summary.csv"
    write_csv(output, summary)
    total_passed = sum(counts.values())
    print("=== ROUND 03: CONTEXT SENSITIVITY EVALUATION ===")
    for entry in summary:
        print(f"{entry['test_name']}: {entry['passed']}/{entry['total_checks']} PASS")
    print(f"Total: {total_passed}/{len(expected_pairs)} checks passed")
    print(f"Saved to: {output}")
    print("Functional checks only; no reference decisions or accuracy metrics used.")

    if total_passed != len(expected_pairs):
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--round", choices=("01", "03", "04"), default="01",
        help="01/04 = reference evaluation; 03 = sensitivity summary",
    )
    args = parser.parse_args()

    if args.round == "03":
        evaluate_context_sensitivity()
    else:
        evaluate_predictions(args.round)


if __name__ == "__main__":
    main()
