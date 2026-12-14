import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts import registry as reg


class RegistryTests(TestCase):
    def test_prefix_equivalence(self):
        for strings in [
            ("00:55:DA:0", "00:55:DA:00/28", "0055DA0"),
            ("00:1B:C5:00:0", "00:1B:C5:00:00/36", "001BC5000"),
        ]:
            self.assertEqual({reg.key_of(v) for v in strings}, {strings[-1]})
        self.assertNotEqual(reg.key_of("0055DA"), reg.key_of("0055DA0"))

    def test_reject_unaligned(self):
        for invalid in [
            "0055DA01/28",
            "00:ZZ:43",
            "AB",
            "1BCDEF/36",
            "1234567890",
            "001122/25",
        ]:
            with self.assertRaises(ValueError):
                reg.key_of(invalid)

    def test_reference_names(self):
        r = reg.entry(
            "001122", "Raptor Engineering", "MA-L", "Detroit MI US 48201", "IEEE"
        )
        self.assertIsNone(r["device_type"])
        self.assertEqual(r["country"], "US")
        reg.add_alias(r, "RAPTOR ENGINEERING")
        reg.add_alias(r, "Previous Name")
        self.assertEqual(r["aliases"], ["Previous Name"])

    def test_csv_quotes(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "data.csv"
            f.write_text(
                'Registry,Assignment,Organization Name,Organization Address\nMA-L,001122,"One, ""Two""","a\nb US 12345"\n'
            )
            self.assertEqual(
                list(reg.read_ieee(f, "mal")),
                [("001122", 'One, "Two"', "MA-L", "a b US 12345")],
            )

    def test_history_snapshot(self):
        a = [["123456", "A", "CID", "DE"], ["000000", "B", "MA-L", "US"]]
        b = [["123456", "A2", "CID", "DE"], ["0055DA0", "C", "MA-M", "JP"]]
        self.assertEqual(
            reg.compare(a, b),
            dict(
                added=[["0055DA0", "C"]],
                removed=[["000000", "B"]],
                changed=[["123456", "A2", "A"]],
            ),
        )

    def test_published_snapshot(self):
        v3 = reg.ROOT / "api/v3"
        if not (v3 / "index.json").exists():
            self.skipTest("Initial v2 migration")
        latest = json.loads((v3 / "index.json").read_bytes())
        for f, meta in latest["downloads"].items():
            self.assertEqual(reg.sha(reg.ROOT / "LISTS" / f), meta["sha256"])
        for field in ("catalog", "details", "previous"):
            meta = latest[field]
            self.assertEqual(reg.sha(reg.ROOT / meta["path"]), meta["sha256"])
        rows = reg.unpack(v3 / "catalog.json.gz")
        self.assertEqual(len({r[0] for r in rows}), latest["total"])
        self.assertEqual(sum(latest["registries"].values()), len(rows))
        files = json.loads((v3 / "pages.json").read_bytes())["pages"]
        for obj in files:
            p = v3 / obj["path"]
            self.assertLessEqual(p.stat().st_size, 49152)
            self.assertEqual(reg.sha(p), obj["sha256"])
