"""Export the paper's numeric columns in row order, with table-specific precision."""

import argparse
import csv
from paths import BUILD
from records import Results, read
from replicate import selection


def signed(value, digits):
    return f"{float(value):+.{digits}f}"


def pval(value, sig=5):
    if value == "":
        return "--"
    x = float(value)
    if x == 0:
        return "0"
    return f"{x:.2e}" if x < 0.0001 else f"{x:.{sig}g}"


def ci(r, digits=4, level=95, offset=0):
    lo, hi = (float(r[k + str(level)]) - offset for k in ("lo", "hi"))
    return f"[{lo:.{digits}f}, {hi:.{digits}f}]"


def table(name, header, rows):
    dest = BUILD / "tables"
    dest.mkdir(exist_ok=True)
    with (dest / (name + ".csv")).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["row", *header.split()])
        writer.writerows(rows)
    print(name, len(rows))


def slope(label, r, prec):
    eq = r["parameter"] == "difference"
    return (
        label,
        r["n"],
        signed(r["beta"], 4),
        f"{float(r['se']):.4f}",
        ci(r),
        ci(r, 4, 90) if eq else "--",
        format(float(r["p"]), prec),
        pval(r["p_tost"]),
    )


def quota(db):
    rows = []
    for key, weights in [("O", [0]), ("D1c", [0, 0.5, 1])]:
        for w in weights:
            for param in ("low", "high", "difference"):
                r = db.get(key, "main", param, w)
                rows.append(slope(f"{key} w={w} {param}", r, ".5f"))
    table("S1", "n estimate se CI95 CI90 p_zero p_tost", rows)
    rows = []
    for key, weights in [("O", [0]), ("D1c", [0, 1])]:
        for tag in ("ST", "BM", "delete1"):
            for w in weights:
                r = db.get(key, tag, weight=w)
                rows.append(
                    (
                        f"{key} w={w} {tag} {r['omit']}".strip(),
                        r["n"],
                        format(float(r["df"]), ".2f" if tag == "BM" else ".0f"),
                        signed(r["beta"], 4),
                        f"{float(r['se']):.4f}",
                        ci(r, 4, 90),
                        ci(r),
                        pval(r["p_tost"]),
                    )
                )
    table("S2", "n df estimate se CI90 CI95 p_tost", rows)


def teaching(db):
    rows = []
    parts = []
    for tag in ("main", "ST", "all", "inclusive"):
        growth = ["gQ24", "gN24", "gF24", "gT24", "load24"] if tag == "main" else []
        for k in growth + ["cover24", "cmp24", "pp_cover24", "pp_load24", "ppS24"]:
            r = db.get("D2", tag, k)
            line = [
                tag + " " + k,
                r["n"],
                signed(r["beta"], 2),
                f"{float(r['se']):.4f}",
                ci(r, 2),
                pval(r["p"]),
            ]
            if k.startswith("pp"):
                parts.append(line)
            else:
                adj = "--"
                if tag == "main" and k in ("cover24", "cmp24"):
                    adj = pval(db.holm["D2a" if k == "cover24" else "D2b", "two_sided"])
                rows.append(line + [adj])
    table("S3", "n estimate se CI95 p_zero holm", rows)
    table("S4", "n estimate se CI95 p_zero", parts)


def staff(db):
    rows = []
    checks = []
    for key, tags in [("D3b", ["clean", "fiscal"]), ("D3d", ["start", "reconciled"])]:
        for tag in ["main"] + tags + ["same_use"]:
            r = db.get(key, tag, "slope")
            digits = 4 if key == "D3b" and tag == "main" else 5
            line = [
                key + " " + tag,
                r["n"],
                signed(r["beta"], 3),
                f"{float(r['se']):.{digits}f}",
                ci(r, 3),
            ]
            if tag == "main":
                rows.append(
                    line
                    + [
                        pval(r["p"], 4),
                        pval(r["p_one"], 4),
                        pval(db.holm[key, "two_sided"], 4),
                    ]
                )
            else:
                checks.append(
                    line
                    + [
                        signed(float(r["beta"]) - 1, 3),
                        ci(r, 3, offset=1),
                        pval(r["p"]),
                        pval(r["p_one"]),
                    ]
                )
    table("1", "n slope se CI95 p_zero p_one holm_one", rows)
    table("S5", "n slope se CI95 minus_one CI95_minus_one p_zero p_one", checks)


def enrollment(db):
    tags = ["main", "half", "demand"]
    rows = [
        slope(tag + " " + k, db.get("D4l", tag, k), ".5f")
        for tag in tags
        for k in ("low", "high")
    ]
    for tag in tags + ["delete1"]:
        r = db.get("D4l", tag)
        rows.append(slope((tag + " difference " + r["omit"]).strip(), r, ".5g"))
    table("S6", "n estimate se CI95 CI90 p_zero p_tost", rows)


def replication(db):
    reps = read(db.folder, "replication")
    rows = []
    for key, tag, w in [
        ("O", "main", "0"),
        ("D1c", "main", "0"),
        ("D1c", "main", "1"),
        ("D2a", "main", ""),
        ("D2b", "main", ""),
        ("D2b", "a", ""),
        ("D2b", "b", ""),
        ("D3b", "main", ""),
        ("D3d", "main", ""),
        ("D4l", "main", ""),
        ("D4l", "delete1", ""),
    ]:
        omit = db.get(key, tag)["omit"] if tag == "delete1" else ""
        matches = [
            r
            for r in reps
            if (r["id"], r["setting"], r["weight"], r["omit"]) == (key, tag, w, omit)
        ]
        if not matches:
            raise ValueError(
                "Full S7 needs replicate.py --raw PATH. Use --skip-s7 without PDFs."
            )
        (r,) = matches
        filters, field = selection(r)
        (py,) = [a for a in db.rows if all(a[k] == v for k, v in filters.items())]
        label = f"{key} {tag} {w}{omit}".strip()
        rows.append(
            (
                label,
                r["n_R"],
                signed(py["beta"], 6),
                signed(r["estimate_R"], 6),
                pval(abs(float(r["estimate_delta"]))),
                pval(py[field]),
                pval(r["p_R"]),
            )
        )
    table("S7", "n python R absolute_difference p_python p_R", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--skip-s7", action="store_true")
    args = parser.parse_args()
    db = Results(args.fresh)
    for fn in (quota, teaching, staff, enrollment):
        fn(db)
    if not args.skip_s7:
        replication(db)
