# -*- coding: utf-8 -*-
"""Figures 1-14 of the manuscript, drawn from the result files of one sample tree.

  poly_data/.venv/bin/python deliverables/paper_v1.3/make_figures.py --tree data/w5_v1full

Writes deliverables/paper_v1.3/figures/figNN_*.png, NN being the printed figure number, and
figures/manifest.json (v1.1 label -> file and printed number), which patch_v1_3.py uses to place
each picture above its caption and to renumber the references. No number is typed
here: everything is read from <tree>/*.json, <tree>/inplay_subset.parquet and data/models/.

Colour follows the entity in every figure: market = blue, v1 model = orange, v2 model = aqua
(the three validate all-pairs for colour-vision deficiency); high-information events = violet;
grey is context. Detection is never colour alone: filled marker = rejects, hollow = does not.
"""
import argparse, json, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
OUT = HERE / "figures"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, VIOLET, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#6250d6", "#8a8984"
W = 6.5
plt.rcParams.update({
    "font.size": 8.5, "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": "#b9b8b2",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "xtick.color": INK2, "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0,
    "legend.frameon": False, "legend.fontsize": 8, "figure.dpi": 200, "savefig.dpi": 200, "savefig.facecolor": "white",
    "figure.facecolor": "white", "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "lines.linewidth": 2,
})
MANIFEST, NUMBER = {}, {}
# The functions below are keyed by the figure labels of the v1.1 manuscript (and of the prose in
# v12_text_*.py / v13_*.py). ORDER is the order in which those captions appear in the text; a
# figure's printed number is its position in ORDER, and patch_v1_3.py checks that the captions
# really do appear in this order before it renumbers the references.
ORDER = ["01", "03", "10", "04", "05", "06", "07", "09", "02", "02b", "08", "13", "14", "12", "11"]
MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"


def save(fig, num, slug):
    OUT.mkdir(exist_ok=True)
    NUMBER[str(num)] = ORDER.index(str(num)) + 1
    name = f"fig{NUMBER[str(num)]:02d}_{slug}.png"
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    MANIFEST[str(num)] = name
    print("wrote", name)


def fig01(R):
    rows = [("v1 · tick-level bootstrap", R["merged_v1model"], "tick", ORANGE), ("v1 · series-level, clustered", R["merged_v1model"], "series", ORANGE),
            ("v2 · tick-level bootstrap", R["merged_v2model"], "tick", AQUA), ("v2 · series-level, clustered", R["merged_v2model"], "series", AQUA)]
    fig, ax = plt.subplots(figsize=(W, 2.5))
    for i, (lab, m, lev, col) in enumerate(rows):
        y, (lo, hi), eff = len(rows) - 1 - i, m[lev]["ci"], m["effect"]
        excl = lo > 0 or hi < 0
        ax.plot([lo, hi], [y, y], color=col, lw=2, solid_capstyle="round")
        ax.plot(eff, y, "o", ms=8, mfc=col if excl else "white", mec=col, mew=2)
        note = f"{sg(eff, 4)}  [{sg(lo, 4)}, {sg(hi, 4)}]" + ("" if lev == "tick" else f"   p = {m[lev]['p_rademacher']:.2f}")
        ax.text(0.026, y, note + ("   reads as a finding" if excl else "   covers zero"), va="center", fontsize=7.5, color=INK2)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows][::-1], color=INK)
    ax.set_xlim(-0.015, 0.058); ax.set_ylim(-0.6, len(rows) - 0.4); ax.grid(axis="y", visible=False)
    ax.set_xticks([-0.01, 0, 0.01, 0.02]); ax.set_xlabel("Brier differential, model − market (positive = market more accurate), 95% interval")
    h = [plt.Line2D([], [], marker="o", ls="", ms=7, mfc=INK2, mec=INK2, label="interval excludes zero"),
         plt.Line2D([], [], marker="o", ls="", ms=7, mfc="white", mec=INK2, mew=1.5, label="interval covers zero")]
    ax.legend(handles=h, loc="lower right", ncol=2, bbox_to_anchor=(1, 1.0))
    save(fig, "01", "spec_inference_forest")


def models():
    return joblib.load(ROOT / "data/models/nba_wp_model.pkl"), joblib.load(ROOT / "data/models/nba_wp_model_v2_interaction.pkl")


