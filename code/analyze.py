"""Regressions, paired tests, fixed-position deletions and Holm adjustment."""

from paths import BUILD, DATA, RESULTS
import argparse
import pandas as pd
from estimation import BASE, fit, ct, paired, diagnostic, p_adjust
from metrics import prepare, csv_stage

C = ["X", "G", "xg", *BASE]
KEY = ["id", "setting", "parameter", "weight", "omit"]
FIELDS = "n df beta se lo95 hi95 lo90 hi90 p p_tost p_one".split()
COMPONENTS = "cover24 load24 cmp24 pp_cover24 pp_load24 ppS24".split()
GROWTH = "gQ24 gN24 gF24 gT24".split()


def models(d, delta):
    rows = []

    def add(key, lab, param, q, weight="", omit=""):
        row = dict(zip(KEY, [key, lab, param, weight, omit]))
        row.update({k: q.get(k) for k in FIELDS})
        if key in ("D3b", "D3d"):
            row["p_one"] = q["p_null"]
        rows.append(row)

    o = d[d.overlap2]
    st = o[o.sw24 == 0]
    g0, g1 = o.groupby("band2").G.median().values
    jobs = [("main", o, ""), ("ST", st, ""), ("BM", o, "")]
    jobs += [("delete1", o.drop(i), i) for i in o.index]
    for label, g, exc in jobs:
        for lam in [0, 0.5, 1] if label == "main" else [0, 1]:
            y = {0: "Y", 0.5: "Y_half", 1: "Y_joint"}[lam]
            m = fit(g, y, C)
            for key, positions in [("O", (0, 1)), ("D1c", (g0, g1))]:
                if key == "O" and lam != 0:
                    continue
                if label == "main":
                    for name, pos in zip(("low", "high"), positions):
                        add(key, label, name, ct(m, {"X": 1, "xg": pos}), lam)
                diff = ct(
                    m,
                    {"xg": positions[1] - positions[0]},
                    delta=delta,
                    bm=label == "BM",
                )
                add(key, label, "difference", diff, lam, exc)
    for label, g in [("main", o), ("ST", st), ("all", d), ("inclusive", o)]:
        for k in COMPONENTS + (GROWTH if label == "main" else []):
            field = "incl" + k if label == "inclusive" else k
            add("D2", label, k, paired(g, field))
    a = d[d.stock_ok]
    for key, y in [("D3b", "stock_delta"), ("D3d", "diff_regular_units")]:
        specs = [("main", a, y, []), ("same_use", a[a.exact_spend], y, [])]
        if key == "D3b":
            specs.extend(
                [
                    ("clean", a[a.clean_stock], y, []),
                    (
                        "fiscal",
                        a,
                        y,
                        ["head22", "local_delta", "state_delta", "dem23_24"],
                    ),
                ]
            )
        else:
            specs.extend(
                [
                    ("start", a, "diff_start_units", []),
                    ("reconciled", a[a.reconciled], y, []),
                ]
            )
        for setting, s, dep, controls in specs:
            m = fit(s, dep, ["member_delta", *controls])
            add(key, setting, "slope", ct(m, "member_delta", null=1))
    # The first-year specification read the conditions and teaching CSVs.
    s = o.copy()
    cols = C + ["Shalf22", "prior_pc", "dem23"]
    s[cols] = csv_stage(o[cols], "%.16g")
    lo, hi = s.prior_pc.quantile([0.25, 0.75])
    s["zunit"] = (s.prior_pc - lo) / (hi - lo)
    s["xz"] = s.zunit * s.X
    for setting, exc in [("main", ""), ("half", ""), ("demand", "")] + [
        ("delete1", i) for i in s.index
    ]:
        terms = C + ["zunit", "xz"]
        dep = "Y_first"
        if setting == "half":
            dep = "first_half"
            terms = ["Shalf22" if a == "S22" else a for a in terms]
        if setting == "demand":
            terms += ["dem23"]
        m = fit(s.drop(index=exc) if exc else s, dep, terms)
        if not exc:
            add("D4l", setting, "low", ct(m, "X"))
            add("D4l", setting, "high", ct(m, {"X": 1, "xz": 1}))
        add("D4l", setting, "difference", ct(m, "xz", delta=delta), omit=exc)
    return pd.DataFrame(rows)


