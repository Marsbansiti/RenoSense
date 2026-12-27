"""Read and audit public Vietnamese price facts. All money is in whole VND."""

from pathlib import Path
from collections import Counter
import csv

ROOT = Path(__file__).resolve().parent
MARKETS = ("HN", "HCM")
LABELS = {
    "floor_tile_removal": ("Remove floor tiles", "Đục gạch nền"),
    "wall_tile_removal": ("Remove wall tiles", "Đục gạch ốp tường"),
    "ceiling_removal": ("Remove gypsum ceiling", "Tháo trần thạch cao"),
    "thin_wall_removal": ("Remove thin brick wall", "Phá tường gạch mỏng"),
    "thick_wall_removal": ("Remove thick brick wall", "Phá tường gạch dày"),
    "thin_wall_build": ("Build thin brick wall", "Xây tường gạch mỏng"),
    "thick_wall_build": ("Build thick brick wall", "Xây tường gạch dày"),
    "interior_plaster": ("Plaster interior wall", "Trát tường trong nhà"),
    "exterior_plaster": ("Plaster exterior wall", "Trát tường ngoài nhà"),
    "drop_ceiling": ("Install suspended ceiling", "Thi công trần thả"),
    "gypsum_partition": (
        "Install two-sided gypsum partition",
        "Thi công vách thạch cao hai mặt",
    ),
}


def read(name):
    with (ROOT / "data" / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def parse_band(s):
    vals = [int(n) for n in s.split("-")]
    if len(vals) not in (1, 2) or not 0 < vals[0] <= vals[-1]:
        raise ValueError("Invalid component")
    return vals[0], vals[-1]


def check(row):
    low, high = int(row["low_vnd_m2"]), int(row["high_vnd_m2"])
    if not 0 < low <= high:
        raise ValueError("Invalid unit rate")
    if row.get("method") in ("sum", "total"):
        a, b = map(parse_band, row["components_vnd_m2"].split("+"))
        if (a[0] + b[0], a[1] + b[1]) != (low, high):
            raise ValueError("Component mismatch")
    return dict(row, low_vnd_m2=low, high_vnd_m2=high)


def load():
    sources = read("sources")
    by_id = {s["id"]: s for s in sources}
    if len(sources) != len(by_id) or len({s["domain"] for s in sources}) != len(sources):
        raise ValueError("Duplicate source")
    rates = []
    for r in read("rates"):
        source = by_id[r["source_id"]]
        if (
            r["item"] not in LABELS
            or source["market"] not in MARKETS
            or r["method"] not in ("sum", "total", "listed")
        ):
            raise ValueError("Unknown item, market or basis")
        rates.append(dict(check(r), market=source["market"]))
    if len({(r["source_id"], r["item"]) for r in rates}) != len(rates):
        raise ValueError("Duplicate source and task")
    count = Counter((r["market"], r["item"]) for r in rates)
    if any(count[m, t] < 3 for m in MARKETS for t in LABELS):
        raise ValueError("Need at least three sources per cell")
    design = []
    for row in read("design"):
        if by_id[row["source_id"]]["market"] != "design" or row["service"] not in (
            "architecture",
            "interior",
        ):
            raise ValueError("Design scope mismatch")
        design.append(check(row))
    if len(set((r["source_id"], r["service"], r["variant"]) for r in design)) != len(design):
        raise ValueError("Duplicate fee")
    return by_id, rates, design


def midpoint(row):
    return (row["low_vnd_m2"] + row["high_vnd_m2"]) / 2


def features(market, item):
    return {"market=" + market: 1, "task=" + item: 1, "pair=" + market + "/" + item: 1}


if __name__ == "__main__":
    sources, rates, design = load()
    print(len(sources), "sources,", len(rates), "work rates,", len(design), "design fees")
