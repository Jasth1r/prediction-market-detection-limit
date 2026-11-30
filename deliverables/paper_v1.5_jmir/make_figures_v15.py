# -*- coding: utf-8 -*-
"""Figures of the v1.5 manuscript and its appendix, drawn from the result files of the clock-corrected tree.

  <venv python> deliverables/paper_v1.5_jmir/make_figures_v15.py [--tree data/w5_v15]

Style, colours and two unchanged figures (per-game differences, half-life distributions) come from
deliverables/paper_v1.3/make_figures.py; nothing is written into that folder. No number is typed here.
Writes figures/*.png and figures/manifest.json into this folder.
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "paper_v1.3"))
import make_figures as MF                                   # sets the rcParams
import matplotlib.pyplot as plt

OUT = HERE / "figures"
MF.OUT = OUT
INK, INK2, GRAY = MF.INK, MF.INK2, MF.GRAY
BLUE, ORANGE, AQUA, VIOLET = MF.BLUE, MF.ORANGE, MF.AQUA, MF.VIOLET
W, sg = MF.W, MF.sg
FILES = {}


def save(fig, key, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    FILES[key] = name
    print("wrote", name)


def fig_forest(I):
    """Tick-level flat bootstrap interval against the series-level interval obtained by inverting the wild cluster bootstrap-t."""
    rows = [("v1 · tick-level bootstrap", I["h1"]["v1"], "tick", ORANGE), ("v1 · series-level, clustered", I["h1"]["v1"], "series", ORANGE),
            ("v2 · tick-level bootstrap", I["h1"]["v2"], "tick", AQUA), ("v2 · series-level, clustered", I["h1"]["v2"], "series", AQUA)]
    fig, ax = plt.subplots(figsize=(W, 2.5))
    for i, (lab, m, lev, col) in enumerate(rows):
        y, eff = len(rows) - 1 - i, m["tick"]["effect"]
        lo, hi = m["tick"]["ci_flat"] if lev == "tick" else m["series"]["ci_wcb"]
        excl = lo > 0 or hi < 0
        ax.plot([lo, hi], [y, y], color=col, lw=2, solid_capstyle="round")
        ax.plot(eff, y, "o", ms=8, mfc=col if excl else "white", mec=col, mew=2)
        note = f"{sg(eff, 4)}  [{sg(lo, 4)}, {sg(hi, 4)}]" + ("" if lev == "tick" else f"   P = {m['series']['p_rad']:.2f}")
        ax.text(0.029, y, note + ("   excludes zero" if excl else "   covers zero"), va="center", fontsize=7.5, color=INK2)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows][::-1], color=INK)
    ax.set_xlim(-0.019, 0.066); ax.set_ylim(-0.6, len(rows) - 0.4); ax.grid(axis="y", visible=False)
    ax.set_xticks([-0.01, 0, 0.01, 0.02]); ax.set_xlabel("Brier difference, model − market (positive = market more accurate), 95% interval")
    h = [plt.Line2D([], [], marker="o", ls="", ms=7, mfc=INK2, mec=INK2, label="interval excludes zero"),
         plt.Line2D([], [], marker="o", ls="", ms=7, mfc="white", mec=INK2, mew=1.5, label="interval covers zero")]
    ax.legend(handles=h, loc="lower right", ncol=2, bbox_to_anchor=(1, 1.0))
    save(fig, "forest", "fig_forest.png")


def fig_power(I, PW):
    """Analytic power curve (CR1 standard error) with three simulations: the conditional sign-flip design of v1.4 and two
    data-generating processes that do not share the test's assumption."""
    s = I["h1"]["v1"]["series"]
    nu = s["G"] - 1; tc = stats.t.ppf(.975, nu)
    d = np.linspace(0, 0.045, 200)
    an = 1 - stats.t.cdf(tc - d / s["SE"], nu) + stats.t.cdf(-tc - d / s["SE"], nu)
    fig, ax = plt.subplots(figsize=(W, 3.1))
    ax.plot(d, an, color=GRAY, lw=1.5, label="analytic (t approximation behind the MDE)")
    for key, lab, col, mk in PW["series"]:
        rows = PW["rows"][key]
        x = np.array([r["delta"] for r in rows]); y = np.array([r["power"] for r in rows]); e = 1.96 * np.array([r["mc_se"] for r in rows])
        ax.errorbar(x, y, yerr=e, fmt=mk, ms=6, mfc=col, mec="white", mew=1.0, ecolor=col, elinewidth=1.0, label=lab, ls="")
    ax.axhline(0.8, color=INK2, lw=0.6, ls=(0, (4, 3))); ax.axhline(0.05, color=INK2, lw=0.6, ls=(0, (4, 3)))
    for xv, lab, yv in ((s["effect"], f"observed difference {s['effect']:.4f}", 0.32), (s["MDE80"], f"MDE {s['MDE80']:.4f}", 0.50)):
        ax.axvline(xv, color=INK2, lw=0.8); ax.text(xv + 0.0005, yv, lab, fontsize=7.5, color=INK2, rotation=90, va="center")
    ax.text(0.0448, 0.815, "80%", ha="right", fontsize=7.5, color=INK2); ax.text(0.0448, 0.065, "5%", ha="right", fontsize=7.5, color=INK2)
    ax.set_xlim(0, 0.045); ax.set_ylim(0, 1.02); ax.set_xlabel("true per-tick Brier difference δ"); ax.set_ylabel("probability of rejection (series level)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=7.5)
    save(fig, "power", "fig_power.png")


def fig_paths(HP):
    """Mean signed price path around 3-point and 2-point field goals, each divided by its own level 120 s after the event."""
    fig, ax = plt.subplots(figsize=(W, 3.0))
    tau = np.array(HP["tau"])
    for key, lab, col in (("fg3", f"3-point field goals (n = {HP['n']['fg3']:,})", VIOLET), ("fg2", f"2-point field goals (n = {HP['n']['fg2']:,})", GRAY)):
        ax.fill_between(tau, HP["lo"][key], HP["hi"][key], color=col, alpha=0.18, lw=0)
        ax.plot(tau, HP["path"][key], color=col, label=lab)
    ax.axvline(0, color=INK2, lw=0.8); ax.axhline(0.5, color=INK2, lw=0.6, ls=(0, (4, 3))); ax.axhline(1.0, color=INK2, lw=0.6, ls=(0, (4, 3)))
    ax.text(tau.max(), 0.52, "half of the move", ha="right", fontsize=7.5, color=INK2)
    ax.set_xlim(tau.min(), tau.max()); ax.set_ylim(-0.15, 1.2)
    ax.set_xlabel("seconds from the play-by-play time stamp of the score"); ax.set_ylabel("share of the 120-second price move completed")
    ax.legend(loc="lower right")
    save(fig, "paths", "fig_paths.png")


def fig_estimands(E):
    """The same four comparisons under three weightings of the observations."""
    names = [("tick", "per tick\n(pre-specified)"), ("game_equal", "games weighted\nequally"), ("game_clock", "every 10 s of\ngame clock")]
    models = [("v1", "v1", ORANGE), ("v2", "v2", AQUA), ("stern", "closed-form shape", GRAY), ("stern2", "closed form", INK2)]
    fig, ax = plt.subplots(figsize=(W, 3.0))
    for j, (ek, _) in enumerate(names):
        for i, (mk, lab, col) in enumerate(models):
            x = j + (i - 1.5) * 0.17; r = E["estimands"][ek][mk]
            ax.plot([x, x], r["ci_wcb"], color=col, lw=1.8, solid_capstyle="round")
            ax.plot(x, r["effect"], "o", ms=6.5, mfc="white", mec=col, mew=1.8, label=lab if j == 0 else None)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(range(len(names))); ax.set_xticklabels([n for _, n in names], color=INK); ax.grid(axis="x", visible=False)
    ax.set_ylabel("Brier difference, model − market\n(series-level 95% interval)")
    ax.legend(loc="lower left", ncol=4, bbox_to_anchor=(0, 1.0), fontsize=7.5)
    save(fig, "estimands", "fig_estimands.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default="data/w5_v15"); a = ap.parse_args()
    T = ROOT / a.tree
    J = lambda n: json.loads((T / n).read_text())
    I = J("v15_infer.json")
    fig_forest(I)
    MF.fig04_05(J("v12_descriptives.json")["v1_merged"])                 # per-game differences (and the cumulative curve, unused here)
    FILES["per_game"] = MF.MANIFEST["04"]
    MF.fig11(pd.read_parquet(T / "v13_h3_events.parquet")); FILES["half_life"] = MF.MANIFEST["11"]
    fig_estimands(J("v15_estimands.json"))
    import v15_numbers as VN
    fig_power(I, VN.power_series(J("v15_power.json"), J("v13_supplement.json")))
    fig_paths(VN.path_series(J("v15_h3.json")))
    for f in OUT.glob("*.png"):
        if f.name not in FILES.values():
            f.unlink()
    (OUT / "manifest.json").write_text(json.dumps({"tree": a.tree, "figures": FILES}, indent=1))
    print("manifest:", FILES)
