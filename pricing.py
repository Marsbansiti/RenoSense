"""Calculate reproducible, itemized budgets. No network or sklearn at inference."""

import json
from math import exp
from statistics import median
from decimal import Decimal, ROUND_HALF_UP
from catalog import ROOT, load, midpoint, features, LABELS, MARKETS

SOURCES, RATES, DESIGN = load()
MODEL = json.loads((ROOT / "models/ridge.json").read_text(encoding="utf-8"))
METHODS = ("local_median", "ridge")


def money(number):
    return int(Decimal(str(number)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def regression(market, item):
    return exp(
        MODEL["intercept"] + sum(MODEL["weights"][key] for key in features(market, item))
    )


def unit_prices(market, item):
    if market not in MARKETS or item not in LABELS:
        raise ValueError("Unsupported market or work item")
    rows = [r for r in RATES if r["market"] == market and r["item"] == item]
    return dict(
        local_median=money(median(midpoint(r) for r in rows)),
        ridge=money(regression(market, item)),
        observed_min=min(r["low_vnd_m2"] for r in rows),
        observed_max=max(r["high_vnd_m2"] for r in rows),
        source_ids=[r["source_id"] for r in rows],
    )


def line(item, area, unit):
    return dict(
        item=item,
        area_m2=float(area),
        unit_vnd_m2=unit,
        totals_vnd={
            k: money(Decimal(str(area)) * unit[k])
            for k in (*METHODS, "observed_min", "observed_max")
        },
    )


def estimate(market, work, method="local_median", fee=None):
    if market not in MARKETS or method not in METHODS or not work:
        raise ValueError("Unsupported market, method or empty work list")
    items = []
    for item, area in work.items():
        if not 0 < area <= 10000:
            raise ValueError("Area outside supported range")
        items.append(line(item, area, unit_prices(market, item)))
    totals = {
        k: sum(i["totals_vnd"][k] for i in items)
        for k in (*METHODS, "observed_min", "observed_max")
    }
    ids = {i for r in items for i in r["unit_vnd_m2"]["source_ids"]}
    design = None
    if fee is not None:
        choice = next(
            (
                r
                for r in DESIGN
                if all(r[k] == fee[k] for k in ("source_id", "service", "variant"))
            ),
            None,
        )
        if choice is None:
            raise ValueError("Unknown design selection. Choose a row from GET /design")
        area = Decimal(str(fee["area_m2"]))
        if not 0 < area <= 10000:
            raise ValueError("Design area outside supported range")
        ids.add(choice["source_id"])
        design = dict(
            **choice,
            area_m2=float(area),
            low_vnd=money(area * choice["low_vnd_m2"]),
            high_vnd=money(area * choice["high_vnd_m2"])
        )
    result = dict(
        market=market,
        method=method,
        currency="VND",
        items=items,
        work_totals_vnd=totals,
        selected_work_vnd=totals[method],
        design=design,
        sources={i: SOURCES[i]["url"] for i in sorted(ids)},
    )
    result["selected_plus_design_vnd"] = {
        k: totals[method] + (design[k + "_vnd"] if design else 0) for k in ("low", "high")
    }
    result["notice"] = (
        "Published unit rates only. Observed endpoints are not confidence limits. Verify scope, tax, haulage and site conditions."
    )
    return result
