import concurrent.futures
import importlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inventory import Inventory, Invalid, Conflict


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "test.sqlite3"
        self.app = Inventory(self.path)

    def lot(self, **extra):
        data = dict(name="Rice", quantity="1000", unit="g", category="Grains", location="Pantry", date_type="none", date_value="", notes="")
        data.update(extra)
        return self.app.add_lot(data)

    def test_partial_quantity_conservation(self):
        lot = self.lot()
        self.app.move(lot["id"], dict(kind="consumed", quantity="300", reason="Cooking"))
        self.app.move(lot["id"], dict(kind="discarded", quantity="200", reason="Spoiled"))
        state = self.app.state()
        self.assertEqual(state["lots"][0]["remaining"], "500")
        self.assertEqual(state["stats"]["g"], dict(consumed="300", discarded="200", remaining="500", discard_share=40.0))
        self.assertEqual(len(state["movements"]), 2)

    def test_decimal_and_unit_boundaries(self):
        lot = self.lot(quantity="0.3")
        for _ in range(3):
            self.app.move(lot["id"], dict(kind="consumed", quantity="0.1", reason="Meal"))
        self.assertEqual(self.app.state()["lots"][0]["remaining"], "0")
        self.lot(name="Milk", unit="ml", quantity="100")
        self.lot(name="Egg", unit="item", quantity="2")
        self.assertEqual(set(self.app.state()["stats"]), {"g", "ml", "item"})

    def test_invalid_inputs(self):
        for value in ("NaN", "Infinity", "-1", "0", "0.0001", True, None, "1000001", "1e100", "1e-999999"):
            with self.subTest(value=value), self.assertRaises(Invalid):
                self.lot(quantity=value)
        for fields in (dict(unit="kg"), dict(name=" "), dict(name="x" * 81), dict(unit="item", quantity="1.2"), dict(date_type="none", date_value="2026-01-01"), dict(date_type="use_by", date_value="2026-02-30"), dict(date_type="unknown"), dict(category="fake"), dict(notes="x" * 501), dict(arbitrary="field")):
            with self.subTest(fields=fields), self.assertRaises(Invalid):
                self.lot(**fields)

    def test_overdraw_is_atomic_and_concurrent(self):
        lot = self.lot(quantity="10")
        def consume(_):
            try:
                self.app.move(lot["id"], dict(kind="consumed", quantity="7", reason="Meal"))
                return True
            except Conflict:
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(consume, range(2))), [False, True])
        state = self.app.state()
        self.assertEqual(state["lots"][0]["remaining"], "3")
        self.assertEqual(len(state["movements"]), 1)

    def test_metadata_version_conflict(self):
        lot = self.lot()
        self.app.edit_lot(lot["id"], dict(version=lot["version"], name="Brown rice"))
        with self.assertRaises(Conflict):
            self.app.edit_lot(lot["id"], dict(version=lot["version"], name="Stale edit"))
        with self.assertRaises(Invalid):
            self.app.edit_lot(lot["id"], dict(version=2, quantity="200"))

    def test_dates(self):
        past = (date.today() - timedelta(days=1)).isoformat()
        today = date.today().isoformat()
        unsafe = self.lot(name="Past use-by", date_type="use_by", date_value=past)
        due = self.lot(name="Today", date_type="use_by", date_value=today)
        quality = self.lot(name="Quality", date_type="best_before", date_value=past)
        state = self.app.state()
        self.assertNotIn(unsafe["id"], state["use_next_ids"])
        self.assertIn(due["id"], state["use_next_ids"])
        self.assertIn(quality["id"], state["use_next_ids"])
        self.assertEqual(state["past_use_by_ids"], [unsafe["id"]])

    def test_shopping_crud(self):
        row = self.app.add_shopping(dict(name="Oats", note="500 g"))
        self.app.edit_shopping(row["id"], dict(done=True))
        self.assertTrue(self.app.state()["shopping"][0]["done"])
        self.app.edit_shopping(row["id"], dict(done=False))
        self.app.delete_shopping(row["id"])
        self.assertEqual(self.app.state()["shopping"], [])
        with self.assertRaises(Invalid):
            self.app.add_shopping(dict(name="", note=""))

    def test_backup_roundtrip_and_restart(self):
        lot = self.lot()
        self.app.move(lot["id"], dict(kind="discarded", quantity="100", reason="Spoiled"))
        self.app.add_shopping(dict(name="Lentils", note=""))
        backup = self.app.backup()
        restored = Inventory(Path(self.tmp.name) / "other.sqlite3")
        restored.restore(json.loads(json.dumps(backup)))
        self.assertEqual(restored.backup()["lots"], backup["lots"])
        self.assertEqual(restored.backup()["movements"], backup["movements"])
        self.assertEqual(restored.backup()["shopping"], backup["shopping"])
        self.assertEqual(Inventory(self.path).state()["lots"][0]["remaining"], "900")

    def test_bad_restore_preserves_current_data(self):
        self.lot()
        original = self.app.backup()
        for mutate in (lambda b: b.update(schema_version=999), lambda b: b["lots"][0].update(remaining=0), lambda b: b["lots"].append(dict(b["lots"][0])), lambda b: b["lots"][0].update(unit="kg"), lambda b: b["lots"][0].update(created_at="yesterday"), lambda b: b.update(shopping=[{"id": True}])):
            data = json.loads(json.dumps(original))
            mutate(data)
            with self.subTest(mutate=mutate), self.assertRaises(Invalid):
                self.app.restore(data)
            self.assertEqual(self.app.backup()["lots"], original["lots"])

    def test_csv_formula_escaped_and_history_preserved(self):
        lot = self.lot(name="=HYPERLINK(1)")
        self.app.move(lot["id"], dict(kind="consumed", quantity="1000", reason="Meal"))
        self.assertIn("'=HYPERLINK(1)", self.app.csv())
        self.assertEqual(self.app.state()["lots"][0]["remaining"], "0")
        self.assertEqual(self.app.state()["stats"]["g"]["discard_share"], 0)

    def test_demo_does_not_reseed_or_mix(self):
        self.assertTrue(self.app.seed_demo())
        count = len(self.app.state()["lots"])
        self.assertFalse(self.app.seed_demo())
        self.assertEqual(len(self.app.state()["lots"]), count)

    def test_capacity_keeps_own_backups_restorable(self):
        self.lot(notes="字" * 500)
        original = self.app.backup()
        with patch("inventory.MAX_BACKUP_BYTES", 5000):
            with self.assertRaises(Invalid):
                self.lot(notes="字" * 500)
        self.assertEqual(self.app.backup()["lots"], original["lots"])
        with patch.dict("inventory.MAX_COUNTS", {"lots": 1}):
            with self.assertRaises(Invalid):
                self.lot()
        restored = Inventory(Path(self.tmp.name) / "restorable.sqlite3")
        restored.restore(self.app.backup())
        self.assertEqual(restored.backup()["lots"], original["lots"])


if __name__ == "__main__":
    unittest.main()
