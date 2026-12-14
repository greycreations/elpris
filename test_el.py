import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import el


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        storage = patch.object(el, "storage", Path(temp.name))
        storage.start()
        self.addCleanup(storage.stop)
        el.initialize()

    def test_existing_volume(self):
        rows = [["SE3", 5000, 1, "Sala-Heby Energi", 130.5, 6525],
                ["SE3", 5000, 2, "=test", 120.5, 6025]]
        with el.db() as db:
            db.execute("insert into log values(?,?,?,null)",
                       ("2026-12-14", "14 dec", json.dumps(rows)))
        el.initialize()
        logged = next(el.history())[2]
        self.assertEqual(logged[0][6], "Förnybar")
        self.assertEqual(logged[1][6], "Ej verifierat")
        with el.db() as db:
            self.assertEqual(json.loads(db.execute("select offers from log").fetchone()[0]), rows)
        table = list(csv.reader(io.StringIO(el.export_csv().decode("utf-8-sig")), delimiter=";"))
        self.assertEqual(len(table), 3)
        self.assertEqual(table[1][6], "130,5")
        self.assertEqual(table[2][5], "'=test")

    def test_label_overrides_supplier_and_snapshot_is_stable(self):
        row = ["SE2", 2000, 1, "Sala-Heby Energi · Fossilfri el", 100, 2000]
        self.assertEqual(el.enrich(row)[6], "Fossilfri")
        snapshot = el.enrich(row)
        self.assertEqual(el.enrich(snapshot), snapshot)
        row[3] = "Miljö och Energi"
        self.assertEqual(el.enrich(row)[6], "Ej verifierat")

    def test_partial_source_rejected(self):
        with self.assertRaises(ValueError):
            el.parse("Priserna uppdaterades 14 dec<span>")


if __name__ == "__main__":
    unittest.main()
