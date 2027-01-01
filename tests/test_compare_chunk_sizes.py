"""Check actual replay roundtrips and the displayed comparison."""
import contextlib
import io
import logging
import unittest

from examples.compare_chunk_sizes import compare_case, main, MESSAGE, PROMPT


class CompareChunkSizesTest(unittest.TestCase):
    def setUp(self):
        previous = logging.root.manager.disable
        self.addCleanup(logging.disable, previous)
        logging.disable(logging.CRITICAL)

    def test_recorded_two_bit_case(self):
        carrier, recovered, dead_ends = compare_case(2)
        self.assertEqual(recovered, MESSAGE)
        self.assertTrue(carrier.startswith(PROMPT))
        self.assertEqual(len(carrier) - len(PROMPT), 250)
        self.assertEqual(dead_ends, 0)

    def test_recorded_three_bit_case(self):
        carrier, recovered, dead_ends = compare_case(3)
        self.assertEqual(recovered, MESSAGE)
        self.assertTrue(carrier.startswith(PROMPT))
        self.assertEqual(len(carrier) - len(PROMPT), 152)
        self.assertEqual(dead_ends, 1)

    def test_repeated_and_reversed_runs(self):
        two = compare_case(2)
        three = compare_case(3)
        self.assertEqual(compare_case(3), three)
        self.assertEqual(compare_case(2), two)

    def test_demo_output(self):
        result = io.StringIO()
        with contextlib.redirect_stdout(result):
            main()
        self.assertIn("Carrier suffix: 250 characters", result.getvalue())
        self.assertIn("Carrier suffix: 152 characters", result.getvalue())
        self.assertIn("Decoder dead ends encountered: 1", result.getvalue())
