# Third-party software used for the trade record

This file belongs in any archive of the project's code (Multimedia Appendix 2). It says which part of the trade record comes from software that is not ours.

## poly_data

| | |
|---|---|
| Repository | https://github.com/warproxxx/poly_data |
| Version used | commit `cab11bd5a2fc41a67c4c643835a4766907208b55`, dated June 29, 2026 |
| Obtained | cloned on July 7, 2026, and never updated since |
| Changes to its files | none |
| License | GNU General Public License, version 3 (its `LICENSE` file and its README) |
| Cited as | the reference "warproxxx. poly_data …" in the manuscript |

The repository's `pyproject.toml` says MIT. Its `LICENSE` file and README say GPL-3.0. We follow the `LICENSE` file.

### What we used it for

1. **The market list.** Its markets stage (`update_utils/update_markets.py`) wrote the list of Polymarket markets from which we selected the NBA game-winner markets.
2. **The fills of the newer exchange contract.** Its chain stage (`update_utils/update_chain.py`) read every fill of the newer contract through the Envio HyperSync service.
3. **Labeling.** Its function `_processed_df` (`update_utils/process_live.py`) matched each fill of both contracts to its market and outcome token and computed its price.
4. **Helper code.** Our scanners for the older contract import the output format and small helper functions from `update_utils/update_chain.py`.

The pipeline reads only the newer contract, and its README says so. The games that our first collection missed were not an error of the pipeline. We did not check our list of games against the schedule.

### What is ours

Decoding of the older contract's events, the 2 scans of the older contract through public JSON-RPC endpoints, the NBA filter, the play-by-play collection, the models, all statistics, and the manuscript.

### Project scripts that import poly_data

| Script | What it imports | What it does |
|---|---|---|
| `poly_data/_nba_extract.py` | `_processed_df` | Selects and labels the NBA fills of the newer contract |
| `poly_data/_v1_chain_scan.py` | helpers from `update_chain` | Constants and loaders for the older contract; HyperSync reader, not used for the scans in the sample |
| `poly_data/_v1_rpc_scan.py` | `COLUMNS`, `_fmt_ts`, `_now` | JSON-RPC scanner that made the 2 scans of the older contract |
| `poly_data/_v1_rpc_slice.py` | helpers from `update_chain` | First draft of the scanner, replaced by `_v1_rpc_scan.py` |
| `poly_data/_v1_validate.py` | `_processed_df` | Checks after a scan |
| `nba_scrapers/_rebuild_v1merged.py` | `_processed_df` | Labels the older contract's fills and merges the 2 records |

The first 5 scripts sit inside the pipeline's folder. That folder is not tracked in the project's repository.

The public release does not contain any of these 6 scripts (`make_release.py` leaves them out).

### What an archive must carry

- If the archive contains any file of poly_data, it must also contain poly_data's `LICENSE` file, unchanged, and this notice.
- The 6 scripts above import GPL-3.0 code. Under that license, a work based on GPL-3.0 code must be distributed under the same license. Whether these 6 scripts are released under GPL-3.0 has not been decided. This is the author's decision, and this file is not legal advice.
