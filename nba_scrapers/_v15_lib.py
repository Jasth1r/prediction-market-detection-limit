# -*- coding: utf-8 -*-
"""Shared machinery for the v1.5 analyses (the revisions that followed a referee-style read of v1.4).

  infer()        cluster inference for a mean: CR0 / CR1 / jackknife standard errors, wild cluster
                 bootstrap-t P values (Rademacher, Webb; the same draws as _w8_h234.cluster_infer, so P
                 values are reproduced to within one draw in 10,000: with 15 clusters a draw can repeat
                 the observed sign pattern and tie with the observed statistic, and rounding decides the
                 tie), the confidence interval obtained by INVERTING that test,
                 the percentile cluster interval (kept only for comparison with v1.4), the minimum
                 detectable effect on the CR1 standard error with a range for its own sampling error,
                 and the effective number of clusters under no and under full within-cluster correlation
  load()         the in-play ticks of a tree with series labels, the play-by-play, the games
  Bench          the benchmark ladder of _v13_model_ladder.py as fitted objects that can be applied to any
                 game state (ticks, game-clock marks, fixed horizons)
  clock_marks()  the wall-clock time at which the game clock passed given marks, with the score then
  price_at()     the last trade price at or before given wall-clock times

Nothing here writes to data/models or to an existing tree.
"""
import os, sys, warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
SCR = ROOT / "nba_scrapers"
MODELS = ROOT / "data/models"
PY = os.environ.get("PMKT_PY", "/Users/jkb/Desktop/haifeng_2/poly_data/.venv/bin/python")
MAIN = "data/w5_v15"
B = 9999
WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(.5), np.sqrt(.5), 1.0, np.sqrt(1.5)])
sys.path.insert(0, str(SCR))


def series_key(slug):
    p = slug.split("-")
    return "-".join(sorted([p[1], p[2]]))


# ------------------------------------------------------------------------------------------------ inference
def csums(a, cid):
    """Cluster sums and sizes of a (NaN dropped), clusters in sorted label order."""
    a = np.asarray(a, float); cid = np.asarray(cid)
    keep = ~np.isnan(a)
    a, cid = a[keep], cid[keep]
    order = np.argsort(cid, kind="stable")
    a, cid = a[order], cid[order]
    idx = np.flatnonzero(np.r_[True, cid[1:] != cid[:-1]])
    return np.add.reduceat(a, idx), np.diff(np.r_[idx, len(a)]).astype(float), cid[idx]


def _tstats(Sw, nsz, n):
    mb = Sw.sum(axis=1) / n
    sb = np.sqrt(((Sw - np.outer(mb, nsz)) ** 2).sum(axis=1)) / n
    return np.where(sb > 0, mb / sb, np.nan)


def mde_mult(G, power=0.80):
    return float(stats.t.ppf(.975, G - 1) + stats.t.ppf(power, G - 1))