def fig02_02b():
    panel = pd.read_parquet(ROOT / "data/models/training_panel.parquet")
    d = panel[panel["score_diff"] == 5].copy()
    m1, m2 = models()
    X = d[["score_diff", "seconds_remaining", "elo_diff", "home"]].copy()
    d["p1"] = m1.predict_proba(X)[:, 1]
    X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
    d["p2"] = m2.predict_proba(X)[:, 1]
    d = d[d["seconds_remaining"] <= 2880]
    d["bin"] = np.minimum((d["seconds_remaining"] // 240).astype(int), 11)
    g = d.groupby("bin").agg(emp=("y", "mean"), p1=("p1", "mean"), p2=("p2", "mean"), n=("y", "size"))
    x = g.index.to_numpy() * 4 + 2
    fig, ax = plt.subplots(figsize=(W, 3.0))
    ax.plot(x, g["emp"], "o-", color=INK, ms=5, lw=1.5, label=f"empirical win rate (n = {int(g['n'].sum()):,} panel rows at +5)")
    ax.plot(x, g["p1"], "-", color=ORANGE, label="v1 prediction (one slope for the whole game)")
    ax.plot(x, g["p2"], "-", color=AQUA, label="v2 prediction (score × time interaction)")
    for col, lab, c in (("emp", "empirical", INK), ("p1", "v1", ORANGE), ("p2", "v2", AQUA)):
        ax.text(x[0] - 0.9, g[col].iloc[0], lab, va="center", ha="left", fontsize=7.5, color=INK2)
    ax.set_xlim(48, -5.5); ax.set_xticks(range(48, -1, -12))
    ax.set_xlabel("minutes remaining in regulation"); ax.set_ylabel("home win probability when leading by 5")
    ax.legend(loc="upper left")
    save(fig, "02", "lead_value_by_time")

    V1 = json.loads((ROOT / "data/models/validation_metrics.json").read_text())["coefficients_original_scale"]
    V2 = json.loads((ROOT / "data/models/validation_metrics_v2_interaction.json").read_text())["coefficients_original_scale"]
    t = np.linspace(2880, 0, 50)
    s2 = V2["score_diff"] + V2["sd_x_secrem"] * t
    fig, ax = plt.subplots(figsize=(W, 2.7))
    ax.plot(t / 60, np.full_like(t, V1["score_diff"]), color=ORANGE, label="v1: constant")
    ax.plot(t / 60, s2, color=AQUA, label="v2: affine in time remaining")
    ax.text(47.5, V1["score_diff"] + 0.008, f"v1  {V1['score_diff']:.5f}", color=INK2, fontsize=7.5)
    ax.text(45.5, s2[0] + 0.055, f"v2 at tip-off  {s2[0]:.5f}", color=INK2, fontsize=7.5)
    ax.text(1.0, s2[-1] - 0.004, f"v2 at the buzzer  {s2[-1]:.5f}", color=INK2, fontsize=7.5, ha="right", va="top")
    ax.set_xlim(48, 0); ax.set_ylim(0, 0.3); ax.set_xticks(range(48, -1, -12))
    ax.set_xlabel("minutes remaining in regulation"); ax.set_ylabel("log-odds per point of lead")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.8))
    save(fig, "02b", "effective_slope")


def fig03(R, SUP):
    m, h = R["merged_v1model"], SUP["h3"]["a"]["mean_gap"]
    w1 = [m[k]["width"] for k in ("tick", "game", "series")]
    w3 = [np.diff(h[k])[0] for k in ("ci_event", "ci_game", "ci_series")]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.7))
    for ax, w, labs, col, unit, ttl in ((axs[0], w1, ["tick", "game", "series"], BLUE, "Brier points", "H1: accuracy advantage"),
                                         (axs[1], w3, ["event", "game", "series"], VIOLET, "seconds", "H3: reaction-speed gap (definition A)")):
        b = ax.bar(labs, w, width=0.55, color=col)
        for r, v in zip(b, w):
            ax.text(r.get_x() + r.get_width() / 2, v, f"×{v / w[0]:.1f}", ha="center", va="bottom", fontsize=8, color=INK)
        ax.set_title(ttl); ax.set_ylabel(f"width of 95% interval ({unit})"); ax.set_xlabel("resampling unit"); ax.grid(axis="x", visible=False)
        ax.set_ylim(0, max(w) * 1.15)
    fig.tight_layout(w_pad=2)
    save(fig, "03", "ci_width_by_unit")


