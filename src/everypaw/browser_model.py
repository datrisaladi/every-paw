"""Turn the trained trees into plain JSON, so the website can run the model without a server."""

from __future__ import annotations

import numpy as np
import pandas as pd


def to_browser(model) -> dict:
    """Each tree is a list of nodes: [score] for an end point, or
    [feature, test, missing_goes_left, left, right]. The test is a number ("at or below goes left")
    or a list of category codes ("in the list goes left")."""
    columns, trees = model[0], model[-1]
    encoder = columns.named_transformers_["cat"]
    categorical, numeric = (list(part[2]) for part in columns.transformers_[:2])
    codes = {}
    for position, (name, values) in enumerate(zip(categorical, encoder.categories_)):
        rows = pd.DataFrame({c: np.repeat(encoder.categories_[i][:1], len(values)) for i, c in enumerate(categorical)})
        rows[name] = values
        rows = rows.assign(**{c: 0.0 for c in numeric})
        final = trees._preprocess_X(columns.transform(rows), reset=False)[:, position]
        codes[name] = {str(int(v)): int(c) for v, c in zip(values, final) if not np.isnan(c)}

    forest = []
    for (tree,) in trees._predictors:
        nodes = []
        for n in tree.nodes:
            if n["is_leaf"]:
                nodes.append([round(float(n["value"]), 6)])
                continue
            if n["is_categorical"]:
                bits = tree.raw_left_cat_bitsets[n["bitset_idx"]]
                test = [c for c in range(256) if int(bits[c // 32]) >> (c % 32) & 1]
            else:
                test = float(n["num_threshold"])
            nodes.append([int(n["feature_idx"]), test, int(n["missing_go_to_left"]), int(n["left"]), int(n["right"])])
        forest.append(nodes)
    return {"features": categorical + numeric, "codes": codes, "start": float(trees._baseline_prediction[0, 0]), "trees": forest}
