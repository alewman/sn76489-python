<!-- SPDX-License-Identifier: MIT -->
# Status

Written 2026-12-22 from runs made that day and from the records named in each row. The code is
at `78ec1bf` (2026-12-07); the one later commit, `508cdb1` (2026-12-12), changed only the
README (`git diff 78ec1bf 508cdb1 --stat`). Version 0.1.0.dev0, not on PyPI.

What each check compares and what it cannot see is in [validation.md](validation.md); what
each behaviour rests on is in [claims.md](claims.md) and [what-is-known.md](what-is-known.md).

## Every check

Commands run from the repository root in a virtual environment with `pip install -e '.[dev]'`.
"Rerun" means run for this document on 2026-12-22 at `508cdb1`, on a shared Linux machine.

| Check | Command | Count | Commit | Date |
| --- | --- | --- | --- | --- |
| All tests, PyPy 3.11, both optional files present | `python -m pytest -q` | 290 passed | `508cdb1` | 2026-12-22, rerun |
| All tests, PyPy 3.11, after `python scripts/fetch_references.py` | the same | 289 passed, 1 skipped | `508cdb1` | 2026-12-22, rerun |
| All tests, PyPy 3.11, a fresh clone (no `reference/`) | the same | 288 passed, 2 skipped | `508cdb1` | 2026-12-22, rerun |
| All tests, CPython 3.14, a fresh clone | the same | 288 passed, 2 skipped | `508cdb1` | 2026-12-22, rerun (the first recorded CPython run) |
| Lint and format | `ruff check . && ruff format --check .` | clean, 15 files | `508cdb1` | 2026-12-22, rerun |
| Faults put in on purpose | `python validation/faults.py` | 41 of 41 noticed | the child of `592ebce` that corrected the count of parts in `variants.py`'s opening comment | 2026-12-22, rerun (also 2026-12-07 at `78ec1bf`) |
| Closed-box comparison with Nuked-PSG | `python validation/closed_box.py --sweeps` | 19 of 51 streams identical at every tick; the differences are validation.md's eight | `508cdb1` | 2026-12-22, rerun (22 s; exit status 0) |
| Pinned references fetch and are the bytes read | `python scripts/fetch_references.py` | 0 mismatched, 0 missing (the 24 MB die photograph skipped: `--large`) | `508cdb1` | 2026-12-22, rerun |
| Continuous integration (PyPy 3.11: tests, lint, format) | `.github/workflows/ci.yml` | success | `508cdb1` | 2026-12-12 |

The two skipped tests are in `tests/test_capture.py`: one reads Kortink's capture from
`reference/kortink/white_noise.bin` (fetched by `scripts/fetch_references.py`), the other reads
SMS Power's two noise files from an sms-python checkout beside this one (or at `SMS_PYTHON_DIR`),
which the fetch script does not supply. The comparison with the capture by its SHA-256 always
runs, so a fresh clone still checks all 32,767 bits.

Tests by file at `508cdb1`: `test_contract.py` 26, `test_capture.py` 4, `test_manuals.py` 126,
`test_community.py` 41, `test_provisional.py` 36, `test_tms9919.py` 13, `test_state.py` 44.

Faults noticed, by file, of the 41 (2026-12-22, and the same on 2026-12-07): contract 5, capture 5, manuals 13, community
13, provisional 16, TMS9919 10, save states 14 (each saved field left out of `load_state`, and
two refusals dropped). Earlier runs: 22 of 22 on 2026-11-12, 27 of 27 on 2026-12-03.

## What has not been rerun, and why that is safe

- The rows at `508cdb1`: since then one word of a comment in `src/` has changed (`variants.py`'s
  opening line) and nothing in `tests/` or `validation/`. The tests and lint were run again on
  that change: 288 passed, 2 skipped (PyPy 3.11, no `reference/`); clean.
- `closed_box.py` needs a GPL harness that is built outside this repository (the family's GPL
  tools, found through the `EMU_TOOLS_GPL` environment variable). It is not part of continuous
  integration and exits with status 3 where the harness is absent.
- Nothing here has been compared with a recording of a console. There is none
  (validation.md, "Rung 4").

## Upstream and downstream

There is no upstream: hardware behaviour is defined here.

| Who | Uses | At | Checked in |
| --- | --- | --- | --- |
| sn76489-rust (public) | transcribes the core | `7354593`, plus the save states of `78ec1bf` carried without moving the pin | its `scripts/fetch_sn76489python.sh` and `docs/status.md` |
| colecovision-python | `SN76489AN` | `78ec1bf` | its `pyproject.toml` |
| sms-python | the four Sega parts | `1379eff` (2026-11-24: before the TMS9919 row and save states) | its `pyproject.toml` |
| ti99-python | `TMS9919` | `7354593` | its `scripts/pin_cores.py` |
| megadrive-python (`YM7101_PSG`), segacd-python | the core | no fixed commit: an unpinned dependency, installed from a checkout beside them | their `pyproject.toml` |

The five machines are not public. Waiting to travel: nothing in behaviour. sn76489-rust's pin
is one commit of code behind (`78ec1bf`, the save states, which it carried by hand); the 14
save-state faults added here on 2026-12-07 are not among the 27 it seeds.

## Branches

`main` is the only line; `origin/main` is `508cdb1`. `docs-2026-12-22` is the documentation
pass that wrote this file.

## Owed

- **A recording of a Sega console's sound chip.** validation.md lists nine probes that would
  settle most of the unknowns (decision D8).
- MAME's `sn76496` device was read and not run (validation.md); a run as a second detector is
  open.
- megadrive-python and segacd-python should name the commit of this core they are tested with.
- `src/sn76489_python/chip.py`'s opening comment still says "What differs between the four
  parts"; there are five since 2026-12-03 (`variants.py` and spec.md section 1 now say so).