def infer_sums(S, nsz, B_=B, seed=42, null=0.0, label=""):
    """All inference for mean = S.sum()/nsz.sum() from cluster sums S and sizes nsz."""
    S, nsz = np.asarray(S, float), np.asarray(nsz, float)
    n, G = nsz.sum(), len(S)
    abar = S.sum() / n
    dev = S - nsz * abar
    se0 = np.sqrt((dev ** 2).sum()) / n
    se1 = se0 * np.sqrt(G / (G - 1))                                   # CR1: the finite-cluster factor of most software
    loo = (S.sum() - S) / (n - nsz)                                    # leave-one-cluster-out estimates
    sejk = np.sqrt((G - 1) / G * ((loo - loo.mean()) ** 2).sum())      # cluster jackknife (CR3-type)
    t_obs = lambda b0: (abar - b0) / se0

    rng = np.random.default_rng(seed)
    draw = rng.integers(0, G, size=(B_, G))                            # pairs cluster bootstrap (same draws as cluster_infer)
    means = S[draw].sum(axis=1) / nsz[draw].sum(axis=1)
    ci_pct = [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]
    nb = nsz[draw]; Sb = S[draw]; Nb = nb.sum(axis=1)
    se_b = np.sqrt(((Sb - nb * (Sb.sum(axis=1) / Nb)[:, None]) ** 2).sum(axis=1)) / Nb * np.sqrt(G / (G - 1))

    W = {"rad": np.random.default_rng(seed + 1).choice([-1.0, 1.0], size=(B_, G)), "webb": np.random.default_rng(seed + 2).choice(WEBB, size=(B_, G))}

    def p_at(b0, kind="rad"):
        tb = _tstats(W[kind] * (S - nsz * b0), nsz, n)                 # null imposed: restricted residual sums
        return (1 + int(np.nansum(np.abs(tb) >= abs(t_obs(b0))))) / (B_ + 1)

    def endpoint(sign):                                                # the null value at which the test stops rejecting at 5%
        inside, outside = abar, abar + sign * 12 * se0
        if p_at(outside) >= 0.05:
            return float("nan")
        for _ in range(60):
            mid = 0.5 * (inside + outside)
            if p_at(mid) >= 0.05: inside = mid
            else: outside = mid
        return float(inside)

    mult = mde_mult(G)
    chi = lambda q: np.sqrt((G - 1) / stats.chi2.ppf(q, G - 1))        # normal-theory range of an SE with G-1 degrees of freedom
    return {"label": label, "n": int(n), "G": int(G), "effect": float(abar),
            "G_eff": float(n ** 2 / (nsz ** 2).sum()), "G_eff_rho1": float((nsz ** 2).sum() ** 2 / (nsz ** 4).sum()),
            "SE_cr0": float(se0), "SE": float(se1), "SE_jack": float(sejk), "t": float((abar - null) / se1),
            "p_rad": p_at(null, "rad"), "p_webb": p_at(null, "webb"),
            "ci_wcb": [endpoint(-1), endpoint(+1)], "ci_pct": ci_pct,
            "MDE80": float(mult * se1), "MDE80_cr0": float(mult * se0), "MDE80_jack": float(mult * sejk), "mde_mult": mult,
            "MDE80_range_chi2": [float(mult * se1 * chi(.975)), float(mult * se1 * chi(.025))],
            "MDE80_range_boot": [float(mult * np.percentile(se_b, 2.5)), float(mult * np.percentile(se_b, 97.5))],
            "effect_over_mde": float((abar - null) / (mult * se1)),
            "clusters_for_80": clusters_for_power(G, se1, abs(abar - null))}


def clusters_for_power(G, se, effect, power=0.80):
    """Clusters at which a design of this kind reaches the given power for a true effect of the given size, if the standard
    error falls with the square root of the number of clusters. The t multiplier is that of the new design, not of this one."""
    if not effect > 0:
        return float("inf")
    g = 1e6
    for _ in range(200):
        g_new = max(3.0, G * (mde_mult(max(g, 3.0), power) * se / effect) ** 2)
        if abs(g_new - g) < 1e-9:
            break
        g = 0.5 * (g + g_new)
    return float(g)


def infer(a, cid, B_=B, seed=42, null=0.0, label=""):
    S, nsz, _ = csums(a, cid)
    return infer_sums(S, nsz, B_, seed, null, label)


def two_group(a_vals, a_cl, b_vals, b_cl):
    """Per-observation contributions whose mean equals mean(A) - mean(B) (as in _w8_h234)."""
    a_vals, b_vals = np.asarray(a_vals, float), np.asarray(b_vals, float)
    N = len(a_vals) + len(b_vals)
    return np.r_[a_vals * N / len(a_vals), -b_vals * N / len(b_vals)], np.r_[np.asarray(a_cl), np.asarray(b_cl)]


