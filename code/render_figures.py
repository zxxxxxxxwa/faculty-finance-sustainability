"""Render Chinese multi-panel figures from the archived plot tables."""

import argparse
from paths import BUILD
from records import Results
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
import numpy as np
from scipy.stats import t as student

WIDTH = 183 / 25.4
INK, GREY, GRID = "#172832", "#465865", "#dce3e7"
TEAL, RUST, BLUE, VIOLET = "#006e66", "#ac4c16", "#2e6191", "#6c538d"
PALE = "#edf5f0"
ZERO = "#7c8992"
HIRE = "聘任强度（项／百万美元）"
SLOPE = "聘任斜率（百分点）"
DIFF = "聘任斜率差（百分点）"
LOG = "增速（对数点）"
MS = 4.0
DISTRICT_LABELS = {
    "Citrus": "柑橘",
    "Lake Tahoe": "太浩湖",
    "Lassen": "拉森",
    "Merced": "默塞德",
    "Redwoods": "红木",
    "San Francisco": "旧金山",
    "San Mateo": "圣马特奥",
}


def only(rows):
    (row,) = rows
    return row


def num(row, col="beta"):
    return float(row[col])


def vals(rows, col):
    return np.array([num(row, col) for row in rows])


def fnum(value, digits=2, signed=False):
    return format(value, f"{'+' if signed else ''}.{digits}f").replace("-", "−")


def p_text(value, sig=3):
    if value < 0.0001:
        mantissa, exponent = format(value, f".{sig - 1}e").split("e")
        digits = str(int(exponent)).translate(
            str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
        )
        return f"{mantissa}×10{digits}"
    return format(value, f".{sig}g")


def tick(value, _):
    return f"{value:g}".replace("-", "−")


FORMAT = FuncFormatter(tick)


def figure(height, rows, cols, **kwargs):
    fig = plt.figure(figsize=(WIDTH, height))
    return fig, fig.add_gridspec(rows, cols, **kwargs)


def panel(ax, letter, title, n=None):
    ax.text(
        0,
        1.04,
        letter,
        transform=ax.transAxes,
        color=INK,
        fontsize=10,
        ha="left",
        va="bottom",
        fontweight="bold",
    )
    ax.annotate(
        title,
        (0, 1.04),
        xycoords="axes fraction",
        xytext=(15, 0),
        textcoords="offset points",
        ha="left",
        va="bottom",
        fontsize=9.0,
        color=INK,
        fontweight="bold",
    )
    if n is not None:
        ax.text(
            1,
            1.045,
            f"n = {n}",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            color=GREY,
            fontsize=7.0,
        )


def style_axes(ax, grid="y", category=False):
    ax.minorticks_off()
    ax.grid(False)
    if grid:
        ax.grid(axis=grid, color=GRID, linewidth=0.55)
    for spine in ax.spines.values():
        spine.set_linewidth(0.65)
        spine.set_color(ZERO)
    if category:
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="both", labelsize=7.0, colors=GREY, length=2.6, pad=3)
    if category:
        ax.tick_params(axis="y", length=0, pad=5)
    ax.xaxis.set_major_formatter(FORMAT)
    ax.yaxis.set_major_formatter(FORMAT)
    ax.set_axisbelow(True)


def xlabel(ax, label):
    ax.set_xlabel(
        label.replace("（", " (").replace("）", ")"),
        fontsize=7.8,
        color=INK,
        labelpad=4,
    )


def ylabel(ax, label):
    ax.set_ylabel(
        label.replace("（", " (").replace("）", ")"),
        fontsize=7.8,
        color=INK,
        labelpad=5,
    )


def foot(fig, text, y=0.023):
    fig.text(0.055, y, text, ha="left", va="bottom", color=GREY, fontsize=7.05)


def note(ax, text, x=0.97, y=0.94, ha="right"):
    ax.text(
        x,
        y,
        text,
        transform=ax.transAxes,
        ha=ha,
        va="top",
        color=GREY,
        fontsize=7.0,
        linespacing=1.45,
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.92, pad=1.5),
    )


def legend(ax, handles, loc="lower right", **kwargs):
    ax.legend(
        handles=handles,
        loc=loc,
        fontsize=6.9,
        frameon=False,
        borderaxespad=0.38,
        handlelength=1.6,
        handletextpad=0.45,
        labelspacing=0.45,
        **kwargs,
    )


def key(color, marker, label, linestyle="none", hollow=False):
    return Line2D(
        [],
        [],
        color=color,
        marker=marker,
        markeredgecolor=color,
        markerfacecolor="white" if hollow else color,
        linestyle=linestyle,
        markersize=MS,
        linewidth=1.1,
        label=label,
    )


def ref(ax, val=0, vertical=True, linestyle="-", color=ZERO, lw=0.8):
    draw = ax.axvline if vertical else ax.axhline
    draw(val, linewidth=lw, linestyle=linestyle, color=color, zorder=1)


