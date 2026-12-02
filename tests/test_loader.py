"""Checks that the loader keeps the test half sealed (issue #4, acceptance criterion 3).

The real labeled set is only ever loaded in dev mode here. The final-mode
behavior is checked against a small made-up CSV, so these tests never load a
real test row.
"""

import csv
import tempfile
import unittest
from pathlib import Path

from classify import load_items

FIELDS = ["id", "text", "split"]


def write_csv(rows):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    f.close()
    return Path(f.name)


class RealLabeledSet(unittest.TestCase):
    def test_default_loads_only_the_210_dev_rows(self):
        items = load_items()
        self.assertEqual(len(items), 210)
        self.assertTrue(all(row["split"] == "dev" for row in items))


class MadeUpCsv(unittest.TestCase):
    def setUp(self):
        self.path = write_csv([
            {"id": "A", "text": "line one\nline two", "split": "dev"},
            {"id": "B", "text": "sealed", "split": "test"},
            {"id": "C", "text": "more", "split": "dev"},
        ])

    def tearDown(self):
        self.path.unlink()

    def test_default_drops_test_rows(self):
        self.assertEqual([r["id"] for r in load_items(path=self.path)], ["A", "C"])

    def test_final_loads_test_rows_only(self):
        self.assertEqual([r["id"] for r in load_items(final=True, path=self.path)], ["B"])

    def test_multiline_text_survives(self):
        self.assertEqual(load_items(path=self.path)[0]["text"], "line one\nline two")

    def test_unknown_split_value_raises(self):
        bad = write_csv([{"id": "A", "text": "x", "split": "Dev "}])
        try:
            with self.assertRaises(ValueError):
                load_items(path=bad)
        finally:
            bad.unlink()

    def test_no_wanted_rows_raises(self):
        only_test = write_csv([{"id": "A", "text": "x", "split": "test"}])
        try:
            with self.assertRaises(ValueError):
                load_items(path=only_test)
        finally:
            only_test.unlink()


if __name__ == "__main__":
    unittest.main()