def wcb_ols(y, x, Z, cl, seed=42, B_=B):
    """Coefficient on x in y ~ x + Z: CR1 cluster-robust SE, wild cluster bootstrap-t P (null imposed, Rademacher/Webb)."""
    y, x, Z, cl = np.asarray(y, float), np.asarray(x, float), np.asarray(Z, float), np.asarray(cl)
    proj = lambda M, v: v - M @ np.linalg.lstsq(M, v, rcond=None)[0]
    xt, yt = proj(Z, x), proj(Z, y)
    sxx = (xt ** 2).sum()
    beta = (xt * yt).sum() / sxx
    order = np.argsort(cl, kind="stable")
    idx = np.flatnonzero(np.r_[True, cl[order][1:] != cl[order][:-1]])
    G = len(idx)
    csum = lambda v: np.add.reduceat(v[order], idx, axis=0)
    se0 = np.sqrt((csum(xt * (yt - beta * xt)) ** 2).sum()) / sxx
    t_obs = beta / se0
    gid = np.empty(len(cl), int); gid[order] = np.repeat(np.arange(G), np.diff(np.r_[idx, len(cl)]))
    PZ = np.linalg.pinv(Z.T @ Z) @ Z.T
    ps = {}
    for kind, sd, pts in (("rad", seed + 1, np.array([-1.0, 1.0])), ("webb", seed + 2, WEBB)):
        rng, ge = np.random.default_rng(sd), 0
        for lo in range(0, B_, 500):
            nb = min(500, B_ - lo)
            ys = rng.choice(pts, size=(nb, G))[:, gid] * yt
            ys = ys - (ys @ Z) @ PZ
            bs = (ys @ xt) / sxx
            sc = np.add.reduceat(((ys - np.outer(bs, xt)) * xt)[:, order], idx, axis=1)
            ge += int((np.abs(bs / (np.sqrt((sc ** 2).sum(axis=1)) / sxx)) >= abs(t_obs)).sum())
        ps[kind] = (1 + ge) / (B_ + 1)
    se1 = se0 * np.sqrt(G / (G - 1))
    return {"beta": float(beta), "SE": float(se1), "SE_cr0": float(se0), "t": float(beta / se1), "p_rad": ps["rad"], "p_webb": ps["webb"],
            "G": int(G), "n": int(len(y)), "MDE80": float(mde_mult(G) * se1)}