def holm(est):
    # Preserve the original family sizes, including the two reserved p=1 places.
    others = pd.read_csv(RESULTS / "family_inputs.csv")
    main = est[est.setting == "main"]
    slopes = main[main.parameter == "difference"].set_index("id")
    med = slopes.loc["D1c"]
    growth = main[main.id == "D2"].set_index("parameter")
    wages = main[main.parameter == "slope"].set_index("id")
    targets = [
        (0, "O", "tost", slopes.loc["O", "p_tost"]),
        (1, "D1c", "tost", med[med.weight != 0.5].p_tost.max()),
        (2, "D2a", "two_sided", growth.loc["cover24", "p"]),
        (2, "D2b", "two_sided", growth.loc["cmp24", "p"]),
        (3, "D3b", "two_sided", wages.loc["D3b", "p_one"]),
        (3, "D3d", "two_sided", wages.loc["D3d", "p_one"]),
        (4, "D4l", "nonzero", slopes.loc["D4l", "p"]),
        (4, "D4l", "tost", slopes.loc["D4l", "p_tost"]),
    ]
    out = pd.DataFrame(targets, columns=["family", "id", "test", "p"])
    for fam, n in enumerate([170, 3, 17, 4, 40]):
        selected = out.family == fam
        values = [*out.loc[selected, "p"], *others.loc[others.family == fam, "p"]]
        assert len(values) == n
        out.loc[selected, "size"] = n
        out.loc[selected, "holm"] = p_adjust(values)[0][: selected.sum()]
    return out


def run(src):
    d, lo, hi = prepare(
        pd.read_csv(src / "districts.csv", dtype={"code": str}, index_col="code")
    )
    state = pd.read_csv(src / "state.csv").iloc[0]
    delta = 100 * (state.A23 / 1e6) * state.F22 / state.b22 / state.T22
    o = d[d.overlap2]
    a = d[d.stock_ok]
    med = o.groupby("band2").G.median() * 10
    stats = dict(
        districts=len(d),
        reported=d.complete.sum(),
        overlap=len(o),
        low_n=(o.band2 == 1).sum(),
        high_n=(o.band2 == 2).sum(),
        switched=o.sw24.sum(),
        hires=o.H23.sum(),
        allocation=o.A23.sum(),
        common_min=lo,
        common_max=hi,
        g_hi=d.loc[d.complete, "G"].median(),
        low_pct=med[1],
        high_pct=med[2],
        margin=delta,
        position_low=o.prior_pc.quantile(0.25),
        position_high=o.prior_pc.quantile(0.75),
        S22=o.S22.mean(),
        S24=o.S24.mean(),
        gain_loss=((o.F24 > o.F22) & (o.Y < 0)).sum(),
        slower=(o.gQ24 < o.gN24).sum(),
        staff=len(a),
        member_delta=a.member_delta.sum(),
        stock_delta=a.stock_delta.sum(),
        stock_other_delta=a.stock_other_delta.sum(),
    )
    pd.DataFrame([stats]).to_csv(BUILD / "summary.csv", index=False)
    d["xg_information"] = diagnostic(fit(o, "Y", C))
    cols = "district sw24 complete overlap2 band2 G X S22 S23 S24 Y prior_pc gF24 gN24 gQ24 pp_cover24 pp_load24 stock_ok clean_stock reconciled exact_spend member_delta stock_delta stock_other_delta diff_regular_units xg_information".split()
    d[cols].to_csv(BUILD / "metrics.csv")
    est = models(d, delta)
    assert not est.duplicated(KEY).any()
    # Extension CSVs used 16 significant digits. Keep the original O precision.
    exported = est.copy()
    for k in FIELDS[2:]:
        exported[k] = [
            format(x, ".16g") if key != "O" and pd.notna(x) else x
            for key, x in zip(est.id, est[k])
        ]
    exported.to_csv(BUILD / "estimates.csv", index=False)
    adj = holm(est)
    adj.to_csv(BUILD / "holm.csv", index=False)
    print(len(est), "estimates")
    print(adj.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuilt", action="store_true")
    args = parser.parse_args()
    run(BUILD / "data" if args.rebuilt else DATA)
