import csv, json
from unittest import TestCase
from scripts import registry as reg, atlas


class AtlasTests(TestCase):
    def test_status_precedence(self):
        h = {
            "123456": [
                ["2001-01-01", "add", "Old Co"],
                ["2002-01-01", "delete", "Old Co"],
            ]
        }
        self.assertEqual(
            list(atlas.retired(h, {})), [("123456", "Old Co", "2002-01-01")]
        )
        self.assertFalse(list(atlas.retired(h, {"123456": 1})))
        h["123456"].append(["2004-02-01", "add", "New Co"])
        self.assertFalse(list(atlas.retired(h, {})))

    def test_directory(self):
        d = atlas.Directory()
        self.assertEqual(
            d.lookup("Nintendo Co.,Ltd")[0], d.lookup("Nintendo Co., Ltd.")[0]
        )
        self.assertEqual(
            d.lookup("Espressif Systems (Singapore) Pte. Ltd")[0], "Espressif"
        )
        self.assertEqual(d.profile("Espressif")[0], "Semiconductors")
        self.assertEqual(d.profile("Example Engineering")[2], "unknown")
        self.assertEqual(d.profile("Private")[2], "unknown")

    def test_full_coverage(self):
        file = reg.ROOT / "api/v4/index.json"
        if not file.exists():
            self.skipTest("First upgrade from v3")
        manifest = json.loads(file.read_bytes())
        v3 = reg.unpack(reg.ROOT / "api/v3/catalog.json.gz")
        full = reg.unpack(file.parent / "catalog.json.gz")
        self.assertEqual([r[:8] for r in full if r[9] != "deregistered"], v3)
        self.assertEqual(len(full), len({r[0] for r in full}))
        self.assertEqual(len(full), manifest["total"])
        self.assertEqual(manifest["total"], sum(manifest["atlas"]["statuses"].values()))
        self.assertEqual(
            sum(bool(r[14]) for r in full), manifest["atlas"]["classified"]
        )
        self.assertTrue(all(len(r) == len(manifest["fields"]) for r in full))
        retired = {r[0]: r[10] for r in full if r[9] == "deregistered"}
        expected = {
            k: d
            for k, _, d in atlas.retired(
                reg.read_history(reg.ROOT / "sources/mac_tracker_history.json"),
                {r[0] for r in v3},
            )
        }
        self.assertEqual(retired, expected)
        self.assertTrue(all(r[9] == "deregistered" or not r[10] for r in full))
        for key in ("catalog", "previous", "details"):
            meta = manifest[key]
            self.assertEqual(reg.sha(reg.ROOT / meta["path"]), meta["sha256"])
        self.assertEqual(len(reg.unpack(file.parent / "details.json.gz")), len(full))
        self.assertFalse(set(retired) & {r[0] for r in v3})
