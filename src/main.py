## Generate 36 x 3 rule-based predictions 
import csv
from pathlib import Path
from normalize import ROOT, load_scenarios, load_finding
from L1_rules import run_l1
from L2_rules import run_l2
from CAVR_rules import run_cavr

OUTPUT = ROOT / "results" / "predictions.csv"
FIELDS = ["scenario_id", "control_id", "context_id", "proposed_action",
          "approach", "decision", "reason"]


def make_predictions() -> list[dict]:
    cache = {}
    predictions = []
    for scenario in load_scenarios():
        config = scenario["configuration"]
        file_name, control = config["finding_file"], scenario["control_id"]
        if file_name not in cache:
            cache[file_name] = load_finding(file_name, control)
        finding = cache[file_name]
        if finding["control_id"] != control:
            raise ValueError(f"{scenario['id']}: finding mismatch")
        action = config["proposed_action"]
        # Each model receives only its permitted inputs.
        decisions = {
            "L1": run_l1(finding, action),
            "L2": run_l2(finding, action, scenario["general_context"]),
            "CAVR": run_cavr(finding, action, scenario["general_context"],
                             scenario["cots_context"]),
        }
        for approach, output in decisions.items():
            predictions.append({
                "scenario_id": scenario["id"], "control_id": control,
                "context_id": scenario["context_id"], "proposed_action": action,
                "approach": approach, **output,
            })
    assert len(predictions) == 108, "Expected 36 x 3 = 108 predictions"
    return predictions


def main() -> None:
    predictions = make_predictions()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(predictions)
    print(f"Generated {len(predictions)} predictions -> {OUTPUT}")
    for row in predictions[:9]:
        print(f"{row['scenario_id']} {row['approach']:<4} "
              f"{row['decision']:<11} {row['reason']}")
    print("No AWS resources modified. Reference decisions were NOT loaded.")


if __name__ == "__main__":
    main()
