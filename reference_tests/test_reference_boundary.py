import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ReferenceBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boundary = json.loads((ROOT / "REFERENCE_BOUNDARY.json").read_text(encoding="utf-8"))

    def test_fork_is_not_misrepresented_as_application(self):
        self.assertFalse(self.boundary["application_intended"])
        self.assertIn("upstream-fork", self.boundary["decision"])

    def test_upstream_and_local_repositories_are_distinct(self):
        self.assertEqual(self.boundary["upstream"]["repository"], "https://github.com/librelane/librelane")
        self.assertEqual(self.boundary["local_fork"]["repository"], "https://github.com/eakarsu/librelane")

    def test_local_overlay_is_quarantined(self):
        self.assertTrue(self.boundary["local_fork"]["contains_local_overlay"])
        self.assertTrue(self.boundary["local_fork"]["overlay_status"].startswith("unsupported"))

    def test_license_inventory_is_explicit(self):
        self.assertEqual(self.boundary["license"]["code"], "Apache-2.0")
        self.assertEqual(self.boundary["license"]["nix_files"], "MIT")

    def test_submodule_checkouts_are_not_claimed(self):
        self.assertEqual(len(self.boundary["submodules"]), 2)
        self.assertTrue(all(item["checkout_present"] is False for item in self.boundary["submodules"]))

    def test_supported_local_commands_are_non_operational(self):
        commands = self.boundary["supported_local_entry_points"]
        self.assertEqual(set(commands), {"validate_reference", "show_status"})
        self.assertNotIn("run", commands)

    def test_product_extraction_contract_is_documented(self):
        overlay = (ROOT / "LOCAL_OVERLAY.md").read_text(encoding="utf-8")
        self.assertIn("separate product", overlay)
        self.assertIn("job isolation", overlay)


if __name__ == "__main__":
    unittest.main()
