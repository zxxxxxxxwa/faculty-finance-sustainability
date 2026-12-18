"""Build the matched district input from external reports. Physical pages are one-based."""

from paths import BUILD
import argparse
import csv
import hashlib
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber
from accounts import load as account

# Page numbers refer to FY 2023-24, FY 2024-25. Add 5 for 2022-23.
LAYOUT = {
    "funds": (10, "A_prior A A_total used pct_used"),
    "hires": (13, "H_prior H sep_total H_end"),
    "ftes": (19, "T F pct_F B pct_B I pct_I"),
    "sections": (22, "N Q pct_Q J pct_J K pct_K"),
    "movement": (43, "head offered pct_offered left pct_left"),
}
# Complete-table names and official college identity, never numeric edit rules.
ALIASES = dict(
    ANTELOPEVALLEY="ANTELOPE",
    BUTTEGLENN="BUTTE",
    COPPERMT="COPPERMOUNTAIN",
    FOOTHILLDEANZA="FOOTHILL",
    GROSSMONTCUYAMACA="GROSSMONT",
    MENDOCINOLAKE="MENDOCINO",
    MONTEREYPENINSULA="MONTEREY",
    NAPAVALLEY="NAPA",
    PASADENAAREA="PASADENA",
    SANJOSEEVERGREEN="SANJOSE",
    SHASTATEHAMATRINITY="SHASTATEHAMA",
    SISKIYOU="SISKIYOUS",
    WESTVALLEYMISSION="WESTVALLEY",
)


def normalize(name):
    n = re.sub("[^A-Z]", "", str(name).upper())
    n = re.sub("(COMMUNITYCOLLEGEDISTRICT|JUNIORCOLLEGEDISTRICT|CCD)$", "", n)
    n = re.sub("(JOINT|COUNTY)$", "", n)
    if re.fullmatch(r"STATE(WIDE)?TOTALS?(ANDAVERAGES?(PERCENTAGES)?)?", n):
        return "STATE"
    return ALIASES.get(n, n)


def poppler(f):
    text = subprocess.check_output(["pdftotext", "-q", "-layout", str(f), "-"]).decode(
        "utf8"
    )
    return text.split("\f")


def codes():
    codes = {}
    with pdfplumber.open(RAW / "mis_codes.pdf") as pdf:
        for p in pdf.pages:
            for r in p.extract_table():
                if r[0] == "District":
                    continue
                if r[0]:
                    assert re.fullmatch("[0-9]{3}", r[2]), r
                    key = normalize(r[0])
                    assert key not in codes
                    codes[key] = dict(
                        code=r[2], code_label=r[0], key=key, mis_page=p.page_number
                    )
    assert len(codes) == 72
    look = {k: v["code"] for k, v in codes.items()}
    return {**look, "STATE": "STATE", "CALBRIGHT": "CALBRIGHT"}


def academic(year):
    file = f"academic_{year}_{(year + 1) % 100:02d}.pdf"
    rows = []
    with pdfplumber.open(RAW / file) as pdf:
        for table, (pp, vars0) in LAYOUT.items():
            fields = vars0.split()
            if year == 2022 and table == "hires":
                fields = "H_prior sep_prior H_prev_end H sep_annual H_end".split()
            start = pp + 5 * (year == 2022)
            for i in range(start, start + 3):
                page = pdf.pages[i - 1]
                ts = page.extract_tables()
                assert len(ts) == 1, (file, table, i, len(ts))
                header, *observations = ts[0]
                assert len(header) == 1 + len(fields), (file, i, header)
                assert "District" in header[0], (file, i, header)
                for j, obs in enumerate(observations, 2):
                    assert len(obs) == len(header), (file, i, obs)
                    label, *vs = obs
                    rows.append(
                        dict(
                            file=file,
                            year=year,
                            table=table,
                            page=i,
                            row=j,
                            label=label,
                            values=dict(zip(fields, vs)),
                            header=header[1:],
                        )
                    )
                page.close()
    return rows


def transitions(look):
    file = "transition_roster.pdf"
    with pdfplumber.open(RAW / file, pages=[97]) as pdf:
        header, *body = pdf.pages[0].extract_table()
    assert header == ["2024-25 P2", "2024-25 R1", "2025-26 P1"]
    rows = []
    for row, values in enumerate(body, 2):
        for stage, name in zip(header, values, strict=True):
            if not name:
                continue
            rows.append(
                dict(
                    file=file,
                    page=97,
                    row=row,
                    stage=stage,
                    label=name,
                    code=look[normalize(name)],
                )
            )
    frame = pd.DataFrame(rows)
    assert frame.code.nunique() == len(frame) == 21
    assert frame.groupby("stage").size().tolist() == [9, 6, 6]
    return frame.set_index("code").stage.str.startswith("2024-25")


