"""Small-sample district-level regression utilities. No fitting on import."""

import json
import pandas as pd
import numpy as np
from scipy.stats import t as student
from dataclasses import dataclass

BASE = ["S22", "T_w22", "A_m"]


def p_adjust(p):
    """Holm and BH, influence of missing tests handled conservatively as p=1."""
    arr = np.array(p, dtype=float)
    arr[~np.isfinite(arr)] = 1.0
    k = len(arr)
    order = np.argsort(arr, kind="stable")
    ranked = arr[order]
    holm = np.maximum.accumulate(ranked * np.arange(k, 0, -1))
    bh = np.minimum.accumulate((ranked * k / np.arange(1, k + 1))[::-1])[::-1]
    return np.minimum(holm, 1)[np.argsort(order)], np.minimum(bh, 1)[np.argsort(order)]


def tost(b, se, df, delta):
    assert delta > 0
    p_low = student.sf((b + delta) / se, df)
    p_high = student.cdf((b - delta) / se, df)
    return dict(
        delta=delta,
        tost_lo=p_low,
        tost_hi=p_high,
        p_tost=np.maximum(p_low, p_high),
        bound90=abs(b) + student.isf(0.05, df) * se,
        bound95=abs(b) + student.isf(0.025, df) * se,
    )


@dataclass
class Fit:
    frame: pd.DataFrame
    terms: list
    y: str
    coef: np.ndarray
    cov: np.ndarray
    df: int
    hat: np.ndarray
    resid: np.ndarray
    influence: np.ndarray
    r2: float
    weights: np.ndarray

    def contrast(self, weights, delta=None):
        c = np.zeros(len(self.coef))
        if isinstance(weights, str):
            weights = {weights: 1}
        for k, v in weights.items():
            c[self.terms.index(k)] = v
        b = float(c @ self.coef)
        se = float(np.sqrt(c @ self.cov @ c))
        assert se > 0
        n = len(self.frame)
        cl = student.isf(np.array([0.025, 0.05]), self.df) * se
        out = dict(
            n=n,
            k=len(self.coef),
            df=self.df,
            beta=b,
            se=se,
            t=b / se,
            p=2 * student.sf(abs(b / se), self.df),
            lo95=b - cl[0],
            hi95=b + cl[0],
            lo90=b - cl[1],
            hi90=b + cl[1],
            r2=self.r2,
            max_hat=self.hat.max(),
            max_hat_code=self.frame.index[self.hat.argmax()],
        )
        if delta:
            out.update(tost(b, se, self.df, delta))
        return out


def fit(d, y, fields, weight=None):
    d = d.copy()
    if weight is None:
        d["_weight"] = 1.0
    elif isinstance(weight, str):
        d["_weight"] = d[weight]
    else:
        d["_weight"] = weight
    d = d.replace([np.inf, -np.inf], np.nan).dropna(subset=[y, *fields, "_weight"])
    w = d._weight.to_numpy(float)
    assert (w > 0).all()
    design = np.column_stack((np.ones(len(d)), d[fields].to_numpy(float)))
    raw_y = d[y].to_numpy(float)
    x = design * np.sqrt(w)[:, None]
    yv = raw_y * np.sqrt(w)
    n, k = x.shape
    if n <= k + 1 or np.linalg.matrix_rank(x) < k:
        raise ValueError(f"Insufficient rank or sample: {n},{k},{fields}")
    Q, R = np.linalg.qr(x, mode="reduced")
    mapping = np.linalg.solve(R, Q.T)
    b = mapping @ yv
    h = (Q**2).sum(axis=1)
    if h.max() >= 1.0 - 1.0e-9:
        raise ValueError("HC3 undefined, unit leverage")
    resid = raw_y - design @ b
    # A row of influence = beta(full) - beta(without i). HC3 is the sum of outer products.
    influence = mapping.T * (np.sqrt(w) * resid / (1.0 - h))[:, None]
    cov = influence.T @ influence
    r2 = 1 - np.sum(w * resid**2) / np.sum(
        w * (raw_y - np.average(raw_y, weights=w)) ** 2
    )
    return Fit(d, ["intercept"] + fields, y, b, cov, n - k, h, resid, influence, r2, w)


def ct(m, term, null=0.0, delta=None, bm=False):
    """HC3 or HC2+Bell-McCaffrey df. Report both null=0 and requested null tests."""
    q = m.contrast(term)
    c = np.array(
        [
            float(t == term) if isinstance(term, str) else term.get(t, 0.0)
            for t in m.terms
        ]
    )
    if bm:
        X = np.column_stack(
            (np.ones(len(m.frame)), m.frame[m.terms[1:]].to_numpy(float))
        )
        assert (m.weights == 1).all()
        Q, H = np.linalg.qr(X, mode="reduced")
        w = c @ np.linalg.solve(H, Q.T)
        M = np.eye(len(X)) - Q @ Q.T
        w2 = w / np.sqrt(1 - m.hat)
        V = (w2[:, None] * M) * w2[None, :]
        assert np.isclose(np.trace(V), w @ w)
        q.update(se=np.linalg.norm(w2 * m.resid), df=np.trace(V) ** 2 / (V**2).sum())
    b, se, df = map(q.get, ["beta", "se", "df"])
    for lvl, alpha in [(90, 0.05), (95, 0.025)]:
        t = student.isf(alpha, df) * se
        q.update({f"lo{lvl}": b - t, f"hi{lvl}": b + t})
    q.update(
        t=b / se,
        p=2 * student.sf(abs(b / se), df),
        null=null,
        effect=b - null,
        effect_lo95=q["lo95"] - null,
        effect_hi95=q["hi95"] - null,
        p_null=2 * student.sf(abs((b - null) / se), df),
        measure=m.y,
        fields=" ".join(m.terms),
        contrast=json.dumps(dict(zip(m.terms, c.tolist())), separators=(",", ":")),
        inference="HC2_BM" if bm else "HC3",
        codes=" ".join(m.frame.index),
    )
    if delta:
        q.update(tost(b, se, df, delta))
    return q


def matrices(m):
    assert np.all(m.weights == 1)
    x = np.column_stack((np.ones(len(m.frame)), m.frame[m.terms[1:]].to_numpy(float)))
    y = m.frame[m.y].to_numpy(float)
    j = m.terms.index("xg")
    q, r = np.linalg.qr(x, mode="reduced")
    w = np.linalg.solve(r, q.T)[j, :]
    M = np.eye(len(x)) - q @ q.T
    assert np.isclose(w @ y, m.coef[j])
    return x, y, j, w, M


def diagnostic(m):
    x, y, j, w, M = matrices(m)
    d = m.frame.copy()
    return pd.Series(w**2 / np.sum(w**2), index=d.index)


def paired(a, f):
    v = a[f].dropna()
    n = len(v)
    b = v.mean()
    se = v.std() / np.sqrt(n)
    p = 2 * student.sf(abs(b / se), n - 1)
    h = student.isf(0.025, n - 1) * se
    return dict(n=n, beta=b, se=se, lo95=b - h, hi95=b + h, p=p, df=n - 1)
