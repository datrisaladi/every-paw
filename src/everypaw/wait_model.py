"""Predict which pets are still waiting after 100 days, and test the prediction fairly."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from .pets import CATEGORICAL, NUMERIC, SAFE_NUMERIC

RULE, EVERY_DETAIL = "Age and photo rule", "Boosted trees, every detail"


class AgePhotoRule:
    """The simple rule to beat: a table of past long-wait rates by age group and photo count."""

    def _cells(self, X):
        age = np.digitize(X["age_months"], [4, 13, 37])
        photos = np.digitize(X["photos"], [1, 3, 6])
        return age * 4 + photos

    def fit(self, X, y):
        cells, y = self._cells(X), np.asarray(y, float)
        prior = y.mean()
        self.rates_ = np.array([(y[cells == c].sum() + 20 * prior) / ((cells == c).sum() + 20) for c in range(16)])
        return self

    def predict_proba(self, X):
        p = self.rates_[self._cells(X)]
        return np.column_stack([1 - p, p])


def _linear():
    columns = [
        ("num", StandardScaler(), SAFE_NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=50), CATEGORICAL),
    ]
    return make_pipeline(ColumnTransformer(columns), LogisticRegression(C=0.3, max_iter=2000))


def _trees(numeric: list[str], seed: int):
    ordinal = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan, max_categories=60)
    return make_pipeline(
        ColumnTransformer([("cat", ordinal, CATEGORICAL), ("num", "passthrough", numeric)]),
        HistGradientBoostingClassifier(
            learning_rate=0.04, max_iter=250, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=5.0,
            categorical_features=list(range(len(CATEGORICAL))), random_state=seed,
        ),
    )  # fmt: skip


def make_models(seed: int = 0) -> dict:
    """The rule to beat, two models that ignore details people can easily change, and one that uses everything."""
    return {
        RULE: AgePhotoRule(),
        "Logistic regression": _linear(),
        "Boosted trees": _trees(SAFE_NUMERIC, seed),
        EVERY_DETAIL: _trees(NUMERIC, seed),
    }


def rescuer_folds(y, rescuers, seed: int):
    """Split the pets five ways, with each rescuer in one test group and a similar share of long waits in each.

    We shuffle the rescuers ourselves. Older scikit-learn versions, such as 1.6.1 on Kaggle, have a bug in
    their own shuffle that makes the shares uneven. This way every version gives the same split.
    """
    names, number = np.unique(rescuers, return_inverse=True)
    order = np.arange(len(names))
    np.random.RandomState(seed).shuffle(order)
    place = np.argsort(order)  # where each rescuer ended up after the shuffle
    return StratifiedGroupKFold(5).split(np.zeros(len(y)), y, place[number])


def split_rescuers(y, rescuers, seed: int = 0):
    """Hold back about 20% of pets, making sure no rescuer appears on both sides."""
    return next(rescuer_folds(y, rescuers, seed))


def cross_validate(model_name: str, X, y, rescuers, seed: int = 1, X_test=None):
    """Predict every pet with a model that never saw that pet's rescuer.

    Returns the predictions and which of the five test groups each pet was in. `X_test` can hold altered
    details for the same pets, to see what happens if rescuers change their listings afterwards.
    """
    X_test = X if X_test is None else X_test
    out, group = np.empty(len(y)), np.empty(len(y), int)
    for k, (train, test) in enumerate(rescuer_folds(y, rescuers, seed)):
        model = make_models()[model_name].fit(X.iloc[train], y[train])
        out[test], group[test] = model.predict_proba(X_test.iloc[test])[:, 1], k
    return out, group


def score(y, p, speed) -> dict[str, float]:
    y, p = np.asarray(y), np.asarray(p)
    first = np.argsort(-p, kind="stable")[: max(1, len(p) // 4)]
    return {
        "auc": roc_auc_score(y, p),
        "average_precision": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
        "found_in_first_quarter": y[first].sum() / y.sum(),
        "rank_correlation": float(spearmanr(p, speed).statistic),
    }


def rescuer_interval(y, p, rescuers, metric=roc_auc_score, repeats: int = 500, seed: int = 0):
    """95% range from re-drawing whole rescuers, since one rescuer's pets are alike."""
    rng = np.random.default_rng(seed)
    y, p = np.asarray(y), np.asarray(p)
    groups = [np.flatnonzero(codes) for codes in _group_rows(rescuers)]
    values = []
    for _ in range(repeats):
        rows = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        if 0 < y[rows].sum() < len(rows):
            values.append(metric(y[rows], p[rows]))
    return tuple(np.quantile(values, [0.025, 0.975]))


def _group_rows(rescuers):
    codes = pd.factorize(np.asarray(rescuers))[0]
    return (codes == c for c in range(codes.max() + 1))


def calibration_table(y, p, bins: int = 5) -> pd.DataFrame:
    """Do pets given a 40% chance really wait long about 40% of the time?"""
    frame = pd.DataFrame({"y": np.asarray(y, float), "p": p})
    frame["bin"] = pd.qcut(frame["p"].rank(method="first"), bins, labels=False)
    return frame.groupby("bin").agg(pets=("y", "size"), predicted=("p", "mean"), actual=("y", "mean"))


def score_groups(y, p, groups: pd.Series, minimum: int = 100) -> pd.DataFrame:
    """Check the model works for each kind of pet, not only on average."""
    rows = []
    for name in pd.unique(groups):
        m = (groups == name).to_numpy()
        if m.sum() >= minimum and 0 < y[m].sum() < m.sum():
            rows.append((name, int(m.sum()), roc_auc_score(y[m], p[m]), p[m].mean(), y[m].mean()))
    return pd.DataFrame(rows, columns=["group", "pets", "auc", "predicted", "actual"])