def margins(ax, margin, vertical=True):
    span = ax.axvspan if vertical else ax.axhspan
    span(-margin, margin, color=PALE, lw=0, zorder=0)
    for side in (-margin, margin):
        ref(ax, side, vertical, (0, (3, 2)), TEAL, 0.8)
    ref(ax, 0, vertical)


def interval(
    ax,
    row,
    pos,
    color=TEAL,
    marker="o",
    nested=False,
    horizontal=True,
    hollow=False,
    offset=0,
):
    b, lo, hi = (num(row, a) + offset for a in ("beta", "lo95", "hi95"))
    if horizontal:
        ax.errorbar(
            b,
            pos,
            xerr=[[b - lo], [hi - b]],
            color=color,
            elinewidth=0.9,
            capsize=2.0,
            capthick=0.8,
            fmt="none",
            zorder=4,
        )
    else:
        ax.errorbar(
            pos,
            b,
            yerr=[[b - lo], [hi - b]],
            color=color,
            elinewidth=0.9,
            capsize=2.0,
            capthick=0.8,
            fmt="none",
            zorder=4,
        )
    if nested:
        low, high = (num(row, c) + offset for c in ("lo90", "hi90"))
        coordinates = (
            ([low, high], [pos, pos]) if horizontal else ([pos, pos], [low, high])
        )
        ax.plot(
            *coordinates, color=color, linewidth=2.55, solid_capstyle="butt", zorder=4.5
        )
    center = (b, pos) if horizontal else (pos, b)
    ax.plot(
        *center,
        marker=marker,
        color=color,
        markeredgecolor=color if hollow else "white",
        markerfacecolor="white" if hollow else color,
        markeredgewidth=0.65,
        markersize=MS,
        linestyle="none",
        zorder=5,
    )