def fon(year):
    file = f"fon_{year}.pdf"
    for i, p in enumerate(poppler(RAW / file), 1):
        for j, line in enumerate(p.splitlines(), 1):
            if not line.strip().endswith("%"):
                continue
            name, *values = line.strip().rsplit(None, 6)
            yield dict(
                file=file,
                year=year,
                table="fon",
                page=i,
                row=j,
                label=name,
                values=dict(zip(["a", "b", "c", "d", "e", "pct_b"], values)),
                header=[
                    "a Full-Time Faculty Obligation",
                    "b Total Full-Time Equivalent Faculty",
                    "c Over(Under) Obligation",
                    "d Total Part-Time Equivalent Faculty",
                    "e Total FTEF for Full-Time and Part-Time Faculty",
                    "f Percentage of FTEF to Full-Time Faculty",
                ],
            )


def compact(s):
    return (
        re.sub(r"\s+", "", s or "")
        .replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
    )


def numeric(s):
    x = compact(s).replace("$", "").replace(",", "").replace("%", "")
    if x in ("", "-", "NA", "N/A", "unknown"):
        return None, ("blank" if not x else "dash" if x == "-" else "missing")
    if x.startswith("<"):
        return None, "censored"
    if x.startswith("(") and x.endswith(")"):
        x = "-" + x[1:-1]
    if not re.fullmatch(r"[-+]?[0-9]+(\.[0-9]+)?", x):
        raise ValueError(f"Unparsed number {s!r}")
    return float(x), "number"


def fiscal(lookup, vintage=2026):
    codes = {**lookup, "STATE": "STATE"}
    f = f"fiscal{vintage}.pdf"
    year = None
    dct = []
    cols = ["reg", "inc", "special", "cdcp", "non", "actual"]
    for p, raw in enumerate(poppler(R / f), 1):
        for l, line in enumerate(raw.splitlines(), 1):
            start = re.search(r"(202\d)-\d\d Actual Reported FTES by", line)
            if start:
                year = int(start[1])
            if not year:
                continue
            if re.search(r"(?:CCD|Statewide Totals)\s+", line):
                label, *v = line.strip().rsplit(maxsplit=6)
                assert len(v) == 6, (p, l, line)
                key = normalize(label)
                assert key in codes, (p, l, line, key)
                vs = [
                    float(x.replace(",", "")) if x not in ["-", "–"] else np.nan
                    for x in v
                ]
                dct.append(
                    dict(
                        file=f,
                        edition=vintage,
                        year=year,
                        code=codes[key],
                        name=label,
                        page=p,
                        line=l,
                        **dict(zip(cols, vs)),
                        dashes="|".join(a for a, b in zip(cols, vs) if np.isnan(b)),
                        sum_check=vs[-1] - np.nansum(vs[:-1]),
                    )
                )
    frame = pd.DataFrame(dct)
    assert not frame.duplicated(["year", "code"]).any()
    assert frame["sum_check"].abs().max() < 0.025, frame.nlargest(4, "sum_check")
    audit = []
    for yr, t in frame.groupby("year"):
        x = t.set_index("code")
        assert set(x.index) == set(codes.values()), (
            yr,
            set(codes.values()) - set(x.index),
        )
        for col in cols:
            total = x.drop("STATE")[col].sum()
            pub = x.loc["STATE", col]
            audit.append(
                dict(
                    edition=vintage,
                    year=yr,
                    field=col,
                    numeric=x.drop("STATE")[col].count(),
                    total=total,
                    statewide=pub,
                    error=total - pub,
                )
            )
            assert abs(total - pub) < 0.05, (vintage, yr, col, total, pub)
    assert len(frame) == 73 * (vintage - 2021)
    out = frame[(frame.code != "STATE") & (frame.year <= 2024)].pivot(
        index="code", columns="year", values="actual"
    )
    out.columns = [f"actual{y % 100}" for y in out.columns]
    return out


