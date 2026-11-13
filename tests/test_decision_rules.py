## Unit tests for the CAVR rule-based decision framework.

import sys
import unittest
from copy import deepcopy
from pathlib import Path

# Import modules from src/
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from src.normalize import load_scenarios
from src.L1_rules import run_l1
from src.L2_rules import run_l2
from src.CAVR_rules import run_cavr


# Mock finding used only for unit testing
FINDING = {
    "control_id": "S3.8",
    "compliance_status": "FAILED",
    "resource_present": True,
    "severity": "HIGH"
}


class CAVRTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.cases = {
            x["id"]: x for x in load_scenarios()
        }

    # Test 1: Validate 36 scenarios
    def test_36_scenarios(self):
        self.assertEqual(len(self.cases), 36)

    # Test 2: L1 uses technical information only
    def test_l1_does_not_see_general_or_cots(self):
        case = deepcopy(self.cases["S01"])
        action = case["configuration"]["proposed_action"]

        before = run_l1(FINDING, action)

        case["general_context"]["change_approved"] = False
        case["cots_context"][
            "vendor_supported_configuration"
        ] = False

        after = run_l1(FINDING, action)

        self.assertEqual(before, after)

    # Test 3: L2 does not use COTS context
    def test_l2_does_not_see_cots(self):
        case = deepcopy(self.cases["S03"])
        action = case["configuration"]["proposed_action"]

        before = run_l2(
            FINDING,
            action,
            case["general_context"]
        )

        case["cots_context"][
            "vendor_supported_configuration"
        ] = False

        after = run_l2(
            FINDING,
            action,
            case["general_context"]
        )

        self.assertEqual(before, after)

    # Test 4: CAVR detects vendor constraints
    def test_cavr_reacts_to_vendor_constraint(self):
        case = deepcopy(self.cases["S01"])
        action = case["configuration"]["proposed_action"]

        good = run_cavr(
            FINDING,
            action,
            case["general_context"],
            case["cots_context"]
        )

        self.assertEqual(
            good["decision"],
            "Auto-fix"
        )

        case["cots_context"][
            "vendor_supported_configuration"
        ] = False

        blocked = run_cavr(
            FINDING,
            action,
            case["general_context"],
            case["cots_context"]
        )

        self.assertEqual(
            blocked["decision"],
            "Alert-only"
        )

    # Test 5: Missing context prevents automatic action
    def test_missing_generic_context_fails_closed(self):
        case = deepcopy(self.cases["S01"])

        case["general_context"][
            "change_approved"
        ] = None

        output = run_l2(
            FINDING,
            case["configuration"]["proposed_action"],
            case["general_context"]
        )

        self.assertEqual(
            output["decision"],
            "Alert-only"
        )

    # Test 6: Reject unsupported remediation actions
    def test_mismatched_action(self):
        result = run_l1(
            FINDING,
            "enable_mfa"
        )

        self.assertEqual(
            result["decision"],
            "Alert-only"
        )

    # Test 7: Manual cutover requires Guided-fix
    def test_manual_cutover_is_guided(self):
        case = self.cases["S19"]

        finding = {
            **FINDING,
            "control_id": "EC2.3"
        }

        action = case["configuration"]["proposed_action"]

        result = run_l2(
            finding,
            action,
            case["general_context"]
        )

        self.assertEqual(
            result["decision"],
            "Guided-fix"
        )


if __name__ == "__main__":
    unittest.main()
