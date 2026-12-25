import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from everypaw.pets import CATEGORICAL, NUMERIC, check_listings, fake_listings, make_features
from everypaw.wait_model import (
    calibration_table, cross_validate, make_models, rescuer_interval, score, score_groups, split_rescuers,
)  # fmt: skip


class Listings(unittest.TestCase):
    def setUp(self):
        self.listings = fake_listings(400)

    def test_features_leave_out_the_answer_and_the_ids(self):
        X = make_features(self.listings)
        self.assertEqual(set(X.columns), set(NUMERIC + CATEGORICAL))
        changed = self.listings.assign(AdoptionSpeed=0, RescuerID="x", PetID=range(400))
        self.assertTrue(X.equals(make_features(changed)))

    def test_missing_name_and_description(self):
        X = make_features(self.listings.assign(Name=None, Description=None))
        self.assertEqual(X["has_name"].sum(), 0)
        self.assertEqual(X["description_words"].sum(), 0)

    def test_bad_files_are_refused(self):
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            check_listings(self.listings.drop(columns="Age"))
        with self.assertRaisesRegex(ValueError, "more than once"):
            check_listings(self.listings.assign(PetID="same"))


class WaitModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = fake_listings(1200)
        cls.X, cls.speed = make_features(d), d["AdoptionSpeed"].to_numpy()
        cls.y, cls.rescuers = (cls.speed == 4).astype(int), d["RescuerID"].to_numpy()

    def test_no_rescuer_is_on_both_sides(self):
        train, test = split_rescuers(self.y, self.rescuers)
        self.assertFalse(set(self.rescuers[train]) & set(self.rescuers[test]))
        self.assertEqual(len(train) + len(test), len(self.y))

    def test_every_model_finds_a_real_pattern(self):
        for name in make_models():
            p, _ = cross_validate(name, self.X, self.y, self.rescuers)
            self.assertTrue(((p >= 0) & (p <= 1)).all())
            self.assertGreater(score(self.y, p, self.speed)["auc"], 0.60, name)  # chance is 0.5

    def test_no_model_finds_a_pattern_in_shuffled_answers(self):
        """If this fails, the answer is leaking into the features or the split."""
        shuffled = np.random.default_rng(1).permutation(self.y)
        for name in make_models():
            p, _ = cross_validate(name, self.X, shuffled, self.rescuers)
            self.assertAlmostEqual(score(shuffled, p, self.speed)["auc"], 0.5, delta=0.08, msg=name)

    def test_easy_to_change_details_cannot_move_the_chosen_model(self):
        model = make_models()["Boosted trees"].fit(self.X, self.y)
        faked = self.X.assign(photos=0, videos=0, fee=999, description_words=0, has_name=0)
        np.testing.assert_array_equal(model.predict_proba(self.X), model.predict_proba(faked))

    def test_unseen_breed_does_not_crash(self):
        for name, model in make_models().items():
            model.fit(self.X, self.y)
            p = model.predict_proba(self.X.head(3).assign(breed=9999, state=1))[:, 1]
            self.assertTrue(np.isfinite(p).all(), name)

    def test_reports(self):
        p = np.clip(self.y * 0.5 + 0.2, 0, 1)
        low, high = rescuer_interval(self.y, p, self.rescuers, repeats=30)
        self.assertLessEqual(low, high)
        self.assertEqual(calibration_table(self.y, p)["pets"].sum(), len(self.y))
        self.assertEqual(len(score_groups(self.y, p, self.X["type"])), 2)


if __name__ == "__main__":
    unittest.main()