def salary(k):
    rows = []
    for y in (23, 24):
        f = f"cft_ft{y}.pdf"
        for p, t in enumerate(poppler(R / f), 1):
            if p not in [3, 4]:
                continue
            for l, txt in enumerate(t.splitlines(), 1):
                m = re.match(
                    r"^\s*(.*?)\s+([\d,]+)\s+(\d+)\s+([\d,]+)\s+(\d+)\s*$", txt
                )
                if not m:
                    continue
                label, t1, r1, t6, r6 = m.groups()
                key = normalize(label)
                assert key in k, key
                rows.append(
                    dict(
                        file=f,
                        year=y,
                        code=k[key],
                        name=label,
                        page=p,
                        line=l,
                        step1=int(t1.replace(",", "")),
                        rank1=int(r1),
                        step6=int(t6.replace(",", "")),
                        rank6=int(r6),
                    )
                )
    a = pd.DataFrame(rows)
    assert not a.duplicated(["code", "year"]).any() and len(a) == 144
    assert (a.step1 <= a.step6).all()
    assert (
        a.groupby("year")[["step1", "step6"]].mean().round().to_numpy()
        == [[73842, 88747], [76009, 91274]]
    ).all()
    w = a.pivot(index="code", columns="year", values=["step1", "step6"])
    w.columns = [f"{c}_{y}" for c, y in w]
    return w


def check_files(folder):
    with Path(__file__).with_name("sources.csv").open() as f:
        for row in csv.DictReader(f):
            path = folder / row["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(f"Source version mismatch: {path}")


def build():
    lookup = codes()
    sw = transitions(lookup)
    records = list(fon(2022))
    for y in (2022, 2023, 2024):
        records.extend(academic(y))
    rows = []
    for r in records:
        name = r["label"]
        row = dict(
            code=lookup[normalize(name)],
            district=name.replace("\n", " "),
            year=r["year"] % 100,
            table=r["table"],
        )
        for k, txt in r["values"].items():
            row[k], status = numeric(txt)
            if k == "H" and status != "number":
                row["H_status"] = status
        rows.append(row)
    frame = (
        pd.DataFrame(rows)
        .set_index(["table", "year", "code"])
        .sort_index(level=[0, 1], sort_remaining=False)
    )
    assert frame.index.is_unique
    idx = frame.loc["fon", 22].index.difference(["STATE", "CALBRIGHT"], sort=False)
    assert len(idx) == 72
    d = frame.loc["fon", 22].loc[idx, ["district"]].copy()
    d["sw24"] = sw.reindex(idx, fill_value=False).astype(int)
    for table, years, fields in [
        ("fon", [22], "a b"),
        ("ftes", [22, 23, 24], "T F I"),
        ("sections", [22, 24], "N Q K"),
        ("funds", [22, 23, 24], "used"),
        ("funds", [23, 24], "A A_total"),
        ("hires", [23, 24], "H_prior H sep_total H_end"),
        ("hires", [23], "H_status"),
        ("movement", [22, 23, 24], "head"),
        ("movement", [24], "left"),
    ]:
        for year in years:
            part = frame.loc[table, year].loc[idx, fields.split()]
            d = d.join(part.add_suffix(str(year)), validate="1:1")
    state = {
        key + str(year): frame.loc[(table, year, "STATE"), key]
        for table, year, key in [
            ("fon", 22, "b"),
            ("funds", 23, "A"),
            ("ftes", 22, "F"),
            ("ftes", 22, "T"),
        ]
    }
    finance = []
    for code in idx:
        for y in (2023, 2024):
            row = account(R / "ccfs" / f"ccfs_{code}_{y}.xls")
            assert lookup.get(normalize(row["ccfs_name"])) == code or (
                code == "170" and row["ccfs_name"] == "SHASTA-TEH-TRI"
            )
            finance.append(row)
    w = pd.DataFrame(finance).pivot(
        index="code",
        columns="year",
        values=["s1100", "s1000", "act1000", "act8600", "act8800"],
    )
    w.columns = [f"{k}_{y % 100}" for k, y in w.columns]
    for part in (
        fiscal({k: v for k, v in lookup.items() if v.isdigit()}),
        salary(lookup),
        w,
    ):
        assert set(idx) == set(part.index)
        d = d.join(part, validate="1:1")
    dest = BUILD / "data"
    dest.mkdir(exist_ok=True)
    d.to_csv(dest / "districts.csv")
    pd.DataFrame([state]).to_csv(dest / "state.csv", index=False)
    print("Matched", len(d), "districts in", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument(
        "--allow-revised",
        action="store_true",
        help="Allow different checksums after reviewing changes to the reports.",
    )
    args = parser.parse_args()
    RAW = args.raw.resolve()
    R = RAW / "deepening"
    if not args.allow_revised:
        check_files(RAW)
    build()
