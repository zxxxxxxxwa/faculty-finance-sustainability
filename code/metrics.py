"""District-level outcomes and fixed samples used in the four analyses."""

from io import StringIO
import numpy as np
import pandas as pd


def csv_stage(frame, fmt=None):
    """Mirror the study's intermediate CSV precision without storing duplicate files."""
    buf = StringIO(frame.to_csv(float_format=fmt))
    return pd.read_csv(buf, dtype={"code": str}, index_col="code")


def prepare(core):
    core = core.copy()
    core["G"] = 10 * (core.b22 - core.a22) / core.a22
    core["A_m"] = core.A23 / 1e6
    core["X"] = core.H23 / core.A_m
    core["T_w22"] = core.T22 / 1e4
    for t in ("22", "23", "24"):
        core["S" + t] = 100 * core["F" + t] / core["T" + t]
        core["Sjoint" + t] = 100 * core["I" + t] / core["T" + t]
        core["Shalf" + t] = 0.5 * (core["S" + t] + core["Sjoint" + t])
    for t in ("22", "24"):
        core["section" + t] = 100 * core["Q" + t] / core["N" + t]
        core["secjoint" + t] = 100 * core["K" + t] / core["N" + t]
    core["Y"] = core.S24 - core.S22
    core["Y_first"] = core.S23 - core.S22
    core["Y_joint"] = core.Sjoint24 - core.Sjoint22
    core["Y_half"] = core.Shalf24 - core.Shalf22

    core["first_half"] = core.Shalf23 - core.Shalf22
    assert (core[["A_m", "a22", "T22", "T24"]] > 0).all().all()
    core["complete"] = core.H23.notna()
    assert (
        core.complete.sum() == 65
        and (core.loc[~core.complete, "H_status23"] == "dash").all()
    )
    ref = core[core.complete]
    bins = pd.qcut(ref.G, 2, labels=False)
    groups = ref.groupby(bins).X.agg(["min", "max"])
    low, high = groups["min"].max(), groups["max"].min()
    core["overlap2"] = core.X.between(low, high)
    core["band2"] = (bins + 1).reindex(core.index).astype("Int64")
    # Main district file was read before the interaction and growth measures.
    d = csv_stage(core).copy()
    d["xg"] = d.X * d.G
    actual = ["actual21", "actual22", "actual23", "actual24"]
    d[actual] = csv_stage(core[actual], "%.16g")
    d["prior_pc"] = 10 * (10 * np.log(d.actual22 / d.actual21))
    d["dem23"] = 10 * np.log(d.actual23 / d.actual22)
    d["dem23_24"] = 10 * np.log(d.actual24 / d.actual23)
    d["local_delta"] = (d.act8800_24 - d.act8800_23) / 1e6
    d["state_delta"] = (d.act8600_24 - d.act8600_23) / 1e6
    d["stock_delta"] = d.head24 - d.head23
    d["member_delta"] = d.H_end24 - d.H_end23
    d["stock_other_delta"] = d.stock_delta - d.member_delta
    assert (d.A23 == d.A24).all()
    d["stock_num"] = d[["head23", "head24", "H_end23", "H_end24"]].notna().all(axis=1)
    d["stock_ok"] = d.stock_num & (d.head23 >= d.H_end23) & (d.head24 >= d.H_end24)
    d["sep_step"] = d.sep_total24 - d.sep_total23.fillna(0)
    d["prior_check"] = d.H_prior24 - d.H_prior23.fillna(0) - d.H23.fillna(0)
    d["ledger_check"] = d.H24 - d.member_delta - d.sep_step
    d["sep_ok"] = (
        (d.sep_step >= 0)
        & (d.sep_step <= d.left24)
        & (d.prior_check == 0)
        & (d.ledger_check == 0)
    )
    for s in ("23", "24"):
        d["within" + s] = (d["act1000_" + s] - d["s1000_" + s]).abs() <= 0.001 * d[
            "act1000_" + s
        ]
    d["diff_regular_units"] = d.s1100_24 / d.step6_24 - d.s1100_23 / d.step6_23
    d["diff_start_units"] = d.s1100_24 / d.step1_24 - d.s1100_23 / d.step1_23
    d["reconciled"] = d.within24 & d.within23 & (d.s1100_23 > 0) & (d.s1100_24 > 0)
    # Missing cumulative separations are only used in the validation sample when the
    # observed prior and current hire sum matches the reported ending balance.
    d["check23"] = d.H_end23 == d.H_prior23.fillna(0) + d.H23.fillna(
        0
    ) - d.sep_total23.fillna(0)
    d["check24"] = d.H_end24 == d.H_prior24 + d.H24 - d.sep_total24
    d["clean_stock"] = d.stock_ok & d.sep_ok & d.check23 & d.check24
    for y in (23, 24):
        d[f"spending{y}"] = d[f"used{y}"] - d[f"used{y - 1}"]
        d[f"headroom{y}"] = d[f"A_total{y}"] - d[f"used{y}"]
    d["valid_spend"] = (
        (d.spending23 >= 0)
        & (d.spending24 >= 0)
        & (d.headroom23 >= 0)
        & (d.headroom24 >= 0)
    )
    d["exact_spend"] = d.valid_spend & (d.spending23 == d.A23) & (d.spending24 == d.A24)

    return teaching(d), low, high


def teaching(d):
    v = {}
    y = "24"
    for part in ("T", "F", "N", "Q", "I", "K"):
        v["g" + part + y] = 100 * np.log(d[part + y] / d[part + "22"])
    for tag, fs, qs in [("", "F", "Q"), ("incl", "I", "K")]:
        dlog = lambda k: v["g" + k + y]
        pp = lambda k: d[k + y] - d[k + "22"]
        sec = "secjoint" if tag else "section"
        ss = "Sjoint" if tag else "S"
        gft = dlog(fs) - dlog("T")
        gq = dlog(qs) - dlog("N")
        gavg = (dlog(fs) - dlog(qs)) - (dlog("T") - dlog("N"))
        np.testing.assert_allclose(gq + gavg, gft, atol=1.0e-11)
        # S=A*r with A the section share in pp, r relative FTES per section.
        r0 = d[ss + "22"] / d[sec + "22"]
        r1 = d[ss + y] / d[sec + y]
        a = (r0 + r1) / 2 * pp(sec)
        b = (d[sec + "22"] + d[sec + y]) / 2 * (r1 - r0)
        np.testing.assert_allclose(a + b, pp(ss), atol=1.0e-11)
        for col, val in dict(
            cover=gq, load=gavg, cmp=gq - gavg, pp_cover=a, pp_load=b, ppS=pp(ss)
        ).items():
            v[tag + col + y] = val
    return d.join(pd.DataFrame(v, index=d.index))
