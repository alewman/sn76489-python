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

**The fault runner, 2026-12-30** (CPython 3.13.18, a fresh clone): `validation/faults.py` now calls
a fault that does not import BREAKS and one that runs into the time limit NOT JUDGED; the first
used to count as noticed by all seven files, and the second had no limit. The counts did not
change: 41 of 41, by file as above. All tests: 296 passed (eight new, `tests/test_faults.py`), 2
skipped. Two more came later that day (`tests/test_fetch_references.py`: a download that was cut
short is not kept).

**Nineteen more tests, 2026-12-30** (CPython 3.13.18, no `reference/`): 307 pass, 2 skipped,
before the ten tests above were beside them (317 with them); lint and
format clean; `src/` unchanged. Every one-token fault the maker finds in `src/` was tried, 343: the
288 tests before noticed 329, the 307 notice 341, and the two left change nothing a caller can see.
Most of what was missed was on the right-hand side: a channel added wrongly there, or under the Mega
Drive's override, passed. `validation/faults.py`: 41 of 41, as before.
Tests by file then: `test_manuals.py` 130, `test_provisional.py` 48, `test_state.py` 47, the others as above.

**Four more tests, 2026-12-31**: whole lines left out, one name for another and two arguments exchanged
were tried on the commit before the divider trial, all 565 the maker finds: the tests missed 29, with
the new ones 23, and those change no level and no state on any of the five parts (one drops `__all__`
from `chip.py`). What was missed: a list in a save state that holds something not an integer, and a
loaded tone counter at zero beside others still counting. Then one closing draw of 200 of all four kinds
(seed 20270102, same commit): 193 noticed, 4 missed (they change nothing either), 3 stop the import.

**TI's other names, 2026-12-30** (CPython 3.14, no `reference/`): `SN76489A`, `SN76496` and
`SN76496A` are aliases of `SN76489AN` (spec section 17). 329 pass, 2 skipped (12 new,
`tests/test_ti_names.py`); `validation/faults.py`: 43 of 43 (two new, one for each new name);
`validation/mame_names.py`: MAME's SN76489A and SN76496 identical on three seeds.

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
| sn76489-rust (public) | transcribes the core | `78ec1bf` (since 2026-12-22) | its `scripts/fetch_sn76489python.sh` and `docs/status.md` |
| colecovision-python | `SN76489AN` | `78ec1bf` | its `pyproject.toml` |
| sms-python | the four Sega parts | `1379eff` (2026-11-24: before the TMS9919 row and save states) | its `pyproject.toml` |
| ti99-python | `TMS9919` | `7354593` | its `scripts/pin_cores.py` |
| megadrive-python (`YM7101_PSG`), segacd-python | the core | no fixed commit: an unpinned dependency, installed from a checkout beside them | their `pyproject.toml` |

The five machines are not public. Waiting to travel: nothing in behaviour. sn76489-rust
seeds 40 of the 41 faults here; the other, "a short list taken", cannot be written in Rust.

## Branches

`main` is the only line. The documentation pass of 2026-12-22 that wrote this file sits on
`508cdb1` and changes documents only.

## Owed

- **A recording of a Sega console's sound chip.** validation.md lists nine probes that would
  settle most of the unknowns (decision D8).
- MAME's `sn76496` device was read and not run (validation.md); a run as a second detector is
  open.
- megadrive-python and segacd-python should name the commit of this core they are tested with.
- `src/sn76489_python/chip.py`'s opening comment still says "What differs between the four
  parts"; there are five since 2026-12-03 (`variants.py` and spec.md section 1 now say so).
