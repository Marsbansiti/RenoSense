"""Run with python -m unittest discover -s tests -v."""

import json
import unittest
from statistics import median
from math import exp
from fastapi.testclient import TestClient
from api import app
from catalog import ROOT, LABELS, MARKETS, check, midpoint, features
from pricing import regression, unit_prices, money, SOURCES, RATES, DESIGN
from train import fit, summarize, validate


class DataTests(unittest.TestCase):
    def test_source_inventory(self):
        self.assertEqual((len(SOURCES), len(RATES), len(DESIGN)), (24, 143, 30))
        self.assertTrue(all(r["url"].startswith("https://") for r in SOURCES.values()))

    def test_disjoint_design(self):
        self.assertFalse({r["source_id"] for r in DESIGN} & {r["source_id"] for r in RATES})

    def test_derived_arithmetic(self):
        r = next(r for r in RATES if r["method"] == "sum")
        self.assertRaises(ValueError, check, dict(r, high_vnd_m2=r["high_vnd_m2"] + 1))

    def test_reversed_band(self):
        self.assertRaises(ValueError, check, {"low_vnd_m2": 20, "high_vnd_m2": 10})

    def test_local_coverage(self):
        for market in MARKETS:
            for task in LABELS:
                prices = unit_prices(market, task)
                self.assertGreaterEqual(len(set(prices["source_ids"])), 3)
                self.assertLessEqual(prices["observed_min"], prices["local_median"])
                self.assertGreaterEqual(prices["observed_max"], prices["local_median"])

    def test_export_parity(self):
        model = fit(RATES)
        for market in MARKETS:
            for task in LABELS:
                price = exp(model.predict([features(market, task)])[0])
                self.assertAlmostEqual(price, regression(market, task), places=4)

    def test_folds(self):
        rows = validate(RATES)
        self.assertEqual(len(rows), len(RATES))
        for p in rows:
            seen = [
                midpoint(r)
                for r in RATES
                if r["source_id"] != p["source"]
                and r["item"] == p["item"]
                and r["market"] == p["market"]
            ]
            self.assertEqual(median(seen), p["local_median"])
        saved = json.loads((ROOT / "reports/evaluation.json").read_text())
        self.assertEqual(summarize(rows)["overall"], saved["overall"])

    def test_rounding(self):
        self.assertEqual(money(100.5), 101)


class APITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.sample = json.loads((ROOT / "examples/estimate.json").read_text())

    def send(self, **kwargs):
        return self.client.post("/estimate", json={**self.sample, **kwargs})

    def test_health(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        self.assertEqual(self.client.get("/openapi.json").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 404)

    def test_discovery(self):
        self.assertEqual(len(self.client.get("/design").json()), 30)
        self.assertEqual(len(self.client.get("/sources").json()), 24)
        self.assertEqual(len(self.client.get("/catalog?market=HN").json()), 11)

    def test_sample_cost(self):
        body = self.send().json()
        self.assertEqual(body["selected_work_vnd"], 17925000)
        self.assertEqual(body["selected_plus_design_vnd"], dict(low=28725000, high=35925000))

    def test_method(self):
        body = self.send(method="ridge").json()
        self.assertEqual(body["selected_work_vnd"], 18131100)
        self.assertEqual(body["selected_work_vnd"], body["work_totals_vnd"]["ridge"])

    def test_market(self):
        self.assertEqual(self.send(market="HN").json()["selected_work_vnd"], 27150000)
        self.assertEqual(self.send(market="DN").status_code, 422)

    def test_fee_optional(self):
        body = self.send(design=None).json()
        self.assertEqual(body["selected_plus_design_vnd"]["high"], body["selected_work_vnd"])
        self.assertNotIn("VN24", body["sources"])

    def test_unknown_fee(self):
        self.assertEqual(
            self.send(design=dict(self.sample["design"], variant="invalid")).status_code, 422
        )

    def test_invalid_area(self):
        for value in [0, -1, "90", True, 10001, None]:
            self.assertEqual(
                self.send(work=[dict(item="drop_ceiling", area_m2=value)]).status_code, 422
            )

    def test_invalid_tasks(self):
        for work in [[], self.sample["work"] * 2, [dict(item="unsupported", area_m2=4)]]:
            self.assertEqual(self.send(work=work).status_code, 422)

    def test_forbid_extra(self):
        self.assertEqual(self.send(extra=1).status_code, 422)

    def test_totals(self):
        r = self.send(work=[dict(item="floor_tile_removal", area_m2=1.25)]).json()
        self.assertEqual(r["selected_work_vnd"], 50000)
        self.assertEqual(
            set(r["sources"]), set(r["items"][0]["unit_vnd_m2"]["source_ids"]) | {"VN24"}
        )


if __name__ == "__main__":
    unittest.main()
