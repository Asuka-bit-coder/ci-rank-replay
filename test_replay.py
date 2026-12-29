import unittest
from fractions import Fraction as F

from replay import expected_hits, replay, scores, verify


class ReplayTests(unittest.TestCase):
    def test_tied_cutoff_is_order_invariant(self):
        rows = [(1, 1, 1), (1, 2, 0), (0, 1, 1)]
        self.assertEqual(expected_hits(rows, 2), F(2, 3))
        self.assertEqual(expected_hits(rows[::-1], 2), F(2, 3))

    def test_no_slots(self):
        self.assertEqual(expected_hits([(1, 1, 1)], 0), 0)

    def test_short_history_uses_only_available_weights(self):
        self.assertEqual(scores("x10"), (0, 1, F(1, 2), F(1, 2), F(2, 3), 1))
        self.assertEqual(scores("x01")[4], F(1, 3))

    def test_missing_is_distinct_from_all_pass(self):
        self.assertEqual(scores("x")[1:], (F(1, 2),) * 5)
        self.assertEqual(scores("x0000"), (0,) * 6)

    def test_invalid_history(self):
        for text in ("0101", "x012", "x00111"):
            with self.assertRaises(ValueError):
                scores(text)

    def test_replay_and_negative_controls(self):
        result = replay()
        verify(result)
        for (project, pct, policy, method), value in result.items():
            if project not in ("paintcontrol", "iofrol") or method == "Rand":
                self.assertEqual(value, result[project, pct, "frozen", method])
        self.assertEqual(result["iofrol", 50, "stored", "Rate4"][0], 1)
        self.assertEqual(result["iofrol", 50, "frozen", "Decay4"][0], 1)
