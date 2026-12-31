import json
from pathlib import Path
import tempfile
import unittest

from nicdiff import compare, load

HERE = Path(__file__).parent
BEFORE = HERE / "before.json"
AFTER = HERE / "after.json"


class NetworkChange(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp = Path(folder.name) / "snapshot.json"
        self.data = json.loads(BEFORE.read_text(encoding="utf-8"))
        self.card = self.data["interfaces"][0]

    def changes(self):
        self.temp.write_text(json.dumps(self.data), encoding="utf-8-sig")
        return list(compare(load(BEFORE), load(self.temp)))

    def test_move(self):
        self.assertEqual(list(compare(load(BEFORE), load(AFTER))),
                         ["Ethernet / dns: 192.0.2.10, 192.0.2.11 -> 198.51.100.53"])

    def test_bom_and_different_capture_time(self):
        self.data["captured"] = "2026-04-15T00:00:00Z"
        self.assertEqual(self.changes(), [])

    def test_interface_rename_does_not_hide_a_dns_reorder(self):
        self.card["name"] = "Dock"
        self.card["dns"].reverse()
        changes = self.changes()
        self.assertEqual(changes[0], "Ethernet: renamed to Dock")
        self.assertIn("Dock / dns order", changes[1])

    def test_dhcp_clue(self):
        self.card.update(addresses=["169.254.12.20/16"], gateways=[], dns=[])
        details = "\n".join(self.changes())
        for clue in ("link-local", "default route", "no IPv4 DNS"):
            self.assertIn(clue, details)

    def test_link_local_alongside_a_normal_address(self):
        self.card["addresses"].append("169.254.12.20/16")
        self.assertEqual(len(self.changes()), 1)

    def test_unplugged_dock_is_not_a_lost_gateway(self):
        self.data["interfaces"] = []
        self.assertEqual(self.changes(), ["Ethernet: no longer in the capture"])

    def test_different_adapter_same_name(self):
        self.card["id"] = "usb"
        self.assertEqual(len(self.changes()), 2)

    def test_host_mismatch(self):
        self.data["host"] = "ANOTHER-PC"
        with self.assertRaisesRegex(ValueError, "different computers"):
            self.changes()

    def test_duplicate_adapter_id(self):
        self.data["interfaces"].append(self.card.copy())
        with self.assertRaisesRegex(ValueError, "duplicate interface"):
            self.changes()

    def test_no_default_prefix(self):
        self.card["addresses"] = ["192.0.2.34"]
        with self.assertRaisesRegex(ValueError, "missing prefix"):
            self.changes()

    def test_scalar_dns_is_not_a_list(self):
        self.card["dns"] = "192.0.2.53"
        with self.assertRaisesRegex(ValueError, "list of strings"):
            self.changes()