def interval_axis(ax, labels, limits, ticks, zero=True):
    style_axes(ax, grid="x", category=True)
    if zero:
        ref(ax)
    ax.set_xlim(*limits)
    ax.set_xticks(ticks)
    ax.set_yticks(np.arange(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.49, -0.57)


def linear_band(ax, pair, difference, location, color, marker, line="-", shade=0.16):
    left, right = pair
    lse, rse, dse = [num(row, "se") for row in (left, right, difference)]
    cov = (lse**2 + rse**2 - dse**2) / 2
    weights = np.linspace(0, 1, 101)
    x = location[0] + weights * (location[1] - location[0])
    fitted = (1 - weights) * num(left) + weights * num(right)
    se = np.sqrt(
        (1 - weights) ** 2 * lse**2
        + weights**2 * rse**2
        + 2 * (1 - weights) * weights * cov
    )
    half = student.ppf(0.975, num(difference, "df")) * se
    np.testing.assert_allclose(
        fitted[[0, -1]] - half[[0, -1]], vals(pair, "lo95"), atol=1e-10
    )
    np.testing.assert_allclose(
        fitted[[0, -1]] + half[[0, -1]], vals(pair, "hi95"), atol=1e-10
    )
    if shade:
        ax.fill_between(x, fitted - half, fitted + half, color=color, alpha=shade, lw=0)
    ax.plot(x, fitted, color=color, ls=line, lw=1.35, zorder=3)
    for xval, row in zip(location, pair):
        if shade:
            interval(ax, row, xval, color, marker, horizontal=False)
        else:
            ax.plot(
                xval,
                num(row),
                marker=marker,
                ms=MS,
                mfc="white",
                mec=color,
                mew=0.75,
                zorder=5,
            )


def quota():
    fig, grid = figure(
        5.87,
        2,
        2,
        left=0.108,
        right=0.965,
        bottom=0.15,
        top=0.91,
        width_ratios=(0.83, 1.17),
        height_ratios=(1, 1.17),
        wspace=0.79,
        hspace=0.61,
    )
    a, b, c, d = [
        fig.add_subplot(grid[i, j]) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1))
    ]
    main = db.get("O")
    delta = num(db.summary, "margin")
    slopes = [db.get("O", "main", k) for k in ("low", "high")]
    style_axes(a)
    panel(a, "a", "配额余量与条件斜率", main["n"])
    ref(a, vertical=False)
    linear_band(a, slopes, main, (0, 10), TEAL, "o")
    a.set_xticks([0, 5, 10])
    a.set_xlim(-1, 11)
    a.set_ylim(-0.75, 0.35)
    a.set_xlabel("2022 年秋配额余量 (%)", fontsize=7.8, color=INK, labelpad=4)
    a.set_ylabel("聘任斜率 (百分点)", fontsize=7.8, color=INK, labelpad=5)

    ids = ["main", "ST", "BM", "delete1"]
    original = [db.get("O", i) for i in ids]
    labels = [
        "主设定",
        "出勤口径不变",
        "小样本自由度",
        f"剔除{DISTRICT_LABELS['Lake Tahoe']}",
    ]
    ticks, lim = [-0.4, -0.2, 0, 0.2, 0.4], (-0.53, 0.53)
    interval_axis(
        b, [f"{k}  ·  {r['n']} 区" for k, r in zip(labels, original)], lim, ticks, False
    )
    panel(b, "b", "余量相差 10 个百分点")
    margins(b, delta)
    for y, row in enumerate(original):
        interval(
            b,
            row,
            y,
            TEAL if y == 0 else GREY,
            "D" if y == 0 else "o",
            nested=True,
            hollow=y > 0,
        )
    note(b, f"主差值 {fnum(num(main), 4, True)}", x=0.875, y=0.96)
    xlabel(b, DIFF)

    specs = db.select("D1c")
    specs.sort(key=lambda r: num(r, "weight"))
    style_axes(c)
    panel(c, "c", "代表余量差与合授归属", specs[0]["n"])
    margins(c, delta, False)
    x = np.linspace(0, 1, 101)
    prediction = np.interp(x, (0, 1), vals(specs, "beta")[[0, -1]])
    archived_var = vals(specs, "se") ** 2
    # Identical design across weights. HC3 variance is a quadratic in the weight.
    curvature = 2 * (archived_var[0] + archived_var[2] - 2 * archived_var[1])
    variance = (
        archived_var[0]
        + (archived_var[2] - archived_var[0] - curvature) * x
        + curvature * x * x
    )

    def band(level):
        half = student.ppf((1 + level) / 2, num(specs[0], "df")) * np.sqrt(variance)
        np.testing.assert_allclose(
            (prediction - half)[[0, 50, 100]],
            vals(specs, f"lo{int(level * 100)}"),
            atol=1e-10,
        )
        np.testing.assert_allclose(
            (prediction + half)[[0, 50, 100]],
            vals(specs, f"hi{int(level * 100)}"),
            atol=1e-10,
        )
        return half

    for level, alpha in ((0.95, 0.14), (0.90, 0.27)):
        half = band(level)
        c.fill_between(
            100 * x,
            prediction - half,
            prediction + half,
            color=VIOLET,
            alpha=alpha,
            lw=0,
        )
    c.plot(100 * x, prediction, color=VIOLET, lw=1.25)
    c.plot([0, 50, 100], vals(specs, "beta"), "s", color=VIOLET, ms=MS)
    c.set_xlim(-4, 104)
    c.set_xticks([0, 25, 50, 75, 100])
    c.set_ylim(*lim)
    c.set_yticks(ticks)
    xlabel(c, "计入全职的合授修课量（%）")
    ylabel(c, DIFF)
    note(
        c,
        f"余量 {num(db.summary, 'low_pct'):.2f}% 对 {num(db.summary, 'high_pct'):.2f}%",
        y=0.98,
    )

    checks = ["ST", "BM", "delete1"]
    groups = [f"{k}  ·  {n} 区" for k, n in zip(labels[1:], [47, 60, 59])]
    interval_axis(d, groups, lim, ticks, False)
    panel(d, "d", "代表余量差的稳健性")
    margins(d, delta)
    for i, setting in enumerate(checks):
        for weight, bump, col, mark, hollow in (
            ("0", -0.15, TEAL, "o", False),
            ("1", 0.15, VIOLET, "s", True),
        ):
            rows = db.select("D1c", setting, weight=weight)
            row = max(rows, key=lambda r: num(r, "p_tost"))
            interval(d, row, i + bump, col, mark, True, hollow=hollow)
    legend(
        d,
        [key(TEAL, "o", "合授 0%"), key(VIOLET, "s", "合授 100%", hollow=True)],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.23),
        ncol=2,
    )
    xlabel(d, DIFF)
    foot(
        fig,
        "每百万美元多 1 项聘任。主口径为 2022–23 至 2024–25 学年独授份额变化。",
        0.072,
    )
    foot(
        fig,
        "a 为 95% 点态区间。b、d 粗、细线与 c 内、外带依次对应 90% 和 95% 区间。",
        0.047,
    )
    foot(
        fig,
        f"等效界限 ±{delta:.4f} 百分点。主差值及代表位置端点检验的霍尔姆校正 p 值分别为 "
        f"{p_text(float(db.holm['O', 'tost']))} 和 {p_text(float(db.holm['D1c', 'tost']), 4)}。",
    )
    return fig


def pair_plot(ax, rows, labels, color_pair, mark_pair, limits, ticks):
    interval_axis(ax, labels, limits, ticks)
    ax.spines["left"].set_visible(False)
    for y, (r1, r2) in enumerate(rows):
        ax.plot([num(r1), num(r2)], [y, y], color=ZERO, lw=0.7, zorder=2)
        interval(ax, r1, y, color_pair[0], mark_pair[0])
        interval(ax, r2, y, color_pair[1], mark_pair[1], hollow=True)


