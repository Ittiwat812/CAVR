
## Round 3: Context Sensitivity Testing for CAVR.

import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from src.normalize import load_scenarios
from src.L1_rules import run_l1
from src.L2_rules import run_l2
from src.CAVR_rules import run_cavr


def stub_finding(control_id):
    """Synthetic finding for rule testing only."""
    return {
        "control_id": control_id,
        "compliance_status": "FAILED",
        "resource_present": True,
        "severity": "HIGH",
    }


class ContextSensitivityTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.c1_cases = [
            s for s in load_scenarios()
            if s["context_id"] == "C1"
        ]

        assert len(cls.c1_cases) == 6

    # TEST 1: Unsupported Vendor Configuration
    def test_cots_unsupported_changes_only_cavr(self):

        for case in self.c1_cases:
            with self.subTest(control=case["control_id"]):

                finding = stub_finding(case["control_id"])
                action = case["configuration"]["proposed_action"]

                general = deepcopy(case["general_context"])
                cots = deepcopy(case["cots_context"])

                unsupported = deepcopy(cots)
                unsupported["vendor_supported_configuration"] = False

                l1_before = run_l1(finding, action)
                l2_before = run_l2(finding, action, general)

                cavr_before = run_cavr(
                    finding, action, general, cots
                )

                cavr_after = run_cavr(
                    finding, action, general, unsupported
                )

                self.assertEqual(
                    l1_before,
                    run_l1(finding, action)
                )

                self.assertEqual(
                    l2_before,
                    run_l2(finding, action, general)
                )

                self.assertNotEqual(
                    cavr_before["decision"], "Alert-only"
                )

                self.assertEqual(
                    cavr_after["decision"], "Alert-only"
                )

    # TEST 2: Missing Change Approval
    def test_missing_generic_approval_does_not_change_l1(self):

        for case in self.c1_cases:
            with self.subTest(control=case["control_id"]):

                finding = stub_finding(case["control_id"])
                action = case["configuration"]["proposed_action"]

                general = deepcopy(case["general_context"])
                cots = deepcopy(case["cots_context"])

                l1_before = run_l1(finding, action)

                general["change_approved"] = None

                self.assertEqual(
                    run_l1(finding, action),
                    l1_before
                )

                self.assertEqual(
                    run_l2(finding, action, general)["decision"],
                    "Alert-only"
                )

                self.assertEqual(
                    run_cavr(
                        finding, action, general, cots
                    )["decision"],
                    "Alert-only"
                )

    # TEST 3: Incomplete COTS Information
    def test_incomplete_cots_context_blocks_cavr_only(self):

        for case in self.c1_cases:
            with self.subTest(control=case["control_id"]):

                finding = stub_finding(case["control_id"])
                action = case["configuration"]["proposed_action"]

                general = deepcopy(case["general_context"])
                cots = deepcopy(case["cots_context"])

                l2_before = run_l2(
                    finding, action, general
                )

                cots["cots_information_complete"] = False

                self.assertEqual(
                    run_l2(finding, action, general),
                    l2_before
                )

                self.assertEqual(
                    run_cavr(
                        finding, action, general, cots
                    )["decision"],
                    "Alert-only"
                )

    # TEST 4: Invalid Remediation Action
    def test_unsupported_action_is_not_auto_fixed(self):

        for case in self.c1_cases:
            with self.subTest(control=case["control_id"]):

                finding = stub_finding(case["control_id"])
                action = "not_a_supported_action"

                self.assertEqual(
                    run_l1(finding, action)["decision"],
                    "Alert-only"
                )

                self.assertEqual(
                    run_l2(
                        finding,
                        action,
                        case["general_context"]
                    )["decision"],
                    "Alert-only"
                )

                self.assertEqual(
                    run_cavr(
                        finding,
                        action,
                        case["general_context"],
                        case["cots_context"]
                    )["decision"],
                    "Alert-only"
                )


if __name__ == "__main__":
    unittest.main()
