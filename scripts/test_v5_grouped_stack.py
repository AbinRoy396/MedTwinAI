"""Synthetic regressions for grouped stacking."""
import unittest
import numpy as np
from scripts.v5_grouped_stack import folds, logits, paired


class StackTests(unittest.TestCase):
    def test_malformed_probability(self):
        for q in (np.nan, np.inf, 1.2, -.2):
            with self.assertRaises(ValueError):
                logits(np.array([q]))
        self.assertTrue(np.isfinite(logits(np.array([0., 1.]))).all())

    def test_repeats_never_cross_folds(self):
        g = np.repeat(np.arange(40), 2)
        y = np.tile([0, 1], 40)
        seen = np.zeros(len(y))
        for a,b in folds(y, g, 4, 501):
            self.assertFalse(set(g[a]) & set(g[b]))
            seen[b] += 1
        self.assertTrue((seen == 1).all())

    def test_paired_signs_and_cutoffs(self):
        y = np.tile([0, 1], 4)
        g = np.repeat(np.arange(4), 2)
        p = np.tile([[.6, .4], [.6, .9]], (4, 1))
        cut = np.tile([.5, .95], (8, 1))
        result = paired(y, p, cut, g)
        self.assertEqual(result["specificity"]["ci95"].tolist(), [1., 1.])
        self.assertEqual(result["sensitivity"]["delta"], -1.)
        self.assertLess(result["brier"]["delta"], 0)
        self.assertEqual(result["auroc"]["delta"], .5)