def decomposition():
    fig, grid = figure(
        6.35,
        2,
        1,
        left=0.11,
        right=0.973,
        bottom=0.205,
        top=0.919,
        height_ratios=(1.23, 1),
        hspace=0.46,
    )
    top = grid[0].subgridspec(1, 2, width_ratios=(1.55, 1), wspace=0.43)
    bottom = grid[1].subgridspec(1, 3, width_ratios=(0.94, 1.07, 1.0), wspace=0.59)
    a, b = [fig.add_subplot(top[0, j]) for j in range(2)]
    c, d, e = [fig.add_subplot(bottom[0, j]) for j in range(3)]
    data = [r for r in db.districts if r["overlap2"] == "True"]
    size = len(data)
    get = lambda setting, name: db.get("D2", setting, name.removeprefix("incl"))
    r = [get("main", col) for col in ("pp_cover24", "pp_load24", "ppS24")]
    loss, gain, net = vals(r, "beta")
    style_axes(a)
    panel(a, "a", "独授份额变化的对称分解", size)
    ref(a, vertical=False)
    a.bar(
        [0, 1, 2],
        [loss, gain, net],
        bottom=[0, loss, 0],
        width=0.57,
        color=[RUST, TEAL, INK],
        zorder=2,
    )
    a.plot([0.29, 0.71], [loss, loss], ls=(0, (3, 2)), c=ZERO, lw=0.85)
    a.plot([1.29, 1.71], [net, net], ls=(0, (3, 2)), c=ZERO, lw=0.85)
    for j, (rr, base) in enumerate(zip(r, [0, loss, 0])):
        interval(
            a, rr, j + 0.37, [RUST, TEAL, INK][j], "D", horizontal=False, offset=base
        )
    for j, (v, y) in enumerate(zip([loss, gain, net], [-4.5, loss + gain / 2, -3.25])):
        a.text(
            j,
            y,
            fnum(v, 2, True),
            ha="center",
            va="center",
            fontsize=9.0,
            color="white",
            fontweight="bold",
        )
    a.set_xticks([0, 1, 2], ["班次占比贡献", "相对班均量贡献", "份额净变化"])
    a.set_xlim(-0.55, 2.55)
    a.set_ylim(-15.7, 3.5)
    ylabel(a, "独授份额变化（百分点）")
    shares = [vals(data, k).mean() for k in ("S22", "S24")]
    note(a, f"{shares[0]:.2f}% → {shares[1]:.2f}%", x=0.04, y=0.97, ha="left")

    style_axes(b)
    panel(b, "b", "各学区修课量与份额", size)
    x, y = vals(data, "gF24"), vals(data, "Y")
    ref(b)
    ref(b, vertical=False)
    groups = [
        (y > 0, TEAL, "^", "份额升"),
        ((y < 0) & (x < 0), BLUE, "s", "两者降"),
        ((y < 0) & (x > 0), RUST, "o", "修课量升、份额降"),
    ]
    for mask, col, mark, label in groups:
        b.scatter(
            x[mask],
            y[mask],
            s=15,
            marker=mark,
            facecolors=col,
            edgecolors="white",
            lw=0.4,
            alpha=0.88,
            zorder=3,
        )
    handles = [
        key(col, mark, f"{label} {mask.sum()} 区")
        for mask, col, mark, label in groups[::-1]
    ]
    legend(b, handles, loc="lower right")
    xlabel(b, "独授修课量增速（对数点）")
    ylabel(b, "独授份额变化（百分点）")

    grouped = [
        [get("main", r1), get("main", r2)]
        for r1, r2 in (("gQ24", "gN24"), ("gF24", "gT24"))
    ]
    pair_plot(
        c,
        grouped,
        ["班次", "修课量"],
        (RUST, GREY),
        ("o", "s"),
        (0, 40),
        [0, 10, 20, 30, 40],
    )
    panel(c, "c", "独授与全部", size)
    xlabel(c, LOG)
    legend(
        c,
        [key(RUST, "o", "独授"), key(GREY, "s", "全部", hollow=True)],
        loc="center",
        bbox_to_anchor=(0.205, 0.095),
        bbox_transform=fig.transFigure,
        ncol=2,
    )

    settings = ["main", "ST", "all", "inclusive"]
    short = ["主设定", "同算法", "全样本", "含合授"]
    labels = [f"{name} · {n} 区" for name, n in zip(short, [60, 47, 72, 60])]
    interval_axis(d, labels, (-45, 15), [-40, -20, 0])
    panel(d, "d", "两项增速对比")
    for i, setting in enumerate(settings):
        prefix = "incl" if setting == "inclusive" else ""
        for offset, col, mark, name in (
            (-0.20, RUST, "o", "cover24"),
            (0, TEAL, "^", "load24"),
            (0.20, VIOLET, "s", "cmp24"),
        ):
            interval(
                d, get(setting, prefix + name), i + offset, col, mark, hollow=i > 0
            )
    xlabel(d, "增速及差值（对数点）")

    interval_axis(e, ["" for name in labels], (-17, 8), [-15, -10, -5, 0, 5])
    panel(e, "e", "对称分解核查")
    for ax in (d, e):
        for yrow in (1, 3):
            ax.axhspan(yrow - 0.47, yrow + 0.47, color="#f4f7f8", lw=0, zorder=0)
    for i, setting in enumerate(settings):
        prefix = "incl" if setting == "inclusive" else ""
        for offset, col, mark, name in (
            (-0.20, RUST, "o", "pp_cover24"),
            (0, TEAL, "^", "pp_load24"),
            (0.20, INK, "D", "ppS24"),
        ):
            interval(
                e, get(setting, prefix + name), i + offset, col, mark, hollow=i > 0
            )
    xlabel(e, "贡献及净变化（百分点）")
    legend(
        e,
        [
            key(RUST, "o", "班次占比"),
            key(TEAL, "^", "相对班均量"),
            key(VIOLET, "s", "两项增速差"),
            key(INK, "D", "份额净变化"),
        ],
        loc="center",
        bbox_to_anchor=(0.702, 0.095),
        bbox_transform=fig.transFigure,
        ncol=4,
    )
    foot(fig, "2022–23 至 2024–25 学年。须为 95% 置信区间；d、e 共用行顺序。", 0.047)
    foot(
        fig,
        f"班次占比增速与两项增速差的霍尔姆校正 p 值分别为 "
        f"{p_text(float(db.holm['D2a', 'two_sided']))} 和 {p_text(float(db.holm['D2b', 'two_sided']))}。",
    )
    return fig