def fig04_05(DESC):
    pg = DESC["per_game"]
    adv = np.array([g["adv"] for g in pg]); order = np.argsort(-adv)
    fig, ax = plt.subplots(figsize=(W, 2.9))
    a = adv[order]
    ax.bar(np.arange(len(a)), a, width=0.8, color=np.where(a >= 0, BLUE, ORANGE))
    ax.axhline(0, color=INK2, lw=0.8)
    lab = lambda g: f"{g['date'][5:]} {g['away'].upper()} at {g['home'].upper()}"
    pos = {int(i): k for k, i in enumerate(order)}
    fin = [i for i, g in enumerate(pg) if g["series"] == "nyk-sas" and g["date"] in ("2026-06-10", "2026-06-13")]
    for n_, i in enumerate(sorted(fin, key=lambda i: pos[i])):
        ax.annotate("Finals: " + lab(pg[i]), (pos[i], a[pos[i]]), (pos[i] + 9, 0.118 - 0.022 * n_), fontsize=7.5, color=INK2, arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6), va="center")
    g = pg[order[-1]]; ax.annotate(lab(g), (len(a) - 1, a[-1]), (len(a) - 22, a[-1] + 0.01), fontsize=7.5, color=INK2, arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6), va="center")
    ax.set_xlim(-1, len(a)); ax.set_xticks([]); ax.grid(axis="x", visible=False)
    ax.set_xlabel(f"{len(a)} games, sorted by per-game advantage"); ax.set_ylabel("per-game Brier advantage")
    h = [plt.Rectangle((0, 0), 1, 1, color=BLUE, label=f"market more accurate ({int((a > 0).sum())} games)"),
         plt.Rectangle((0, 0), 1, 1, color=ORANGE, label=f"model more accurate ({int((a < 0).sum())} games)")]
    ax.legend(handles=h, loc="lower left")
    save(fig, "04", "per_game_advantage")

    c = np.array([g["contrib"] for g in pg]); o = np.argsort(-np.abs(c)); cum = 100 * np.cumsum(c[o]) / c.sum()
    fig, ax = plt.subplots(figsize=(W, 2.9))
    ax.plot(np.arange(1, len(cum) + 1), cum, color=BLUE)
    ax.axhline(100, color=INK2, lw=0.8, ls=(0, (4, 3))); ax.axhline(0, color=INK2, lw=0.8)
    ax.plot([2], [cum[1]], "o", ms=7, mfc=BLUE, mec="white", mew=1.5)
    ax.annotate(f"two Finals games: {cum[1]:.1f}% of the net effect", (2, cum[1]), (8, 117), fontsize=7.5, color=INK2, arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6))
    ax.text(len(cum), 103, "100% = net effect", ha="right", va="bottom", fontsize=7.5, color=INK2)
    ax.set_xlim(0, len(cum) + 1); ax.set_ylim(top=128); ax.set_xlabel("games added in order of absolute contribution"); ax.set_ylabel("cumulative share of net effect (%)")
    save(fig, "05", "cumulative_contribution")


def fig06(DG):
    bins = ["10", "20", "30", "50"]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.5), sharey=True)
    for ax, comp, ttl in ((axs[0], "resolution", "Resolution (higher is better)"), (axs[1], "reliability", "Reliability (lower is better)")):
        for i, b in enumerate(bins):
            m, v = DG["murphy"][b]["market"][comp], DG["murphy"][b]["model"][comp]
            ax.plot([m, v], [i, i], color=GRAY, lw=1.5, zorder=1)
            ax.plot(m, i, "o", ms=8, mfc=BLUE, mec="white", mew=1.5, label="market" if i == 0 else None)
            ax.plot(v, i, "o", ms=8, mfc=ORANGE, mec="white", mew=1.5, label="v1 model" if i == 0 else None)
            pad = 0.06 * abs(m - v) + (0.0004 if comp == "resolution" else 0.00015)
            ax.text(max(m, v) + pad, i, f"{max(m, v):.4f}", va="center", ha="left", fontsize=7.5, color=INK2)
            ax.text(min(m, v) - pad, i, f"{min(m, v):.4f}", va="center", ha="right", fontsize=7.5, color=INK2)
        allv = [DG["murphy"][b][w][comp] for b in bins for w in ("market", "model")]
        span = max(allv) - min(allv); ax.set_xlim(min(allv) - 0.45 * span, max(allv) + 0.45 * span)
        ax.set_title(ttl); ax.set_xlabel(comp + " component of the Brier score"); ax.grid(axis="y", visible=False)
        ax.set_ylim(-0.6, len(bins) - 0.4)
    axs[0].set_yticks(range(len(bins))); axs[0].set_yticklabels([b + " bins" for b in bins], color=INK)
    axs[0].legend(loc="lower left", ncol=2, bbox_to_anchor=(0, 1.12))
    fig.tight_layout(w_pad=2)
    save(fig, "06", "murphy_by_bins")


