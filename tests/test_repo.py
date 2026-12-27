import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD_MARK = "ig" + "nius"


class TestSilentDome(unittest.TestCase):
    def test_scripts_parse_and_clean(self):
        py_files = list((ROOT / "source").glob("*.py"))
        self.assertEqual(len(py_files), 12)
        for p in py_files:
            txt = p.read_text(encoding="utf-8")
            ast.parse(txt, filename=str(p))
            self.assertNotIn(OLD_MARK, txt.lower())

    def test_drawings_and_renders(self):
        self.assertGreaterEqual(len(list((ROOT / "drawings").glob("*.dxf"))), 2)
        self.assertGreaterEqual(len(list((ROOT / "renders").glob("*"))), 4)


if __name__ == "__main__":
    unittest.main()