def hc3_mean_band(x, y, slope):
    design = np.column_stack([np.ones(len(x)), x])
    inverse = np.linalg.inv(design.T @ design)
    fitted = inverse @ design.T @ y
    resid = y - design @ fitted
    leverage = np.einsum("ij,jk,ik->i", design, inverse, design)
    weighted = design * (resid / (1 - leverage))[:, None]
    covariance = inverse @ weighted.T @ weighted @ inverse
    np.testing.assert_allclose(
        [fitted[1], np.sqrt(covariance[1, 1])],
        [num(slope), num(slope, "se")],
        atol=1e-10,
    )
    positions = np.linspace(x.min(), x.max(), 160)
    score = np.column_stack([np.ones(len(positions)), positions])
    mean = score @ fitted
    half = student.ppf(0.975, len(x) - 2) * np.sqrt(
        np.einsum("ij,jk,ik->i", score, covariance, score)
    )
    return positions, mean, half


def staff_pay():
    fig, grid = figure(
        5.77,
        2,
        2,
        left=0.175,
        right=0.964,
        bottom=0.144,
        top=0.92,
        width_ratios=(1, 1),
        height_ratios=(1.32, 1),
        wspace=0.59,
        hspace=0.59,
    )
    a, b, c, d = [
        fig.add_subplot(grid[i, j]) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1))
    ]
    ledger = [r for r in db.districts if r["stock_ok"] == "True"]
    x = vals(ledger, "member_delta")
    definitions = [
        (
            "D3b",
            "stock_delta",
            "全职总人数变化（人）",
            "全职人数与专项净列报",
            "人数斜率（人／专项净列报每增 1 人）",
            TEAL,
            "o",
            "人数关联的稳健性",
            [
                ("clean", "累计记录对账"),
                ("fiscal", "增加财政控制"),
                ("same_use", "支用等于拨款"),
            ],
        ),
        (
            "D3d",
            "diff_regular_units",
            "常规教学工资变化（本区年薪）",
            "常规教学工资与专项净列报",
            "工资斜率（年薪／专项净列报每增 1 人）",
            RUST,
            "s",
            "工资关联的稳健性",
            [
                ("start", "换用硕士起薪"),
                ("reconciled", "两期工资对账"),
                ("same_use", "支用等于拨款"),
            ],
        ),
    ]
    holms = []
    for i, (ax, rob, spec) in enumerate(zip([a, b], [c, d], definitions)):
        ident, var, unit, title, robunit, col, mark, robtitle, settings = spec
        y = vals(ledger, var)
        main = db.get(ident, "main", "slope")
        holms.append(p_text(float(db.holm[ident, "two_sided"]), 4 if i == 0 else 3))
        style_axes(ax)
        panel(ax, "ab"[i], title, len(ledger))
        ref(ax, vertical=False)
        ref(ax)
        coords, mean, half = hc3_mean_band(x, y, main)
        ax.fill_between(coords, mean - half, mean + half, color=col, alpha=0.18, lw=0)
        ax.scatter(
            x,
            y,
            s=15,
            marker=mark,
            facecolors=col,
            edgecolors="white",
            lw=0.45,
            alpha=0.68,
            zorder=3,
        )
        ax.plot(coords, mean, color=col, lw=1.4, zorder=4)
        ax.plot(
            coords,
            y.mean() + coords - x.mean(),
            c=GREY,
            ls=(0, (4, 2)),
            lw=1.0,
            zorder=3,
        )
        ax.set_xlim(float(x.min() - 7), float(x.max() + 8))
        ax.set_ylim(-82, 118)
        ax.set_yticks([-75, -50, -25, 0, 25, 50, 75, 100])
        xlabel(ax, "专项净列报变化（人）")
        ylabel(ax, unit)
        note(ax, "斜率 " + fnum(num(main), 3, True), x=0.04, y=0.96, ha="left")

        robrows = [main] + [db.get(ident, code, "slope") for code, _ in settings]
        labels = ["主设定"] + [k for _, k in settings]
        interval_axis(
            rob,
            [f"{lab} · {r['n']} 区" for lab, r in zip(labels, robrows)],
            (-0.76, 1.15),
            [-0.5, 0, 0.5, 1],
        )
        panel(rob, "cd"[i], robtitle)
        ref(rob, 1, linestyle=(0, (4, 2)), color=GREY, lw=1.0)
        for j, row in enumerate(robrows):
            interval(rob, row, j, col, "D" if j == 0 else mark, hollow=j > 0)
        xlabel(rob, robunit)
    foot(
        fig,
        "2023–24 至 2024–25 财年。虚线为斜率 1；a、b 中虚线通过样本均值。带与须为 95% 置信区间。",
        0.052,
    )
    foot(
        fig,
        f"对斜率 1 的霍尔姆校正 p 值依次为 {holms[0]} 和 {holms[1]}。专项净列报合计 {x.sum():+.0f} 人，全职总人数合计 {vals(ledger, 'stock_delta').sum():+.0f} 人。",
    )
    return fig