def fig07(DG):
    bk = DG["calibration"]["with_ot"]["buckets"]
    f = lambda v: "−∞" if v == float("-inf") else ("+∞" if v == float("inf") else ("0" if v == 0 else f"{v:+.0f}".replace("-", MINUS)))
    labs = [f"[{f(b['lo'])}, {f(b['hi'])})" for b in bk]
    fig, ax = plt.subplots(figsize=(W, 2.9))
    x = np.arange(len(bk))
    for off, key, col, lab in ((-0.27, "market", BLUE, "market"), (0, "model_v1", ORANGE, "v1 model"), (0.27, "model_v2", AQUA, "v2 model")):
        ax.bar(x + off, [abs(b[key] - b["base_rate"]) for b in bk], width=0.25, color=col, label=lab)
    j = next(i for i, b in enumerate(bk) if b["lo"] == -5 and b["hi"] == 0)
    e2 = abs(bk[j]["model_v2"] - bk[j]["base_rate"]); em = abs(bk[j]["market"] - bk[j]["base_rate"])
    ax.annotate(f"v2 still {e2 / em:.1f}× the market here", (j + 0.27, e2), (j + 1.3, e2 + 0.045), fontsize=7.5, color=INK2, arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6))
    ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=7.5); ax.grid(axis="x", visible=False)
    ax.set_xlabel("home score differential in the fourth quarter (points)"); ax.set_ylabel("|forecast − historical win rate|")
    ax.set_ylim(0, 0.19); ax.legend(loc="upper right", ncol=3)
    save(fig, "07", "q4_calibration_by_bucket")


def fig08(SUP):
    t = SUP["test"]["slices"]
    fig, ax = plt.subplots(figsize=(W, 2.9))
    x = np.arange(len(t["with_ot"]))
    for off, key, fill, lab in ((-0.12, "with_ot", AQUA, "all test-season games"), (0.12, "no_ot", "white", "excluding overtime games")):
        v = np.array([r["gain_pct"] for r in t[key]]); c = np.array([r["gain_pct_ci"] for r in t[key]])
        ax.errorbar(x + off, v, yerr=[v - c[:, 0], c[:, 1] - v], fmt="o", ms=7, mfc=fill, mec=AQUA, mew=1.8, ecolor=AQUA, elinewidth=1.5, capsize=0, label=lab)
        if key == "with_ot":
            for xx, vv in zip(x + off, v):
                ax.text(xx - 0.1, vv, f"{vv:.1f}", ha="right", va="center", fontsize=7.5, color=INK2)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([r["slice"] for r in t["with_ot"]]); ax.grid(axis="x", visible=False); ax.set_xlim(-0.6, len(x) - 0.5)
    ax.set_ylabel("v2 Brier gain over v1 (% of v1’s Brier)"); ax.set_xlabel("slice of the game scored (2024-25 test season)")
    ax.legend(loc="upper left")
    save(fig, "08", "v2_gain_by_time_slice")


