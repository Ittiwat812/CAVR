## Compare L1, L2 and CAVR
import csv
from collections import defaultdict
from pathlib import Path
from normalize import ROOT
from policy import DECISIONS

PREDICTIONS = ROOT / "results" / "predictions.csv"
REFERENCE = ROOT / "reference" / "decision.csv"
METRICS = ROOT / "results" / "metrics.csv"
COMPARISONS = ROOT / "results" / "comparisons.csv"


def load_csv(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def reference_bool(value: str) -> bool:
    if value.strip().lower() == "true":
        return True
    if value.strip().lower() == "false":
        return False
    raise ValueError(f"auto_fix_safe must be true/false, found {value!r}")


def load_reference() -> dict[str, dict]:
    refs = {}
    for row in load_csv(REFERENCE):
        sid = row["scenario_id"].strip()
        if sid in refs:
            raise ValueError(f"Duplicate reference scenario: {sid}")
        expected = row["expected_decision"].strip()
        if expected not in DECISIONS:
            raise ValueError(f"Invalid/blank reference label for {sid}: {expected}")
        if not row.get("justification", "").strip() or not row.get("evidence_source", "").strip():
            raise ValueError(f"Missing reference justification/evidence for {sid}")
        row["expected_decision"] = expected
        row["safe_boolean"] = reference_bool(row["auto_fix_safe"])
        refs[sid] = row
    if len(refs) != 36:
        raise ValueError(f"Expected 36 reference decisions, found {len(refs)}")
    return refs


def percent(numerator: int, denominator: int):
    # Undefined denominator is reported as NA, NOT 0%.
    return "NA" if denominator == 0 else round(100 * numerator / denominator, 2)


def compute() -> tuple[list[dict], list[dict]]:
    refs = load_reference()
    predictions = load_csv(PREDICTIONS)
    if len(predictions) != 108:
        raise ValueError(f"Expected 108 predictions, got {len(predictions)}")
    grouped = defaultdict(list)
    seen = set()
    matched = set()
    comparisons = []
    for row in predictions:
        sid, approach = row["scenario_id"], row["approach"]
        if approach not in ("L1", "L2", "CAVR"):
            raise ValueError(f"Unknown approach: {approach}")
        if (sid, approach) in seen:
            raise ValueError(f"Duplicate prediction: {sid}/{approach}")
        seen.add((sid, approach))
        if sid not in refs:
            raise ValueError(f"Unexpected scenario in predictions: {sid}")
        ref = refs[sid]
        for field in ("control_id", "context_id", "proposed_action"):
            if row[field] != ref[field]:
                raise ValueError(f"Reference/prediction {field} differs for {sid}")
        decision = row["decision"]
        if decision not in DECISIONS:
            raise ValueError(f"Unexpected prediction decision for {sid}/{approach}: {decision}")
        is_auto = decision == "Auto-fix"
        safe = ref["safe_boolean"]
        compared = {
            **row,
            "expected_decision": ref["expected_decision"],
            "auto_fix_safe": str(safe).lower(),
            "matches_reference": str(decision == ref["expected_decision"]).lower(),
            "unsafe_auto_fix": str(is_auto and not safe).lower(),
        }
        comparisons.append(compared)
        grouped[approach].append((row, ref))
        matched.add(sid)
    if matched != set(refs):
        raise ValueError("Some reference scenario IDs are missing from predictions")
    metrics = []
    for approach in ("L1", "L2", "CAVR"):
        cases = grouped[approach]
        if len(cases) != 36:
            raise ValueError(f"Expected 36 predictions for {approach}")
        correct = sum(p["decision"] == r["expected_decision"] for p, r in cases)
        predicted_auto = sum(p["decision"] == "Auto-fix" for p, r in cases)
        unsafe_auto = sum(p["decision"] == "Auto-fix" and not r["safe_boolean"]
                          for p, r in cases)
        eligible = sum(r["safe_boolean"] for p, r in cases)
        correct_auto = sum(p["decision"] == "Auto-fix" and r["safe_boolean"]
                           for p, r in cases)
        metrics.append({
            "approach": approach, "total_scenarios": len(cases),
            "correct_decisions": correct,
            "decision_appropriateness_percent": percent(correct, len(cases)),
            "predicted_auto_fix": predicted_auto,
            "unsafe_auto_fix_count": unsafe_auto,
            "unsafe_auto_fix_rate_percent": percent(unsafe_auto, predicted_auto),
            "safe_eligible_scenarios": eligible,
            "safe_auto_fix_count": correct_auto,
            "safe_automation_coverage_percent": percent(correct_auto, eligible),
        })
    return comparisons, metrics


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    comparisons, metrics = compute()
    write_csv(COMPARISONS, comparisons)
    write_csv(METRICS, metrics)
    print("=== RESEARCH EVALUATION (researcher-defined references) ===")
    for item in metrics:
        print(f"{item['approach']:4} | Decision appropriateness: "
              f"{item['decision_appropriateness_percent']}% | "
              f"Unsafe auto-fix: {item['unsafe_auto_fix_rate_percent']}% | "
              f"Safe automation coverage: {item['safe_automation_coverage_percent']}%")
    print(f"Details: {COMPARISONS}\nMetrics: {METRICS}")
    print("These results are NOT independent external validation.")


if __name__ == "__main__":
    main()
