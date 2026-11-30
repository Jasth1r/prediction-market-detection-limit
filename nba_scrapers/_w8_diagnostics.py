"""Murphy decomposition, fourth-quarter calibration check, and leave-one-team-out —
re-implemented for the merged sample (the W8 originals are not on this machine).

Specs taken from the paper:

  Murphy (§4.4)   BS = REL - RES + UNC over equal-width probability bins;
                  primary at 20 bins, reported alongside 10, 30 and 50.
                  Published (original sample, 20 bins): reliability .01120 / .01314,
                  resolution .08001 / .06575, uncertainty .24980, resolution share
                  85.8 / 88.0 / 89.8 / 79.2 per cent at 10 / 20 / 30 / 50 bins.

  Calibration (§4.4)  the 6,455-game historical panel as an empirical base rate,
                  restricted to the fourth quarter (< 720 s), bucketed by score
                  differential into eight bins; each bucket's empirical win rate is
                  compared with the mean market and model probabilities in the
                  corresponding playoff buckets, summarised by an unweighted MAE.
                  Published: v1 .0905, market .0336 (2.693x), v2 .0335; without
                  overtime .0985 / .0446 / .0416.

  Leave-one-team-out (§5.2)  drop every series a team played, recompute the
                  series-level H1 inference. Published: the null stands under 14 of
                  16 drops; dropping Denver flips to rejection (wcb-t .0284/.0259),
                  dropping Minnesota splits across weights (.0582/.0418).

Bucket edges for the calibration check are not stated in the paper beyond the
"[-5, 0)" example; symmetric five-point bins are used here and the reproduction
against the published MAEs is the check that they are the right ones.

Usage:
  poly_data/.venv/bin/python nba_scrapers/_w8_diagnostics.py [--B 9999]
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
SAMPLES = {
    "original": (ROOT / "data/w5/inplay_subset.parquet", ROOT / "data/espn/playoff_games.parquet"),
    "v1_merged": (ROOT / "data/w5_v1merged/inplay_subset.parquet",
                  ROOT / "data/w5_v1merged/playoff_games.parquet"),
}
BUCKETS = [(-np.inf, -15), (-15, -10), (-10, -5), (-5, 0), (0, 5), (5, 10), (10, 15), (15, np.inf)]


def series_key(slug):
    p = slug.split("-")
    return "-".join(sorted([p[1], p[2]]))


def load(tag):
    ip_path, pg_path = SAMPLES[tag]
    ip = pd.read_parquet(ip_path)
    pg = pd.read_parquet(pg_path)[["game_id", "market_slug"]]
    d = ip.merge(pg, on="game_id", how="left")
    d["series"] = d["market_slug"].map(series_key)
    return d


# ------------------------------------------------------------------ Murphy
def murphy(p, y, bins):
    """BS = REL - RES + UNC with equal-width probability bins."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1], right=False), 0, bins - 1)
    obar, N = y.mean(), len(y)
    rel = res = 0.0
    for k in range(bins):
        m = idx == k
        nk = int(m.sum())
        if nk == 0:
            continue
        rel += nk * (p[m].mean() - y[m].mean()) ** 2
        res += nk * (y[m].mean() - obar) ** 2
    return {"reliability": rel / N, "resolution": res / N, "uncertainty": float(obar * (1 - obar)),
            "brier": float(np.mean((p - y) ** 2))}


def run_murphy(tag, out):
    d = load(tag)
    y = d["home_wins_final"].to_numpy(float)
    blk = {}
    for bins in (10, 20, 30, 50):
        mk = murphy(d["market_p"].to_numpy(), y, bins)
        mo = murphy(d["model_p"].to_numpy(), y, bins)
        gap = mo["brier"] - mk["brier"]
        d_res = mk["resolution"] - mo["resolution"]
        d_rel = mo["reliability"] - mk["reliability"]
        blk[str(bins)] = {"market": mk, "model": mo, "gap": gap,
                          "resolution_share": d_res / gap if gap else None,
                          "reliability_share": d_rel / gap if gap else None}
        print(f"  {bins:>2d} bins  market REL {mk['reliability']:.5f} RES {mk['resolution']:.5f} | "
              f"model REL {mo['reliability']:.5f} RES {mo['resolution']:.5f} | "
              f"UNC {mk['uncertainty']:.5f} | resolution share {d_res/gap*100:5.1f}%")
    out.setdefault(tag, {})["murphy"] = blk