def fig09(ip, DESC):
    fin = sorted((g for g in DESC["per_game"] if g["series"] == "nyk-sas" and g["date"] in ("2026-06-10", "2026-06-13")), key=lambda g: g["date"])
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.8), sharey=True)
    for ax, g, n in zip(axs, fin, (4, 5)):
        d = ip[ip["game_id"] == g["game_id"]].sort_values("timestamp")
        x = (d["timestamp"] - d["timestamp"].iloc[0]) / 60
        ax.step(x, d["market_p"], where="post", color=BLUE, lw=1.4, label="market price")
        ax.step(x, d["model_p"], where="post", color=ORANGE, lw=1.4, label="v1 model")
        won = int(d["home_wins_final"].iloc[0])
        ax.axhline(0.5, color=INK2, lw=0.6, ls=(0, (4, 3)))
        ax.set_title(f"Finals game {n}: {g['away'].upper()} at {g['home'].upper()}, {g['final']} (home " + ("won" if won else "lost") + ")", fontsize=8)
        ax.set_xlim(0, float(x.max())); ax.set_ylim(0, 1); ax.set_xlabel("minutes since the first in-play tick (wall clock)")
    axs[0].set_ylabel("home win probability"); axs[0].legend(loc="lower left", ncol=2, bbox_to_anchor=(0, 1.1))
    fig.tight_layout(w_pad=1.5)
    save(fig, "09", "finals_g4_g5_paths")


def fig10(ip, DESC):
    y = ip["home_wins_final"].to_numpy()
    ip = ip.assign(okm=((ip["market_p"] > 0.5) == (y > 0.5)), okv=((ip["model_p"] > 0.5) == (y > 0.5)))
    gm = ip.groupby("game_id")[["okm", "okv"]].mean()
    pg = DESC["per_game"]; a = np.array([g["adv"] for g in pg]); c = np.array([g["contrib"] for g in pg])
    top = [i for i, g in enumerate(pg) if g["series"] == "nyk-sas" and g["date"] in ("2026-06-10", "2026-06-13")]
    fig, axs = plt.subplots(1, 3, figsize=(W, 2.7))
    labs = ["tick-\nweighted", "game-\nequal"]
    v = [DESC["effect_v1"], DESC["game_equal_v1"]["mean"]]
    r = axs[0].bar(labs, v, width=0.5, color=BLUE)
    for rr, vv in zip(r, v): axs[0].text(rr.get_x() + rr.get_width() / 2, vv, sg(vv, 4), ha="center", va="bottom", fontsize=7.5)
    axs[0].set_title("Advantage"); axs[0].set_ylabel("Brier differential"); axs[0].set_ylim(0, max(v) * 1.25)
    x = np.arange(2)
    for off, vals, col, lab in ((-0.19, [100 * ip["okm"].mean(), 100 * gm["okm"].mean()], BLUE, "market"), (0.19, [100 * ip["okv"].mean(), 100 * gm["okv"].mean()], ORANGE, "v1 model")):
        r = axs[1].bar(x + off, vals, width=0.36, color=col, label=lab)
        for rr, vv in zip(r, vals): axs[1].text(rr.get_x() + rr.get_width() / 2, vv, f"{vv:.1f}", ha="center", va="bottom", fontsize=7.5)
    axs[1].set_xticks(x); axs[1].set_xticklabels(labs); axs[1].set_title("Directional accuracy"); axs[1].set_ylabel("% on the winning side of 0.5")
    axs[1].set_ylim(0, 100); axs[1].legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, 1.12), fontsize=7.5)
    v = [100 * c[top].sum() / c.sum(), 100 * a[top].sum() / a.sum()]
    r = axs[2].bar(labs, v, width=0.5, color=BLUE)
    for rr, vv in zip(r, v): axs[2].text(rr.get_x() + rr.get_width() / 2, vv, f"{vv:.1f}%", ha="center", va="bottom", fontsize=7.5)
    axs[2].set_title("Two Finals games"); axs[2].set_ylabel("share of the net effect (%)"); axs[2].set_ylim(0, max(v) * 1.2)
    for ax in axs: ax.grid(axis="x", visible=False)
    fig.tight_layout(w_pad=1.2)
    save(fig, "10", "tick_vs_game_weighting")
    return {"directional_tick": [float(ip["okm"].mean()), float(ip["okv"].mean())], "directional_game": [float(gm["okm"].mean()), float(gm["okv"].mean())],
            "top2_effect_share_tick": float(c[top].sum() / c.sum()), "top2_effect_share_game_equal": float(a[top].sum() / a.sum())}


