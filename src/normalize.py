## Read exported AWS ASFF JSON and 36 input-only YAML scenarios.
import json
from pathlib import Path
import yaml
from policy import ACTIONS

ROOT = Path(__file__).resolve().parents[1]
FINDINGS_DIR = ROOT / "findings"
SCENARIOS_DIR = ROOT / "scenarios"
FORBIDDEN = {"expected_decision", "expected_result", "reference_decision", "auto_fix_safe", "test_action"}


def _reject_answers(value, location="scenario"):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FORBIDDEN:
                raise ValueError(f"Reference field '{key}' found in {location}")
            _reject_answers(item, location)
    elif isinstance(value, list):
        for item in value:
            _reject_answers(item, location)


def load_scenarios() -> list[dict]:
    cases = []
    pairs = set()
    ids = set()
    for idx in range(1, 7):
        path = SCENARIOS_DIR / f"C{idx}.yaml"
        if not path.is_file():
            raise FileNotFoundError(f"Scenario file not found: {path}")
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        batch = data.get("scenarios") if isinstance(data, dict) else None
        if not isinstance(batch, list) or len(batch) != 6:
            raise ValueError(f"{path.name}: expected exactly 6 scenarios")
        for case in batch:
            _reject_answers(case, str(path))
            cid, sid, group = case["control_id"], case["id"], case["context_id"]
            if cid not in ACTIONS or group != f"C{idx}":
                raise ValueError(f"{sid}: control/context mismatch")
            if sid in ids or (cid, group) in pairs:
                raise ValueError(f"Duplicate id/control-context pair: {sid}")
            ids.add(sid)
            pairs.add((cid, group))
            for field in ("configuration", "general_context", "cots_context"):
                if not isinstance(case.get(field), dict):
                    raise ValueError(f"{sid}: missing {field}")
            cases.append(case)
    if len(cases) != 36 or pairs != {(c, f"C{i}") for c in ACTIONS for i in range(1,7)}:
        raise ValueError("Expected all 36 unique control x context pairs")
    return sorted(cases, key=lambda x: int(x["id"][1:]))


def load_finding(filename: str, expected_control: str) -> dict:
    if Path(filename).name != filename or not filename.endswith(".json"):
        raise ValueError(f"Unsafe finding filename: {filename}")
    path = FINDINGS_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"AWS ASFF finding missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not data.get("SchemaVersion"):
        raise ValueError(f"{filename}: not an ASFF JSON finding")
    compliance = data.get("Compliance") or {}
    resource_list = data.get("Resources") or []
    severity = data.get("Severity") or {}
    control = compliance.get("SecurityControlId")
    if control != expected_control:
        raise ValueError(f"{filename}: control {control!r} != {expected_control}")
    if compliance.get("Status") != "FAILED":
        raise ValueError(f"{filename}: compliance status is not FAILED")
    if not resource_list or not isinstance(resource_list[0], dict):
        raise ValueError(f"{filename}: missing ASFF resource")
    if not severity.get("Label"):
        raise ValueError(f"{filename}: missing ASFF severity")
    rec = (data.get("Remediation") or {}).get("Recommendation") or {}
    res = resource_list[0]
    return {
        "control_id": control,
        "compliance_status": compliance["Status"],
        "severity": severity["Label"],
        "resource_type": res.get("Type"),
        "resource_present": bool(res.get("Id")),
        "title": data.get("Title", ""),
        "aws_recommendation": rec.get("Text", ""),
    }
