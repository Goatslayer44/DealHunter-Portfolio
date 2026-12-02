"""Unit tests for the Kalshi pattern paper bot. Run: python3 -m unittest -v"""
import math
import unittest

from kalshi_pattern_bot import (
    apply_day_filter, ask_price, combine_signals, contracts_for_stake,
    day_trend_dir, implied_prob_up, kalshi_fee, rule_signals, window_dir,
)


class TestFeeFormula(unittest.TestCase):
    def test_fee_at_fifty_cents(self):
        # 0.07 * 10 * 0.5 * 0.5 = 0.175 -> rounds UP to $0.18
        self.assertEqual(kalshi_fee(10, 0.50), 0.18)

    def test_fee_single_contract(self):
        # 0.07 * 1 * 0.5 * 0.5 = 0.0175 -> $0.02
        self.assertEqual(kalshi_fee(1, 0.50), 0.02)

    def test_fee_rounds_up_not_to_nearest(self):
        # 0.07 * 3 * 0.30 * 0.70 = 0.0441 -> $0.05 (up, not $0.04)
        self.assertEqual(kalshi_fee(3, 0.30), 0.05)

    def test_fee_shrinks_near_extremes(self):
        # P near 0 or 1 -> P(1-P) small -> small fee
        self.assertLess(kalshi_fee(10, 0.95), kalshi_fee(10, 0.50))
        self.assertLess(kalshi_fee(10, 0.05), kalshi_fee(10, 0.50))

    def test_fee_exact_cent_stays(self):
        # 0.07 * 100 * 0.5 * 0.5 = 1.75 exactly -> $1.75, no phantom cent
        self.assertEqual(kalshi_fee(100, 0.50), 1.75)


class TestPricing(unittest.TestCase):
    def test_ask_is_implied_plus_half_spread(self):
        self.assertAlmostEqual(ask_price(0.50), 0.51)

    def test_ask_capped(self):
        # 0.99 + 1c half-spread would exceed the cap -> clipped to 0.99
        self.assertEqual(ask_price(0.99), 0.99)
        self.assertAlmostEqual(ask_price(0.95), 0.96)

    def test_contracts_for_stake(self):
        self.assertEqual(contracts_for_stake(0.50), 20)
        self.assertEqual(contracts_for_stake(0.99), 10)
        self.assertEqual(contracts_for_stake(0.06), 166)

    def test_implied_prob_bounds(self):
        # Strong uptrend with real variance in the trailing windows
        # (constant returns would make sigma 0) -> high but capped.
        rets = [0.0] * 200
        for k in range(100, 200):
            rets[k] = 0.012 if k % 2 == 0 else 0.004
        p = implied_prob_up(rets, 199)
        self.assertLessEqual(p, 0.95)
        self.assertGreater(p, 0.5)
        # Flat market -> sigma 0 guard -> 0.5
        self.assertEqual(implied_prob_up([0.0] * 200, 199), 0.5)


class TestRules(unittest.TestCase):
    def test_window_dir(self):
        self.assertEqual(window_dir((0, 100.0, 101.0)), 1)
        self.assertEqual(window_dir((0, 100.0, 99.0)), -1)
        self.assertEqual(window_dir((0, 100.0, 100.0)), 0)

    def test_rule1_continuation(self):
        dirs = [1, -1, 1, 1]
        r1, _r2 = rule_signals(dirs)
        # window 1 down -> bet DOWN on window 2
        self.assertEqual(r1[2], ("rule1_continuation", -1))
        self.assertNotIn(3, r1)

    def test_rule2_turn_needs_two_downs(self):
        dirs = [1, -1, -1, 1]
        _r1, r2 = rule_signals(dirs)
        # windows 1,2 down -> bet UP on window 3
        self.assertEqual(r2[3], ("rule2_turn", 1))
        # a single down window must NOT fire rule 2
        dirs2 = [1, -1, 1, 1]
        _a, r2b = rule_signals(dirs2)
        self.assertEqual(r2b, {})

    def test_combine_rule2_wins_ties(self):
        dirs = [1, -1, -1, 1]
        r1, r2 = rule_signals(dirs)
        combined = combine_signals(r1, r2)
        # window 3: rule 1 says down, rule 2 says up -> rule 2 wins
        self.assertEqual(combined[3], 1)


class TestDayFilter(unittest.TestCase):
    def _candles(self):
        # One UTC day, 15-min windows from 00:00. Price rises all day.
        base = 1700006400  # a UTC midnight
        out = []
        price = 100.0
        for k in range(8):
            out.append((base + k * 900, price, price + 1.0))
            price += 1.0
        return out

    def test_day_trend_up(self):
        candles = self._candles()
        self.assertEqual(day_trend_dir(candles, 4), 1)
        # First window of the day has no trend yet.
        self.assertEqual(day_trend_dir(candles, 0), 0)

    def test_filter_keeps_only_aligned(self):
        candles = self._candles()
        signals = {4: 1, 5: -1}  # up bet aligned, down bet not
        kept = apply_day_filter(signals, candles)
        self.assertEqual(kept, {4: 1})


if __name__ == "__main__":
    unittest.main()
