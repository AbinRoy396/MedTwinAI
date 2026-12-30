"""Synthetic split and explanation regressions."""
import unittest

import numpy as np
import pandas as pd

from scripts.v5_site_transfer import shapley, split


class Linear:
    feature_names_in_ = ["x", "z"]
    classes_ = [0, 1]

    @staticmethod
    def predict_proba(frame):
        p = (frame.x + 2 * frame.z) / 3
        return np.column_stack([1-p, p])


class TransferTests(unittest.TestCase):
    def test_joint_shapley(self):
        frame = pd.DataFrame(dict(x=[0., 1.], z=[1., 0.]))
        phi, error = shapley(Linear(), frame, frame)
        np.testing.assert_allclose(phi, [[-1/6, 1/3], [1/6, -1/3]])
        self.assertLess(error, 1e-12)

    def test_reject_contract_drift(self):
        frame = pd.DataFrame(dict(x=[0.], z=[1.]))
        with self.assertRaises(ValueError):
            shapley(Linear(), frame, frame[["z", "x"]])
        with self.assertRaises(ValueError):
            shapley(Linear(), frame, frame * np.nan)

    def test_cross_site_collision(self):
        site = np.array(["a", "b", "b"])
        groups = np.array([2, 2, 1])
        train, test = split(site, groups, "a")
        self.assertEqual(train.tolist(), [False, False, True])
        self.assertEqual(test.tolist(), [True, False, False])
        with self.assertRaises(ValueError):
            split(site, groups, "b")