def fig11(per):
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.8), sharey=True)
    for ax, col, ttl in ((axs[0], "half_life_a", "Definition A: to the model’s post-event level"), (axs[1], "half_life_b", "Definition B: to the market’s price 300 s later")):
        d = per.dropna(subset=[col])
        for m, c, lab in ((~d["hi"], GRAY, "other scoring events"), (d["hi"], VIOLET, "high-information events")):
            v = np.sort(d.loc[m, col].to_numpy())
            ax.step(v, np.arange(1, len(v) + 1) / len(v), where="post", color=c, label=f"{lab} (n = {len(v):,})")
            med = float(np.median(v)); ax.plot([med], [0.5], "o", ms=7, mfc=c, mec="white", mew=1.5)
            ax.text(med + 6, 0.5 + (0.05 if c == VIOLET else -0.07), f"median {med:.0f} s", fontsize=7.5, color=INK2)
        ax.axhline(0.5, color=INK2, lw=0.6, ls=(0, (4, 3)))
        ax.set_xlim(0, 300); ax.set_ylim(0, 1); ax.set_title(ttl, fontsize=8); ax.set_xlabel("half-life (seconds after the event)")
        ax.legend(loc="lower right", fontsize=7)
    axs[0].set_ylabel("cumulative share of events")
    fig.tight_layout(w_pad=1.5)
    save(fig, "11", "h3_half_life_ecdf")


def fig12(H, BT):
    holds = [("1min", "1 min"), ("5min", "5 min"), ("10min", "10 min"), ("to_next_event", "to next event")]
    rows = [(f"{trig} / {hl}", H[f"h4_{trig}_{hk}_hit"]) for trig in ("event", "diff") for hk, hl in holds]
    fig, ax = plt.subplots(figsize=(W, 3.0))
    for i, (lab, h) in enumerate(rows):
        y, hit, (lo, hi) = len(rows) - 1 - i, 0.5 + h["effect"], [0.5 + v for v in h["ci95"]]
        rej = h["p_rad"] < 0.05
        ax.plot([lo, hi], [y, y], color=BLUE, lw=2, solid_capstyle="round")
        ax.plot(hit, y, "o", ms=8, mfc=BLUE if rej else "white", mec=BLUE, mew=2)
        ax.text(0.615, y, f"{hit:.3f}   p = {h['p_rad']:.4f}", va="center", fontsize=7.5, color=INK2)
    ax.axvline(0.5, color=INK2, lw=0.8)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows][::-1], color=INK); ax.grid(axis="y", visible=False)
    ax.set_xlim(0.27, 0.70); ax.set_ylim(-0.6, len(rows) - 0.4); ax.set_xlabel("gross hit rate with series-clustered 95% interval (0.5 = coin flip)")
    h_ = [plt.Line2D([], [], marker="o", ls="", ms=7, mfc=BLUE, mec=BLUE, label="wild cluster bootstrap-t rejects 0.5"),
          plt.Line2D([], [], marker="o", ls="", ms=7, mfc="white", mec=BLUE, mew=1.5, label="does not reject")]
    ax.legend(handles=h_, loc="lower right", ncol=2, bbox_to_anchor=(1, 1.0))
    save(fig, "12", "h4_hit_rates")


def fig13(tree):
    import patch_v1_3 as PV
    _, (T2, _t7, _t9) = PV.tables(tree, "")
    rows = sorted(((float(r[3].split("×")[0]), r) for r in T2), key=lambda x: x[0])
    fig, ax = plt.subplots(figsize=(W, 4.3))
    for i, (ratio, r) in enumerate(rows):
        single = "†" in r[0]
        det = r[6] == "yes" or r[6].startswith("rejects")
        col = GRAY if single else BLUE
        ax.plot([0, ratio], [i, i], color=col, lw=1.2)
        ax.plot(ratio, i, "D" if single else "o", ms=7, mfc=col if det else "white", mec=col, mew=1.8)
        ax.text(2.28, i, r[5], va="center", fontsize=7, color=INK2)
    ax.axvline(1, color=INK2, lw=0.8, ls=(0, (4, 3)))
    ax.text(1.02, -0.9, "1× = minimum detectable effect", fontsize=7.5, color=INK2, va="center")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0].replace("H2 density diff, dynamic p90 (primary; across anchor draws)", "H2 density diff, primary (median draw)") for _, r in rows], fontsize=7.5, color=INK)
    ax.set_xlim(0, 2.75); ax.set_ylim(-1.5, len(rows) - 0.4); ax.grid(axis="y", visible=False)
    ax.set_xticks([0, 0.5, 1, 1.5, 2]); ax.set_xlabel("observed effect / minimum detectable effect (80% power)")
    ax.text(2.28, len(rows) - 0.25, "needed for 80% power", fontsize=7, color=INK2, va="bottom")
    h_ = [plt.Line2D([], [], marker="o", ls="", ms=7, mfc=BLUE, mec=BLUE, label="detected"),
          plt.Line2D([], [], marker="o", ls="", ms=7, mfc="white", mec=BLUE, mew=1.5, label="not detected"),
          plt.Line2D([], [], marker="D", ls="", ms=6, mfc=GRAY, mec=GRAY, label="single anchor draw (†), rejects"),
          plt.Line2D([], [], marker="D", ls="", ms=6, mfc="white", mec=GRAY, mew=1.5, label="single anchor draw (†), does not")]
    ax.legend(handles=h_, loc="lower left", ncol=2, bbox_to_anchor=(-0.42, 1.0), fontsize=7.5)
    save(fig, "13", "effect_over_mde")


