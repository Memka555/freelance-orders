import csv
import tempfile
import unittest
from pathlib import Path

from compare_csv import changes, compare, load

ROOT = Path(__file__).parent


class StockTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "stock.csv"

    def test_examples(self):
        result = compare(ROOT / "before.csv", ROOT / "after.csv", self.path)
        self.assertEqual(result.total(), 4)
        with self.path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream, delimiter=";"))
        self.assertEqual(
            rows[1:],
            [
                ["A-01", "12", "9", "-3", "Изменён"],
                ["C-03", "4", "8", "4", "Изменён"],
                ["D-04", "1", "", "-1", "Отсутствует"],
                ["E-05", "", "2", "2", "Добавлен"],
            ],
        )

    def test_missing_is_different_from_zero(self):
        self.assertEqual(
            list(changes({"A": 0}, {"B": 0})),
            [("A", 0, None, 0, "Отсутствует"), ("B", None, 0, 0, "Добавлен")],
        )

    def test_invalid_input(self):
        for row in ["A,2\nA,3", ",4", "A,", "A,-1", "A,1.5", "=5,2", "A,2,3"]:
            with self.subTest(row=row):
                self.path.write_text("sku,qty\n" + row, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load(self.path)

    def test_text_sku_and_reordered_columns(self):
        self.path.write_text('qty;sku\n3;001\n4;"Сок;яблоко"', encoding="utf-8-sig")
        self.assertEqual(load(self.path), {"001": 3, "Сок;яблоко": 4})

    def test_no_overwrite(self):
        self.path.write_bytes(b"sku,qty\nZ,2")
        with self.assertRaises(FileExistsError):
            compare(self.path, self.path, self.path)
        self.assertEqual(self.path.read_bytes(), b"sku,qty\nZ,2")


if __name__ == "__main__":
    unittest.main()
