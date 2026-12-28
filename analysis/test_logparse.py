"""Run with python -m unittest discover -s analysis."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from logparse import parse_phase_log, read_dump_frame


HEADER = """ITEM: TIMESTEP
23
ITEM: NUMBER OF ATOMS
1
ITEM: BOX BOUNDS pp pp pp
-1 2 0
0 3 0
1 4 0
ITEM: ATOMS type id x y z extra
"""


class LogParseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "frame.dump"

    def test_single_row_and_trailing_frame(self):
        self.path.write_text("preamble\n" + HEADER + "7 1 2.3 -1 2e-1 9\n" + HEADER)
        values, cols, box = read_dump_frame(self.path)
        np.testing.assert_array_equal(values, [[7, 1, 2.3, -1, 0.2, 9]])
        self.assertEqual(cols["id"], 1)
        np.testing.assert_array_equal(box["lo"], [-1, 0, 1])
        np.testing.assert_array_equal(box["hi"], [2, 3, 4])

    def test_malformed_frames_are_rejected(self):
        for data in ("7 1 0 0 0", "7 1 0 0 0 bad", "7 1 0 0 0 9 # extra"):
            with self.subTest(data=data), self.assertRaises(RuntimeError):
                self.path.write_text(HEADER + data)
                read_dump_frame(self.path)
        self.path.write_text(HEADER.replace("\n1\n", "\n2\n") + "7 1 0 0 0 9\n")
        with self.assertRaisesRegex(RuntimeError, "Truncated"):
            read_dump_frame(self.path)

    def test_restart_and_skipped_lines(self):
        self.assertIsNone(parse_phase_log(self.path))
        self.path.write_text("Step x\n0 5\n1 6\nbad 4\nshort\n0 7\n")
        phase = parse_phase_log(self.path)
        np.testing.assert_array_equal(phase["Step"], [1, 0])
        np.testing.assert_array_equal(phase["x"], [6, 7])