def fig14(SUP):
    p = SUP["power"]; rows = p["rows"]
    from scipy import stats
    nu = p["G"] - 1; tc = stats.t.ppf(.975, nu)
    d = np.linspace(0, 0.045, 200)
    an = 1 - stats.t.cdf(tc - d / p["se"], nu) + stats.t.cdf(-tc - d / p["se"], nu)
    fig, ax = plt.subplots(figsize=(W, 3.0))
    ax.plot(d, an, color=GRAY, lw=1.5, label="analytic (t approximation behind the MDE)")
    x = np.array([r["delta"] for r in rows]); y = np.array([r["power_simulated"] for r in rows]); e = 1.96 * np.array([r["mc_se"] for r in rows])
    ax.errorbar(x, y, yerr=e, fmt="o", ms=6, mfc=BLUE, mec="white", mew=1.2, ecolor=BLUE, elinewidth=1.2, label=f"simulated wild cluster bootstrap-t ({p['reps']:,} replicates per point)")
    ax.axhline(0.8, color=INK2, lw=0.6, ls=(0, (4, 3))); ax.axhline(0.05, color=INK2, lw=0.6, ls=(0, (4, 3)))
    for xv, lab, yv in ((p["effect"], f"observed effect {p['effect']:.4f}", 0.30), (p["mde80"], f"analytic MDE {p['mde80']:.4f}", 0.55)):
        ax.axvline(xv, color=INK2, lw=0.8); ax.text(xv + 0.0005, yv, lab, fontsize=7.5, color=INK2, rotation=90, va="center")
    ax.text(0.0448, 0.815, "80%", ha="right", fontsize=7.5, color=INK2); ax.text(0.0448, 0.065, "5%", ha="right", fontsize=7.5, color=INK2)
    ax.set_xlim(0, 0.045); ax.set_ylim(0, 1.02); ax.set_xlabel("true per-tick Brier advantage δ"); ax.set_ylabel("probability of rejection (series level)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0))
    save(fig, "14", "simulated_power")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v1full")
    a = ap.parse_args()
    T = ROOT / a.tree
    J = lambda n: json.loads((T / n).read_text())
    R, H, BT, DESC, DG, SUP = J("w8_reimpl_results.json"), J("w8_h234_reimpl.json"), J("h4_backtest_results.json"), J("v12_descriptives.json")["v1_merged"], J("w8_diagnostics.json")["v1_merged"], J("v13_supplement.json")
    ip = pd.read_parquet(T / "inplay_subset.parquet")
    fig01(R); fig02_02b(); fig03(R, SUP); fig04_05(DESC); fig06(DG); fig07(DG); fig08(SUP); fig09(ip, DESC)
    extra = fig10(ip, DESC)
    fig11(pd.read_parquet(T / "v13_h3_events.parquet")); fig12(H, BT); fig13(a.tree); fig14(SUP)
    assert sorted(NUMBER.values()) == list(range(1, len(ORDER) + 1))
    for old in OUT.glob("fig*.png"):                      # drop pictures left from an earlier numbering
        if old.name not in MANIFEST.values():
            old.unlink()
    (OUT / "manifest.json").write_text(json.dumps({"tree": a.tree, "figures": MANIFEST, "number": NUMBER, "weighting_panel": extra}, indent=1))
    print("manifest:", len(MANIFEST), "figures")