# ------------------------------------------------- Q4 calibration
def run_calibration(tag, out):
    d = load(tag)
    panel = pd.read_parquet(MODELS / "training_panel.parquet")
    q4p = panel[panel["seconds_remaining"] < 720]
    v2 = joblib.load(MODELS / "nba_wp_model_v2_interaction.pkl")

    for variant in ("with_ot", "without_ot"):
        dd = d[d["seconds_remaining"] < 720].copy()
        if variant == "without_ot":
            # overtime cannot be separated on the clock field; proxy by dropping games
            # whose play-by-play reached a fifth period
            pbp_path = (ROOT / "data/w5_v1merged/playoff_pbp.parquet") if tag == "v1_merged" \
                else (ROOT / "data/espn/playoff_pbp.parquet")
            pbp = pd.read_parquet(pbp_path, columns=["game_id", "period"])
            ot = set(pbp.loc[pd.to_numeric(pbp["period"], errors="coerce") >= 5, "game_id"].unique())
            dd = dd[~dd["game_id"].isin(ot)]
        X = dd[["score_diff", "seconds_remaining", "elo_diff"]].copy()
        X["home"] = 1
        X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
        cols = getattr(v2, "feature_names_in_", None)
        if cols is None:
            cols = getattr(v2.steps[0][1], "feature_names_in_")
        dd = dd.assign(model_p_v2=v2.predict_proba(X[list(cols)])[:, 1])

        rows = []
        for lo, hi in BUCKETS:
            pm = q4p[(q4p["score_diff"] >= lo) & (q4p["score_diff"] < hi)]
            pl = dd[(dd["score_diff"] >= lo) & (dd["score_diff"] < hi)]
            if len(pm) == 0 or len(pl) == 0:
                continue
            base = float(pm["y"].mean())
            rows.append({"lo": lo, "hi": hi, "n_panel": len(pm), "n_playoff": len(pl),
                         "base_rate": base,
                         "market": float(pl["market_p"].mean()),
                         "model_v1": float(pl["model_p"].mean()),
                         "model_v2": float(pl["model_p_v2"].mean())})
        r = pd.DataFrame(rows)
        mae = {k: float(np.mean(np.abs(r[k] - r["base_rate"]))) for k in ("market", "model_v1", "model_v2")}
        mae["v1_over_market"] = mae["model_v1"] / mae["market"]
        mae["v2_over_market"] = mae["model_v2"] / mae["market"]
        out.setdefault(tag, {}).setdefault("calibration", {})[variant] = {
            "buckets": rows, "mae": mae}
        print(f"  {variant:11s} MAE  market {mae['market']:.4f}  v1 {mae['model_v1']:.4f} "
              f"({mae['v1_over_market']:.3f}x)  v2 {mae['model_v2']:.4f} ({mae['v2_over_market']:.3f}x)"
              f"   [{len(r)} buckets, {len(dd):,} Q4 ticks]")


# ------------------------------------------------- leave-one-team-out
def cluster_t_and_p(a, cid, B, seed):
    order = np.argsort(cid, kind="stable")
    a, cid = np.asarray(a, float)[order], np.asarray(cid)[order]
    i = np.flatnonzero(np.r_[True, cid[1:] != cid[:-1]])
    S = np.add.reduceat(a, i)
    nsz = np.diff(np.r_[i, len(a)]).astype(float)
    n = len(a); m = a.sum() / n
    se = np.sqrt(((S - nsz * m) ** 2).sum()) / n
    t = m / se
    G = len(S)
    ps = {}
    for kind, sd in (("rad", seed + 1), ("webb", seed + 2)):
        r = np.random.default_rng(sd)
        w = (r.choice([-1.0, 1.0], size=(B, G)) if kind == "rad"
             else r.choice(np.array([-np.sqrt(1.5), -1, -np.sqrt(.5), np.sqrt(.5), 1, np.sqrt(1.5)]),
                           size=(B, G)))
        Sw = w * S
        mb = Sw.sum(1) / n
        db = Sw - np.outer(mb, nsz)
        sb = np.sqrt((db ** 2).sum(1)) / n
        tb = np.where(sb > 0, mb / sb, np.nan)
        ps[kind] = (1 + int(np.nansum(np.abs(tb) >= abs(t)))) / (B + 1)
    naive_p = float(2 * (1 - stats.t.cdf(abs(t), G - 1)))
    return float(m), float(se), float(t), G, naive_p, ps["rad"], ps["webb"]


def run_loto(tag, out, B, seed):
    d = load(tag)
    y = d["home_wins_final"].to_numpy(float)
    d = d.assign(a=(d["model_p"].to_numpy() - y) ** 2 - (d["market_p"].to_numpy() - y) ** 2)
    teams = sorted({t for s in d["series"].unique() for t in s.split("-")})
    m, se, t, G, np_, pr, pw = cluster_t_and_p(d["a"], d["series"], B, seed)
    print(f"  full sample: effect {m:+.6f}  G={G}  naive p={np_:.4f}  wcb-t {pr:.4f}/{pw:.4f}")
    rows = [{"drop": None, "effect": m, "G": G, "naive_p": np_, "p_rad": pr, "p_webb": pw}]
    flips = []
    for team in teams:
        sub = d[~d["series"].str.split("-").apply(lambda x: team in x)]
        if sub["series"].nunique() < 3:
            continue
        m2, se2, t2, G2, np2, pr2, pw2 = cluster_t_and_p(sub["a"], sub["series"], B, seed)
        rows.append({"drop": team, "effect": m2, "G": G2, "naive_p": np2, "p_rad": pr2, "p_webb": pw2})
        mark = ""
        if (pr2 < 0.05) != (pr < 0.05) or (pw2 < 0.05) != (pw < 0.05):
            mark = "   <-- verdict moves"
            flips.append(team)
        print(f"    drop {team:>4s}: G={G2:>2d} effect {m2:+.6f} naive p={np2:.4f} "
              f"wcb-t {pr2:.4f}/{pw2:.4f}{mark}")
    out.setdefault(tag, {})["leave_one_team_out"] = {"rows": rows, "teams": teams, "flips": flips}
    print(f"  {len(teams)} teams; verdict moves on {len(flips)}: {flips or 'none'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=9999)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    out = {}
    for tag in ("original", "v1_merged"):
        print(f"\n################ {tag} ################")
        print("--- Murphy decomposition ---")
        run_murphy(tag, out)
        print("--- Q4 calibration vs historical base rate ---")
        run_calibration(tag, out)
        print("--- leave-one-team-out (H1, series level) ---")
        run_loto(tag, out, a.B, a.seed)
    p = ROOT / "data/w5_v1merged/w8_diagnostics.json"
    with open(p, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print(f"\nwrote {p}")
