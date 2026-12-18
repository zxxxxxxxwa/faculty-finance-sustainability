"""Compare recomputation to the archive, optionally compare formatted cells to supplied TeX."""

import argparse
import csv
import math
import re
from pathlib import Path
from paths import BUILD, DATA, RESULTS
from records import Results


def compare(name, key, expected=RESULTS, actual=BUILD, matched=False):
    def load(folder):
        with (folder / (name + ".csv")).open() as f:
            rows = list(csv.DictReader(f))
        if matched:
            rows = [r for r in rows if r["id"] != "O"]
        index = {tuple(r[k] for k in key.split()): r for r in rows}
        assert len(index) == len(rows) > 0, name
        return index

    ref, calc = load(expected), load(actual)
    assert ref.keys() == calc.keys(), (name, ref.keys() ^ calc.keys())
    for i, r in ref.items():
        assert r.keys() == calc[i].keys()
        for field, x in r.items():
            y = calc[i][field]
            if x == y:
                continue
            if (
                field in ("code", "omit", "district", "setting", "id", "parameter")
                or not x
                or not y
            ):
                raise AssertionError((name, i, field, x, y))
            if field in ("p", "p_one", "p_tost", "p_R", "holm"):
                tol, rtol = 1e-25, 1e-7
            elif field in ("estimate_delta", "max_abs_error"):
                tol, rtol = 2e-10, 0
            else:
                tol, rtol = 2e-10, 1e-10
            assert math.isclose(float(x), float(y), abs_tol=tol, rel_tol=rtol), (
                name,
                i,
                field,
                x,
                y,
            )
    print(name, len(ref), "rows checked")


def check_tex(paper):
    def normalize(v):
        v = (
            v.strip()
            .replace("$", "")
            .replace("\\(", "")
            .replace("\\)", "")
            .replace("\\,", " ")
        )
        return re.sub(
            r"\\times10\^\{(-\d+)\}", lambda m: "e" + format(int(m[1]), "03d"), v
        )

    n = 0
    for name, count in [("main", 1), ("supplementary_material", 7)]:
        tabs = (
            (paper / (name + ".tex"))
            .read_text(encoding="utf8")
            .split("\\begin{tabular}")[1:]
        )
        assert len(tabs) == count
        for i, tab in enumerate(tabs, 1):
            code = ("S" if name != "main" else "") + str(i)
            rows = [
                line.split("&")
                for line in tab.split("\\midrule")[1]
                .split("\\bottomrule")[0]
                .splitlines()
                if " & " in line
            ]
            with (BUILD / "tables" / (code + ".csv")).open() as f:
                out = list(csv.reader(f))[1:]
            for row, gen in zip(rows, out, strict=True):
                row[-1] = row[-1].strip().removesuffix("\\\\")
                for v, u in zip(row[-len(gen) + 1 :], gen[1:], strict=True):
                    assert normalize(v) == u, (code, gen[0], normalize(v), u)
                    n += 1
    assert n == 483
    print(n, "displayed numeric or dash cells checked")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuilt", action="store_true")
    parser.add_argument("--r", choices=["matched", "full"])
    parser.add_argument("--tex", type=Path)
    args = parser.parse_args()
    if args.rebuilt:
        for name, key in [("districts", "code"), ("state", "")]:
            compare(name, key, DATA, BUILD / "data")
    for name, key in [
        ("metrics", "code"),
        ("summary", ""),
        ("estimates", "id setting parameter weight omit"),
        ("holm", "family id test"),
    ]:
        compare(name, key)
    db = Results(True)
    for key, w, code in [
        ("O", 0, "220"),
        ("D1c", 0, "220"),
        ("D1c", 1, "220"),
        ("D4l", None, "160"),
    ]:
        rows = db.select(key, "delete1", weight=w)
        assert len(rows) == 60 and db.get(key, "delete1", weight=w)["omit"] == code
    if args.r:
        compare(
            "replication", "id setting weight omit role", matched=args.r == "matched"
        )
        if args.r == "full":
            compare("pdf_checks", "component")
    if args.tex:
        check_tex(args.tex)


if __name__ == "__main__":
    main()
