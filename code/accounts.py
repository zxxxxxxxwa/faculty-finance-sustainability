"""Read actual S11 and unrestricted General Fund cells. Excel indices below are one-based."""

import io
import xlrd
import numpy as np


def load(p):
    fname, code, y = p.stem.split("_")
    yr = int(y)
    warnings = io.StringIO()
    w = xlrd.open_workbook(p, logfile=warnings, on_demand=True)
    a = w.sheet_by_index(1)
    result = dict(
        file=p.name,
        code=code,
        year=yr,
        sheets=w.nsheets,
        reader_note=warnings.getvalue().strip(),
    )

    def pick(s, row, col, name, expect=None, blank_ok=False):
        raw = s.cell_value(row - 1, col - 1)
        if expect is not None:
            assert str(raw).strip() == str(expect), (p, s.name, row, col, raw, expect)
        if raw == "":
            assert blank_ok, (s.name, row, col, name, p)
            raw = np.nan
        if name:
            result[name] = raw
        return raw

    pick(a, 6, 3, "actual_year", f"{yr}-{yr + 1}")
    pick(a, 6, 7, "budget_year", f"{yr + 1}-{yr + 2}")
    pick(a, 6, 13, "district_id", code)
    label = pick(a, 6, 17, "ccfs_name").strip()
    result["ccfs_name"] = label
    assert "UNRESTRICTED" in str(a.cell_value(3, 11)).upper()
    pick(a, 12, 9, None, 1100)
    pick(a, 12, 21, "s1100")
    pick(a, 19, 21, "s1000")
    for k in range(33, w.nsheets):
        s = w.sheet_by_index(k)
        if (
            s.nrows >= 14
            and s.cell_value(2, 0).strip().startswith("REVENUES, EXPENDITURES")
            and s.cell_value(1, 11).strip() == "General Fund"
        ):
            break
    else:
        raise ValueError(str(p))
    pick(s, 4, 2, None, f"{yr}-{yr + 1}")
    pick(s, 3, 20, None, code)
    assert "UNRESTRICTED" in s.cell_value(5, 7)
    for obj, r in [(8600, 10), (8800, 11), (1000, 14)]:
        pick(s, r, 6, None, obj)
        pick(s, r, 8, "act" + str(obj))
    w.release_resources()
    return result
