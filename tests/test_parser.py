import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cnc_toolpath.parser import parse_program, strip_comments


class TestParser(unittest.TestCase):
    def test_words_and_lowercase(self):
        blocks, diags = parse_program("g01 x10 y-2.5 f600\n")
        self.assertEqual(diags, [])
        self.assertEqual([(w.letter, w.value) for w in blocks[0].words],
                         [("G", 1.0), ("X", 10.0), ("Y", -2.5), ("F", 600.0)])

    def test_comments_stripped(self):
        self.assertEqual(strip_comments("G1 X10 (rough) Y5 ; done"), "G1 X10  Y5 ")
        blocks, _ = parse_program("%\n(comment only)\nG1 X1\n%\n")
        self.assertEqual(len(blocks), 1)

    def test_line_numbers_and_program_number(self):
        blocks, diags = parse_program("O1000\nN10 G0 X0\nN20 G1 X5 F100\n")
        self.assertEqual(diags, [])
        self.assertEqual([b.line_no for b in blocks], [1, 2, 3])

    def test_syntax_error_reported(self):
        _, diags = parse_program("G1 X10 @@@\n")
        self.assertTrue(any(d.code == "syntax" for d in diags))

    def test_decimal_forms(self):
        blocks, _ = parse_program("G1 X.5 Y5. Z+2\n")
        vals = {w.letter: w.value for w in blocks[0].words}
        self.assertEqual(vals, {"G": 1.0, "X": 0.5, "Y": 5.0, "Z": 2.0})


if __name__ == "__main__":
    unittest.main()
