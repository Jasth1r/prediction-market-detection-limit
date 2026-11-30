"""Re-implementation of the W8 cluster-inference layer (the original scripts and
data/w8/ are not on this machine).

Method is taken verbatim from the paper's Section 4.3:
  * estimand  a_i = (model_p_i - y)^2 - (market_p_i - y)^2 ; beta = E[a]
  * cluster-robust SE (CR0) for a mean:
        SE = sqrt( sum_g ( sum_{i in g} (a_i - abar) )^2 ) / n
  * percentile cluster bootstrap for the interval (resample whole clusters with
    replacement, B draws)
  * wild cluster bootstrap-t: impose the null, re-sign whole clusters of the
    restricted residuals, refer the observed cluster-robust t to the resulting
    distribution, p = (1 + #{|t*| >= |t_obs|}) / (B + 1); Rademacher and Webb
    six-point weights reported in parallel
  * Herfindahl effective cluster count (sum n)^2 / sum n^2
  * MDE(0.80) = (t_{.975,G-1} + t_{.80,G-1}) * SE_cluster

Under H0: beta = 0 the restricted residual of a mean is a_i itself, so the whole
bootstrap reduces to per-cluster sums S_g and sizes n_g — hence the vectorised form
below, which runs B = 9,999 in seconds rather than hours.

Validation gate: the ORIGINAL sample must reproduce the paper's Table 4 before any
merged number is reported.

Usage:
  poly_data/.venv/bin/python nba_scrapers/_w8_reimpl.py [--B 9999] [--seed 42]
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path("/Users/jkb/Desktop/haifeng_2")
MODELS = ROOT / "data/models"
OUT = ROOT / "data/w5_v1merged"
FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]

SAMPLES = {
    "original": (ROOT / "data/w5/inplay_subset.parquet", ROOT / "data/espn/playoff_games.parquet"),
    "v1_merged": (OUT / "inplay_subset.parquet", OUT / "playoff_games.parquet"),
}


def series_key(slug):
    p = slug.split("-")
    return "-".join(sorted([p[1], p[2]]))


def cluster_stats(a, cid):
    """Per-cluster sums and sizes, plus the CR0 SE and t for the mean."""
    order = np.argsort(cid, kind="stable")
    a, cid = a[order], cid[order]
    idx = np.flatnonzero(np.r_[True, cid[1:] != cid[:-1]])
    S = np.add.reduceat(a, idx)
    nsz = np.diff(np.r_[idx, len(a)]).astype(float)
    n = len(a)
    abar = a.sum() / n
    dev = S - nsz * abar                      # sum_{i in g} (a_i - abar)
    se = np.sqrt((dev ** 2).sum()) / n
    return S, nsz, abar, se, abar / se if se > 0 else np.nan


def wcb_t(S, nsz, t_obs, B, rng, weights="rademacher"):
    """Wild cluster bootstrap-t under H0: beta = 0 (restricted residual = a_i)."""
    G = len(S)
    if weights == "rademacher":
        w = rng.choice([-1.0, 1.0], size=(B, G))
    else:  # Webb six-point
        pts = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
        w = rng.choice(pts, size=(B, G))
    n = nsz.sum()
    Sw = w * S                                 # re-signed cluster sums
    mean_b = Sw.sum(axis=1) / n
    dev_b = Sw - np.outer(mean_b, nsz)         # sum_{i in g} (a*_i - abar*)
    se_b = np.sqrt((dev_b ** 2).sum(axis=1)) / n
    t_b = np.where(se_b > 0, mean_b / se_b, np.nan)
    return (1 + int(np.sum(np.abs(t_b) >= abs(t_obs)))) / (B + 1)


def pct_cluster_ci(S, nsz, B, rng):
    """Percentile bootstrap over whole clusters."""
    G = len(S)
    draw = rng.integers(0, G, size=(B, G))
    means = S[draw].sum(axis=1) / nsz[draw].sum(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def flat_ci(a, B, rng):
    n = len(a)
    means = np.array([a[rng.integers(0, n, n)].mean() for _ in range(B)])
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def load(tag, model_pkl=None):
    ip_path, pg_path = SAMPLES[tag]
    ip = pd.read_parquet(ip_path)
    pg = pd.read_parquet(pg_path)[["game_id", "market_slug"]]
    d = ip.merge(pg, on="game_id", how="left")
    y = d["home_wins_final"].to_numpy(float)
    model_p = d["model_p"].to_numpy(float)
    if model_pkl is not None:                  # v2 counterfactual: re-predict
        m = joblib.load(model_pkl)
        X = d[["score_diff", "seconds_remaining", "elo_diff"]].copy()
        X["home"] = 1
        # the fitted v2 pipeline names its interaction column 'sd_x_secrem'
        X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
        cols = getattr(m, "feature_names_in_", None)
        if cols is None:
            cols = getattr(m.steps[0][1], "feature_names_in_", None)
        if cols is not None:
            X = X[list(cols)]
        model_p = m.predict_proba(X)[:, 1]
    a = (model_p - y) ** 2 - (d["market_p"].to_numpy(float) - y) ** 2
    return a, d["game_id"].to_numpy(), d["market_slug"].map(series_key).to_numpy()


def analyse(tag, B, seed, model_pkl=None, label=None):
    a, gid, sid = load(tag, model_pkl)
    rng = np.random.default_rng(seed)
    n = len(a)
    res = {"label": label or tag, "ticks": int(n), "effect": float(a.mean())}
    lo, hi = flat_ci(a, min(B, 2000), rng)
    res["tick"] = {"G": n, "G_eff": n, "ci": [lo, hi], "width": hi - lo}
    for lvl, cid in (("game", gid), ("series", sid)):
        S, nsz, abar, se, t_obs = cluster_stats(a, cid)
        G = len(S)
        geff = float(nsz.sum() ** 2 / (nsz ** 2).sum())
        clo, chi = pct_cluster_ci(S, nsz, B, rng)
        p_rad = wcb_t(S, nsz, t_obs, B, np.random.default_rng(seed + 1), "rademacher")
        p_webb = wcb_t(S, nsz, t_obs, B, np.random.default_rng(seed + 2), "webb")
        mde = (stats.t.ppf(.975, G - 1) + stats.t.ppf(.80, G - 1)) * se
        res[lvl] = {"G": int(G), "G_eff": round(geff, 2), "SE": float(se), "t_obs": float(t_obs),
                    "ci": [clo, chi], "width": chi - clo, "width_x_tick": (chi - clo) / res["tick"]["width"],
                    "excludes_0": bool(clo > 0 or chi < 0),
                    "p_rademacher": p_rad, "p_webb": p_webb,
                    "MDE80": float(mde), "effect_over_mde": float(abar / mde)}
    return res


def show(r):
    print(f"\n=== {r['label']} ===")
    print(f"ticks {r['ticks']:,}   effect {r['effect']:+.6f}")
    t = r["tick"]
    print(f"  tick    CI [{t['ci'][0]:+.5f}, {t['ci'][1]:+.5f}]  width {t['width']:.5f}  x1.0")
    for lvl in ("game", "series"):
        x = r[lvl]
        print(f"  {lvl:6s}  G={x['G']:>3d} G_eff={x['G_eff']:>6.2f}  CI [{x['ci'][0]:+.5f}, {x['ci'][1]:+.5f}]"
              f"  x{x['width_x_tick']:.1f}  excl0={'yes' if x['excludes_0'] else 'no ':3s}"
              f"  wcb-t p={x['p_rademacher']:.4f}/{x['p_webb']:.4f}"
              f"  MDE={x['MDE80']:.4f}  eff/MDE={x['effect_over_mde']:.2f}x")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=9999)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    print(f"B = {a.B:,}   seed = {a.seed}")
    print("\n### paper Table 4 (v1, original sample) for validation:")
    print("  tick   CI [+0.01586, +0.01676]  x1.0")
    print("  game   G=54 G_eff=47.25  CI [+0.00026, +0.03212]  x35.4  p=0.0551/0.0528")
    print("  series G=15 G_eff= 9.50  CI [-0.00219, +0.03447]  x40.8  p=0.1182/0.1193   MDE=0.0286  0.57x")

    out = {}
    out["original_v1model"] = analyse("original", a.B, a.seed, label="ORIGINAL sample, v1 model (validation gate)")
    show(out["original_v1model"])
    out["merged_v1model"] = analyse("v1_merged", a.B, a.seed, label="V1-MERGED sample, v1 model")
    show(out["merged_v1model"])

    v2pkl = MODELS / "nba_wp_model_v2_interaction.pkl"
    if v2pkl.exists():
        try:
            out["original_v2model"] = analyse("original", a.B, a.seed, v2pkl, "ORIGINAL sample, v2 counterfactual")
            show(out["original_v2model"])
            out["merged_v2model"] = analyse("v1_merged", a.B, a.seed, v2pkl, "V1-MERGED sample, v2 counterfactual")
            show(out["merged_v2model"])
        except Exception as e:
            print(f"\nv2 counterfactual skipped: {type(e).__name__}: {e}")

    p = OUT / "w8_reimpl_results.json"
    with open(p, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nwrote {p}")