def enrollment():
    fig, grid = figure(
        5.40,
        2,
        1,
        left=0.117,
        right=0.963,
        bottom=0.166,
        top=0.912,
        height_ratios=(1.05, 1),
        hspace=0.68,
    )
    top = grid[0].subgridspec(1, 2, width_ratios=(0.96, 1.04), wspace=0.69)
    a, b = [fig.add_subplot(top[0, j]) for j in range(2)]
    c = fig.add_subplot(grid[1])
    get = lambda setting, parameter: db.get("D4l", setting, parameter)
    main = get("main", "difference")
    lower, upper = [num(db.summary, k) for k in ("position_low", "position_high")]
    delta = num(db.summary, "margin")
    style_axes(a)
    panel(a, "a", "事前招生增速与条件斜率", main["n"])
    ref(a, vertical=False)
    for setting, col, mark, line, shade in (
        ("main", TEAL, "o", "-", 0.17),
        ("demand", VIOLET, "s", "--", 0),
    ):
        linear_band(
            a,
            [get(setting, "low"), get(setting, "high")],
            get(setting, "difference"),
            (lower, upper),
            col,
            mark,
            line,
            shade,
        )
    a.set_xticks(
        [lower, upper], [f"第 25 百分位\n{lower:.2f}", f"第 75 百分位\n{upper:.2f}"]
    )
    a.set_xlim(lower - 0.8, upper + 0.8)
    a.set_ylim(-0.52, 0.55)
    xlabel(a, "事前财政实际学生全时当量增速（对数点）")
    ylabel(a, SLOPE)
    legend(
        a,
        [key(TEAL, "o", "主设定", "-"), key(VIOLET, "s", "控制同期增速", "--", True)],
        loc="upper center",
        ncol=2,
    )

    loo = sorted(db.select("D4l", "delete1"), key=lambda r: num(r, "p_tost"))
    worst = loo[-1]
    robust = [main, get("half", "difference"), get("demand", "difference"), worst]
    labels = [
        "主设定",
        "均分合授",
        "控制同期增速",
        f"剔除{DISTRICT_LABELS['Redwoods']}",
    ]
    interval_axis(
        b,
        [f"{k} · {r['n']} 区" for k, r in zip(labels, robust)],
        (-0.53, 0.53),
        [-0.4, -0.2, 0, 0.2, 0.4],
        False,
    )
    panel(b, "b", "高位减低位斜率差")
    margins(b, delta)
    for j, row in enumerate(robust):
        interval(
            b,
            row,
            j,
            TEAL if j == 0 else GREY,
            "D" if j == 0 else "o",
            True,
            hollow=j > 0,
        )
    note(b, f"主差值 {fnum(num(main), 4, True)}", x=0.875, y=0.96)
    xlabel(b, DIFF)

    style_axes(c)
    panel(c, "c", "逐区剔除的影响", loo[0]["n"])
    margins(c, delta, False)
    ranks = np.arange(1, len(loo) + 1)
    c.vlines(
        ranks, vals(loo, "lo95"), vals(loo, "hi95"), color="#aeb9c1", lw=0.7, zorder=2
    )
    c.vlines(ranks, vals(loo, "lo90"), vals(loo, "hi90"), color=BLUE, lw=1.1, zorder=3)
    c.plot(ranks, vals(loo, "beta"), ".", color=INK, ms=3.4, ls="none", zorder=4)
    interval(c, worst, len(loo), RUST, "D", True, horizontal=False)
    c.set_xlim(-0.5, len(loo) + 2)
    c.set_ylim(-0.51, 0.51)
    c.set_yticks([-0.4, -0.2, 0, 0.2, 0.4])
    c.set_xticks([1, 10, 20, 30, 40, 50, 60])
    xlabel(c, "剔除设定（按等效原始 p 由小到大排序）")
    ylabel(c, DIFF)
    note(
        c,
        f"{DISTRICT_LABELS['Redwoods']}  ·  最大等效 p = {p_text(num(worst, 'p_tost'), 4)}",
        y=0.83,
    )
    foot(
        fig,
        "每百万美元多 1 项聘任。主口径为 2022–23 至 2023–24 学年独授份额变化。",
        0.073,
    )
    foot(
        fig,
        f"a 为主模型点态 95% 区间。b、c 粗线 90%、细线 95%。等效界限 ±{delta:.4f} 个百分点。",
        0.048,
    )
    foot(
        fig,
        f"主差值等效检验和差值为零的检验，霍尔姆校正 p 值分别为 {float(db.holm['D4l', 'tost']):.5f} 和 {float(db.holm['D4l', 'nonzero']):g}。",
    )
    return fig


