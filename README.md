# The Detection Limit of In-Play Market-Versus-Model Comparisons Under Cluster Dependence

Working paper by Jinlai Zhang, Information School, University of Washington. Version 1.8, November 2026. Not peer reviewed.

The paper and its appendix are in [`paper/`](paper).

## What the study does

Prediction-market prices are often compared with statistical models. An in-play market gives thousands of prices per game, but every price in a game is scored against the same final outcome. This study measures what that does to a market-versus-model comparison.

- **Data.** Polymarket in-play prices for all 85 games of the 2026 NBA playoffs (248,100 price ticks, 15 series).
- **Benchmark.** A logistic win-probability model that was specified before the price data were retrieved.
- **Unit of resampling.** With ticks treated as independent, the market's Brier advantage was +0.0049 (95% CI +0.0045 to +0.0053). With series as clusters (wild cluster bootstrap-t), the interval was 48 times as wide and included zero (P=.59).
- **Detection limit.** At the series level, 1 postseason could detect a Brier difference of 0.026 or more. This is 41% of the market's skill over the base rate.

## What is in this repository

| Path | Content |
|---|---|
| `paper/` | Manuscript and Multimedia Appendix 1, as PDF and docx |
| `nba_scrapers/` | Data collection and analysis scripts |
| `compute_elo.py`, `compute_elo_nba.py` | Elo ratings |
| `deliverables/paper_v1.*/` | Scripts that write the manuscript from the result files, and the figures |
| `data/` | Result files (JSON) that the manuscript scripts read |
| `THIRD_PARTY_NOTICES.md` | Third-party software behind the trade record |
| `MANIFEST.txt` | SHA-256 of every file |

A script writes every number in the manuscript from the result files. The number layers hold asserts for the claims in the text, so the build stops if the text and the results disagree. The scripts of v1.8 import the text and number modules of every version back to v1.2. This is why the scripts of 7 versions are here.

## What is not in this repository

- **Raw and tick-level data.** The market data are public transaction records of the Polymarket exchange contracts on the Polygon blockchain. The game data are public ESPN play-by-play records. The manuscript scripts also read tick-level tables, so the manuscript cannot be rebuilt from this repository alone.
- **Six scripts that import the poly_data pipeline.** See `THIRD_PARTY_NOTICES.md`.
- **Internal working notes.**

Some scripts contain absolute paths from the author's machine.

## Third-party software

The fills of the newer exchange contract were read with [poly_data](https://github.com/warproxxx/poly_data), which is under the GNU General Public License, version 3. `THIRD_PARTY_NOTICES.md` says what was used and what is our own work.

## License

No license has been chosen yet. Until then, all rights are reserved by the author.

## Citation

Zhang J. The Detection Limit of In-Play Market-Versus-Model Comparisons Under Cluster Dependence: Minimum Detectable Effect Study. Working paper, version 1.8. 2026.
