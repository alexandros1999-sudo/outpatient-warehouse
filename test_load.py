import unittest
from warehouse import connect, example, load


class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.visit = ("V", "P", "A", "2025-04-02", "missed", 1)

    def test_reverse_order_and_replay(self):
        first, changes = example()
        load(self.db, changes)
        load(self.db, first)
        result = list(self.db.execute("SELECT * FROM monthly ORDER BY month,clinic"))
        for batch in (first, changes):
            load(self.db, batch)
        self.assertEqual(result, list(self.db.execute("SELECT * FROM monthly ORDER BY month,clinic")))
        self.assertEqual(self.db.execute("SELECT count(*),sum(version=2) FROM appointment").fetchone(), (6000,150))
        self.assertFalse(list(self.db.execute("PRAGMA foreign_key_check")))

    def test_cancelled_only(self):
        load(self.db, [self.visit, (*self.visit[:4], "cancelled", 2)])
        self.assertEqual(self.db.execute("SELECT eligible,missed_pct FROM monthly").fetchone(), (0,None))

    def test_conflicting_revision(self):
        load(self.db, [self.visit, (*self.visit[:4], "attended", 1)])
        self.assertEqual(self.db.execute("SELECT reason FROM rejected").fetchone()[0], "conflicting revision")

    def test_atomic_failure(self):
        with self.assertRaises(ValueError):
            load(self.db, [self.visit, ("short",)])
        self.assertEqual(self.db.execute("SELECT count(*) FROM appointment").fetchone()[0], 0)

    def test_invalid_date(self):
        load(self.db, [(*self.visit[:3], "2025-02-31", "missed", 1)])
        self.assertEqual(self.db.execute("SELECT count(*) FROM rejected").fetchone()[0], 1)