def support_influence():
    fig, grid = figure(
        5.4,
        2,
        1,
        left=0.102,
        right=0.959,
        bottom=0.143,
        top=0.913,
        height_ratios=(1.23, 1),
        hspace=0.57,
    )
    top = grid[0].subgridspec(1, 2, width_ratios=(1.57, 1), wspace=0.54)
    a, b = [fig.add_subplot(top[0, j]) for j in range(2)]
    c = fig.add_subplot(grid[1])
    data = [r for r in db.districts if r["complete"] == "True"]
    s = db.summary
    lo, hi = [num(s, k) for k in ("common_min", "common_max")]
    style_axes(a)
    panel(a, "a", "配额余量与共同聘任强度范围", len(data))
    broad = a.inset_axes([0.375, 0.74, 0.34, 0.23], zorder=9)
    style_axes(broad, grid=None)
    broad.spines[["right", "top"]].set_visible(True)
    broad.tick_params(labelsize=5.8, pad=1)
    broad.set_xticks([0, 160])
    broad.set_yticks([0, 400])
    broad.set_xlim(-9, 177)
    broad.set_ylim(-25, 421)
    broad.text(
        0.18,
        0.80,
        "全部明报",
        transform=broad.transAxes,
        fontsize=5.9,
        va="top",
        color=INK,
    )
    for ax in (a, broad):
        ax.axvspan(lo, hi, color=PALE, lw=0)
        for x in (lo, hi):
            ref(ax, x, linestyle=(0, (3, 2)), color=TEAL)
        ref(ax, num(s, "g_hi") * 10, False, (0, (4, 3)), GREY)
    groups = [
        (
            [
                r
                for r in data
                if r["overlap2"] == "True" and r["sw24"] in ("0", "False")
            ],
            TEAL,
            "o",
            "口径不变",
        ),
        (
            [r for r in data if r["overlap2"] == "True" and r["sw24"] in ("1", "True")],
            RUST,
            "^",
            "口径变更",
        ),
        ([r for r in data if r["overlap2"] == "False"], GREY, "s", "范围外"),
    ]
    assert [len(g[0]) for g in groups] == [47, 13, 5]
    for rows, col, mark, label in groups:
        for ax, size in ((a, 18), (broad, 7)):
            ax.scatter(
                vals(rows, "X"),
                10 * vals(rows, "G"),
                s=size,
                marker=mark,
                facecolors=col,
                edgecolors="white",
                lw=0.4,
                alpha=0.85,
                zorder=3,
            )
    a.set_xlim(-0.7, 21.5)
    a.set_ylim(-12, 146)
    a.set_xticks([0, 5, 10, 15, 20])
    a.set_yticks([0, 25, 50, 75, 100, 125])
    legend(
        a,
        [
            key(col, mark, f"{label} {len(rows)} 区")
            for rows, col, mark, label in groups
        ],
        loc="upper left",
        bbox_to_anchor=(0, 0.98),
    )
    tahoe = only([r for r in data if r["district"] == "Lake Tahoe"])
    a.annotate(
        DISTRICT_LABELS[tahoe["district"]],
        (num(tahoe, "X"), 10 * num(tahoe, "G")),
        xytext=(28, 4),
        textcoords="offset points",
        color=INK,
        fontsize=6.2,
        ha="left",
        arrowprops=dict(arrowstyle="-", color=ZERO, lw=0.55, shrinkA=2, shrinkB=3),
    )
    xlabel(a, HIRE)
    ylabel(a, "2022 年秋配额余量（%）")

    influence = sorted(
        [r for r in db.districts if r["overlap2"] == "True"],
        key=lambda r: num(r, "xg_information"),
        reverse=True,
    )
    largest = influence[:6]
    interval_axis(
        b,
        [DISTRICT_LABELS[r["district"]] for r in largest],
        (0, 35),
        [0, 10, 20, 30],
        False,
    )
    panel(b, "b", "交互项信息集中度", len(influence))
    v = 100 * vals(largest, "xg_information")
    b.barh(
        np.arange(len(v)),
        v,
        color=[TEAL] + [BLUE] * (len(v) - 1),
        height=0.54,
        zorder=2,
    )
    for j, value in enumerate(v):
        b.text(value + 0.6, j, f"{value:.1f}", color=INK, fontsize=7, va="center")
    xlabel(b, "残差化交互项信息占比（%）")

    style_axes(c)
    panel(c, "c", "逐区剔除后距零最远的 90% 区间端点", 59)
    checks = [
        (db.select("O", "delete1"), TEAL, "o", "10 个百分点对比", "-"),
        (
            db.select("D1c", "delete1", weight="0"),
            BLUE,
            "^",
            "代表余量 · 合授 0%",
            "--",
        ),
        (
            db.select("D1c", "delete1", weight="1"),
            VIOLET,
            "s",
            "代表余量 · 合授 100%",
            ":",
        ),
    ]
    bound = num(db.summary, "margin")
    ref(c, bound, False, (0, (3, 2)), TEAL, 0.9)
    for rows, col, marker, label, ls in checks:
        assert len(rows) == 60
        order = sorted(rows, key=lambda r: num(r, "p_tost"))
        y = np.maximum(np.abs(vals(order, "lo90")), np.abs(vals(order, "hi90")))
        rank = np.arange(1, len(order) + 1)
        c.plot(
            rank,
            y,
            color=col,
            lw=1.1,
            ls=ls,
            marker=marker,
            ms=3.1,
            markevery=[0, 14, 29, 44, 59],
            zorder=3,
        )
    c.set_ylim(0, 0.525)
    c.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    c.set_xlim(-1, 62)
    c.set_xticks([1, 10, 20, 30, 40, 50, 60])
    xlabel(c, "剔除设定（每条线各按等效原始 p 排序）")
    ylabel(c, "最大绝对端点（百分点）")
    legend(
        c,
        [key(col, mark, label, ls) for _, col, mark, label, ls in checks],
        loc="upper left",
        ncol=3,
    )
    foot(
        fig,
        f"a 的插图显示全部明报学区。竖虚线为共同范围，横虚线为余量中位数 {num(s, 'g_hi') * 10:.2f}%。",
        0.048,
    )
    foot(
        fig,
        f"c 横虚线为等效界限 {bound:.4f} 个百分点。三条曲线的最大等效 p 均对应剔除{DISTRICT_LABELS['Lake Tahoe']}。",
    )
    return fig