# ------------------------------------------------------------------------------------------------ data
def load(tree=MAIN):
    T = ROOT / tree
    ip = pd.read_parquet(T / "inplay_subset.parquet")
    pg = pd.read_parquet(T / "playoff_games.parquet")
    pg["series"] = pg["market_slug"].map(series_key)
    g2s = dict(zip(pg["game_id"], pg["series"]))
    ip["series"] = ip["game_id"].map(g2s)
    pbp = pd.read_parquet(T / "playoff_pbp.parquet")
    pbp["event_ts"] = pd.to_datetime(pbp["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")
    pbp["seq_int"] = pd.to_numeric(pbp["sequence_number"], errors="coerce")
    pbp = pbp.sort_values(["game_id", "event_ts", "seq_int"], kind="stable").reset_index(drop=True)
    pbp["score_diff"] = pd.to_numeric(pbp["home_score"]) - pd.to_numeric(pbp["away_score"])
    return ip, pg, pbp, g2s


def events(tree=MAIN):
    """Scoring events with their labels, wall-clock second, points and a free-throw flag."""
    ev = pd.read_parquet(ROOT / tree / "events_with_labels.parquet")
    ev = ev[ev["is_scoring"]].copy()
    ev["event_ts"] = pd.to_datetime(ev["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")
    ev["pts"] = (ev["score_diff_after"] - ev["score_diff_before"]).abs()
    ev["sgn"] = np.sign(ev["score_diff_after"] - ev["score_diff_before"])
    ev["is_ft"] = ev["event_type_text"].str.startswith("Free Throw", na=False)
    return ev


class Bench:
    """The benchmark ladder as fitted objects. predict(key, frame) needs score_diff, seconds_remaining, elo_diff."""
    KEYS = ("elo", "nogame", "v1", "v2", "stern", "stern2", "gbm")
    COLS = {"elo": ["elo_diff"], "nogame": ["score_diff", "seconds_remaining"], "stern": ["lead_over_sqrt_t", "elo_diff"],
            "stern2": ["lead_over_sqrt_t", "elo_x_sqrt_t"], "gbm": ["score_diff", "seconds_remaining", "elo_diff"]}

    def __init__(self):
        import _v13_model_ladder as L
        self.L, self._m = L, {}
        panel = pd.read_parquet(MODELS / "training_panel.parquet")
        panel["game_id"] = panel["game_id"].astype(str)
        test_ids = set(pd.read_parquet(ROOT / "data/espn/historical_pbp_2024-25.parquet", columns=["game_id"])["game_id"].astype(str))
        self.train = panel[~panel["game_id"].isin(test_ids)]
        self.panel = panel

    def model(self, key):
        if key not in self._m:
            if key == "v1":
                self._m[key] = joblib.load(MODELS / "nba_wp_model.pkl")
            elif key == "v2":
                self._m[key] = joblib.load(MODELS / "nba_wp_model_v2_interaction.pkl")
            elif key == "gbm":
                from sklearn.ensemble import HistGradientBoostingClassifier
                self._m[key] = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, max_leaf_nodes=31, random_state=0).fit(
                    self.L.feats(self.train)[self.COLS[key]], self.train["y"].to_numpy())
            else:
                self._m[key] = self.L.logit(self.COLS[key], self.L.feats(self.train), self.train["y"].to_numpy())
        return self._m[key]

    def predict(self, key, d):
        m = self.model(key)
        if key == "v1":
            return m.predict_proba(self.L.v2_cols(d)[["score_diff", "seconds_remaining", "elo_diff", "home"]])[:, 1]
        if key == "v2":
            c2 = getattr(m, "feature_names_in_", None)
            if c2 is None:
                c2 = m.steps[0][1].feature_names_in_
            return m.predict_proba(self.L.v2_cols(d)[list(c2)])[:, 1]
        return m.predict_proba(self.L.feats(d)[self.COLS[key]])[:, 1]


def price_at(joint, q, tcol="t"):
    """Last trade price at or before q[tcol] for q[game_id]; adds market_p and stale_s (seconds since that trade)."""
    j = joint[["game_id", "timestamp_utc", "market_p"]].sort_values("timestamp_utc", kind="stable")
    q = q.copy(); q["_i"] = np.arange(len(q)); q["_t"] = q[tcol].astype("int64")
    m = pd.merge_asof(q.sort_values("_t", kind="stable"), j, left_on="_t", right_on="timestamp_utc", by="game_id", direction="backward").sort_values("_i")
    q["market_p"] = m["market_p"].to_numpy(); q["stale_s"] = (m["_t"] - m["timestamp_utc"]).to_numpy()
    return q.drop(columns=["_i", "_t"])


def clock_marks(pbp, marks):
    """Regulation only. For each game and each mark m (seconds remaining), the wall-clock second at which the game clock
    passed m and the score at that moment. The clock is live just before the event that first shows a clock below m,
    so it passed m (m - that event's clock) seconds before it, and not before the previous event."""
    rows = []
    marks = np.asarray(sorted(marks, reverse=True), float)
    for gid, g in pbp[pbp["period"] <= 4].groupby("game_id", sort=False):
        c = np.minimum.accumulate(g["seconds_remaining"].to_numpy(float))      # a non-increasing clock in time order
        ts, sd = g["event_ts"].to_numpy(), g["score_diff"].to_numpy(float)
        j = np.searchsorted(-c, -marks, side="right")                          # first event whose clock is below the mark
        ok = (j > 0) & (j < len(c))
        jj = j[ok]
        t = np.maximum(ts[jj - 1], ts[jj] - (marks[ok] - c[jj]))
        rows.append(pd.DataFrame({"game_id": gid, "mark": marks[ok], "t": t.astype("int64"), "score_diff": sd[jj - 1], "seconds_remaining": marks[ok]}))
    return pd.concat(rows, ignore_index=True)


def break_marks(pbp):
    """The end of each of the three regulation breaks: the second before the first event of periods 2, 3 and 4,
    with the score and clock that held throughout the break."""
    rows = []
    for gid, g in pbp.groupby("game_id", sort=False):
        for p in (2, 3, 4):
            nxt, cur = g[g["period"] == p], g[g["period"] == p - 1]
            if len(nxt) and len(cur):
                rows.append({"game_id": gid, "mark": float((5 - p) * 720), "t": int(nxt["event_ts"].iloc[0]) - 1,
                             "score_diff": float(cur["score_diff"].iloc[-1]), "seconds_remaining": float((5 - p) * 720),
                             "break_s": int(nxt["event_ts"].iloc[0] - cur["event_ts"].iloc[-1])})
    return pd.DataFrame(rows)
