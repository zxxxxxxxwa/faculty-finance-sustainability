"""Read either the archived results or the regenerated CSVs."""

import csv
from functools import lru_cache
from paths import RESULTS, BUILD


@lru_cache
def read(folder, name):
    with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Results:
    def __init__(self, fresh=False):
        self.folder = BUILD if fresh else RESULTS
        self.rows = read(self.folder, "estimates")
        (self.summary,) = read(self.folder, "summary")
        self.holm = {(r["id"], r["test"]): r["holm"] for r in read(self.folder, "holm")}
        self.districts = read(self.folder, "metrics")

    def select(self, key, setting="main", parameter="difference", weight=None):
        subset = [
            r
            for r in self.rows
            if r["id"] == key
            and r["setting"] == setting
            and r["parameter"] == parameter
            and (weight is None or r["weight"] == str(weight))
        ]
        if not subset:
            raise KeyError((key, setting, parameter, weight))
        return subset

    def get(self, *args, **kwargs):
        rows = self.select(*args, **kwargs)
        if rows[0]["setting"] == "delete1":
            return max(rows, key=lambda r: float(r["p_tost"]))
        (row,) = rows
        return row
