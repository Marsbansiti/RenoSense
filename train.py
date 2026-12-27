"""Train a regularized model of log unit rates. Evaluate on unseen publishers."""

import json
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from catalog import ROOT, MARKETS, LABELS, load, features, midpoint

ALPHA = 0.12


def fit(rows):
    x = [features(r["market"], r["item"]) for r in rows]
    y = np.log([midpoint(r) for r in rows])
    return make_pipeline(DictVectorizer(sparse=False), Ridge(alpha=ALPHA)).fit(x, y)


def metrics(truth, predicted):
    err = np.abs(np.array(truth) - np.array(predicted))
    return dict(
        mae_vnd_m2=round(float(err.mean())),
        median_ape_pct=round(float(np.median(err / truth) * 100), 2),
        wape_pct=round(float(100 * err.sum() / np.sum(truth)), 2),
    )


def validate(rates):
    folds = []
    for train, test in LeaveOneGroupOut().split(rates, groups=[r["source_id"] for r in rates]):
        seen = [rates[i] for i in train]
        model = fit(seen)
        for i in test:
            row = rates[i]
            city, item = row["market"], row["item"]
            same = [r for r in seen if r["item"] == item]
            local = [midpoint(r) for r in same if r["market"] == city]
            pred = float(np.exp(model.predict([features(city, item)])[0]))
            folds.append(
                dict(
                    source=row["source_id"],
                    market=city,
                    item=item,
                    actual=midpoint(row),
                    ridge=round(pred, 2),
                    local_median=float(np.median(local)),
                    national_task_median=float(np.median([midpoint(r) for r in same])),
                )
            )
    return folds


def summarize(folds):
    def subset(rows):
        return {
            k: metrics([r["actual"] for r in rows], [r[k] for r in rows])
            for k in ["ridge", "local_median", "national_task_median"]
        }

    return dict(
        rows=len(folds),
        sources=len(set(r["source"] for r in folds)),
        overall=subset(folds),
        by_market={m: subset([r for r in folds if r["market"] == m]) for m in MARKETS},
    )


def export(rates):
    model = fit(rates)
    vector, reg = model.steps[0][1], model.steps[1][1]
    weights = dict(zip(vector.get_feature_names_out().tolist(), reg.coef_.tolist()))
    return dict(
        alpha=ALPHA,
        intercept=float(reg.intercept_),
        weights=weights,
        training_rows=len(rates),
        unit="VND/m2",
    )


def main():
    _, rates, _ = load()
    folds = validate(rates)
    summary = summarize(folds)
    for dest, data in [
        ("models/ridge.json", export(rates)),
        ("reports/evaluation.json", dict(summary, fold_predictions=folds)),
    ]:
        path = ROOT / dest
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