def main():
    global db
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--format", choices=["pdf", "svg", "png"], default="pdf")
    parser.add_argument("--dpi", type=int, default=600)
    args = parser.parse_args()
    db = Results(args.fresh)
    # The published callouts identify the most adverse deletions.
    for ident, w, code in [
        ("O", 0, "220"),
        ("D1c", 0, "220"),
        ("D1c", 1, "220"),
        ("D4l", None, "160"),
    ]:
        assert db.get(ident, "delete1", weight=w)["omit"] == code
    plt.style.use(str(Path(__file__).with_name("paperfig.mplstyle")))
    for font_file in font_manager.findSystemFonts():
        if Path(font_file).name in ("NotoSansSC-Regular.ttf", "NotoSansSC-Bold.ttf"):
            font_manager.fontManager.addfont(font_file)
    font_manager.findfont("Noto Sans SC", fallback_to_default=False)
    # Shared localization and fixed sheet geometry for every vector and raster render.
    with mpl.rc_context(
        {
            "font.family": ["Noto Sans SC", "DejaVu Sans"],
            "savefig.bbox": None,
            "svg.hashsalt": "faculty-finance-figures",
            "axes.labelsize": 7.8,
        }
    ):
        out = BUILD / "figures"
        out.mkdir(exist_ok=True)
        for name, draw in [
            ("fig1_quota", quota),
            ("fig2_decomposition", decomposition),
            ("fig3_staff_pay", staff_pay),
            ("fig4_enrollment", enrollment),
            ("figS1_support_influence", support_influence),
        ]:
            fig = draw()
            path = out / (name + "." + args.format)
            fig.savefig(path, dpi=args.dpi)
            plt.close(fig)
            print(path.name)


if __name__ == "__main__":
    main()
