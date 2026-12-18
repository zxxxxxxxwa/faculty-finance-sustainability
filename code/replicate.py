"""Run independent base R comparisons. Pass --raw PATH to add quota PDF checks."""

from paths import BUILD, DATA, ROOT
import argparse
import csv
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=str)
    parser.add_argument("--rebuilt", action="store_true")
    args = parser.parse_args()
    inputs = BUILD / "data" if args.rebuilt else DATA

    def run(script, *params):
        subprocess.run(
            ["Rscript", "--vanilla", "code/" + script, *params, inputs],
            cwd=ROOT,
            check=True,
        )

    run("matched.R")
    files = ["r_matched.csv"]
    if args.raw:
        from pathlib import Path

        run("quota_pdf.R", Path(args.raw).resolve())
        files.append("r_pdf.csv")
    with (BUILD / "estimates.csv").open() as f:
        est = list(csv.DictReader(f))
    records = []
    for name in files:
        with (BUILD / name).open() as f:
            for row in csv.DictReader(f):
                match, field = selection(row)
                (ref,) = [r for r in est if all(r[k] == v for k, v in match.items())]
                result = {
                    k: row[k] for k in ("id", "setting", "weight", "omit", "role")
                }
                for k in ("n", "estimate", "se", "df", "lo95", "hi95", "p"):
                    result[k + "_R"] = row[k]
                    x = float(ref[{"estimate": "beta", "p": field}.get(k, k)])
                    y = float(row[k])
                    if not abs(x - y) <= (
                        1e-25 + 1e-7 * abs(y) if k == "p" else 2e-10 + 1e-10 * abs(y)
                    ):
                        raise ValueError((match, k, x, y))
                result["estimate_delta"] = float(ref["beta"]) - float(row["estimate"])
                records.append(result)
    with (BUILD / "replication.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    print("R vs Python:", len(records), "estimates checked")


def selection(row):
    key, tag = row["id"], row["setting"]
    if key in ("D2a", "D2b"):
        if row["role"] == "percent":
            return dict(
                id="D2",
                setting="main",
                parameter={"a": "pp_cover24", "b": "pp_load24"}[tag],
            ), "p"
        return dict(
            id="D2", setting=tag, parameter="cover24" if key == "D2a" else "cmp24"
        ), "p"
    if key in ("D3b", "D3d"):
        return dict(id=key, setting=tag), "p_one"
    simple = row["role"] == "simple"
    return dict(
        id=key,
        setting="main" if simple else tag,
        parameter=tag if simple else "difference",
        weight=row["weight"],
        omit=row["omit"],
    ), "p" if simple else "p_tost"


if __name__ == "__main__":
    main()
