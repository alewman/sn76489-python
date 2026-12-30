<!-- SPDX-License-Identifier: MIT -->
# sn76489-python

> **Lineage:** **sn76489-python** → sn76489-rust · boards: sms-python, colecovision-python,
> megadrive-python, segacd-python, ti99-python · fixes start here and flow down by merges ·
> family charter

[![CI](https://github.com/alewman/sn76489-python/actions/workflows/ci.yml/badge.svg)](https://github.com/alewman/sn76489-python/actions/workflows/ci.yml)

The SN76489 is Texas Instruments' sound chip with three square-wave tones and one noise
channel, each with a 4-bit volume. Sega used it in the SG-1000 and built copies of it into the
video chips of the Master System, the Game Gear and the Mega Drive (Genesis); the ColecoVision,
the BBC Micro and the TI-99/4A carry it or a close relative. This repository is that chip in
plain Python as a reference: it was written from manuals and one hardware capture, not from
another emulator, and every rule in the code names its document section or says it is a choice.

**Choose this repository** to learn how the chip works and what is not known about it, or to
build a machine in Python. For a Rust program use
[sn76489-rust](https://github.com/alewman/sn76489-rust). To play games, use a whole-machine
emulator: this is one chip, and it produces numbers, not sound.

## What works, and what does not

**Works.** Five parts, each a record of data: `SN76489AN` (the TI chip of the SG-1000 and
SC-3000), `SEGA_VDP_PSG` (Mark III, Master System), `GAME_GEAR_PSG` (with the stereo
register), `YM7101_PSG` (Mega Drive, with its test bits) and `TMS9919`, also named `SN94624`
(the TI-99/4A's). TI's SN76489A and SN76496 are the first of these under other names, and import
as such. The write protocol, tones, both kinds of noise, the 2 dB volume steps and
save states are there. Output is a left and right level for each tick of the chip's divider.

**Not here.** Everything after the chip's output pin: the console's filter and mixer, volts,
conversion to a sound card's rate (a machine built on the core does that). Other relatives of
the chip; timing finer than one tick. It is not on PyPI, and its API may still change.

**Not known.** Only one check comes from a real chip: the TI part's white noise, against a
capture from a BBC Micro. **No recording of any Sega console's sound chip is in hand, so
nothing here is claimed exact to a console.** Sega's noise sequence rests on a community
account whose captures are not public; the volume curve is the manuals' nominal one; six
behaviours (what a tone period of 0 does, the state at power-on) are recorded decisions, not
evidence, held as data so that a measurement changes a value, not the code; one makes sample
playback 6 dB quieter than SMS Power's account has it ([the table](docs/what-is-known.md)).

## A short example

```console
git clone https://github.com/alewman/sn76489-python
cd sn76489-python
python -m pip install -e '.[dev]'  # Python 3.11 or newer (the checks run on PyPy 3.11); no dependencies
```

```python
import wave

from sn76489_python import CLOCKS_PER_SAMPLE, SEGA_VDP_PSG, SN76489

CLOCK = 3_579_545  # the Master System's clock, in Hz
psg = SN76489(SEGA_VDP_PSG)
psg.write(0x8E)  # choose tone 0 and give the low four bits of its period
psg.write(0x0F)  # the high six bits: period 254, which is 440 Hz
psg.write(0x90)  # tone 0 at full volume (this part starts silent)
psg.run(CLOCK)  # one second
levels = [left for left, _right in psg.take_samples()]  # one level per 16 clocks

assert len(levels) == CLOCK // CLOCKS_PER_SAMPLE
assert sum(after > before for before, after in zip(levels, levels[1:])) == 440
pcm = bytearray()
for start in range(0, len(levels) - 4, 5):  # average five levels: 44,744 samples a second
    pcm += int(sum(levels[start : start + 5]) * 1600).to_bytes(2, "little", signed=True)
with wave.open("a440.wav", "wb") as wav:
    wav.setparams((1, 2, CLOCK // CLOCKS_PER_SAMPLE // 5, 0, "NONE", "not compressed"))
    wav.writeframes(bytes(pcm))  # mono, 16 bits
```

`a440.wav` is one second of the A above middle C as a square wave. The program writes bytes
to the chip's one port, as a game does, and `run()` advances it by clocks of the machine. A
level runs from 0.0 (silence) to 4.0 (four channels at full volume). The averaging is the
example's, not the core's: the crudest conversion to a rate a sound card plays.

## How it is tested, and what each test proves

Each test is named with the place its expected answers came from. All of them compare numbers,
the level at each tick, exactly and with no tolerance. That can show the logic agrees with a
document or a capture; it cannot show what the chip sounds like through a console, and this
core has not been compared with a recording of one, by ear or by spectrum.

| Test | Its answers came from | Passing shows | It cannot show |
| --- | --- | --- | --- |
| `test_capture.py`, 4 tests | a capture from a real SN76489 in a BBC Micro, published by John Kortink in 2002 | the TI part's white noise equals the capture on 32,767 of 32,767 bits | anything about Sega's parts; where the sequence starts after a write, or its polarity (the capture fixes neither) |
| `test_manuals.py`, 130 | Texas Instruments' data sheets and Sega's manuals | the core does what the makers told programmers: all 51 notes and 33 noise rows of the Game Gear manual's tables, the volume steps, the stereo bits | what the manuals leave out, which is most of what is disputed |
| `test_community.py`, 41 | SMS Power's account of Sega's part, by people who tested consoles | agreement with that account: the noise rule, which bytes reach which register | that the account is right; its captures are not published |
| `test_tms9919.py`, 13 | TI's programming guide and schematic for the TI-99/4A | the pitch formula for every period from 1 to 1,023 | that part's noise and READY time |
| `test_provisional.py`, 48; `test_contract.py`, 26; `test_state.py`, 47 | this repository itself: its recorded decisions, its documented API, a run compared with the same run saved and reloaded | a decision cannot change unnoticed; machines can rely on the calls; a save state is complete | anything about hardware |
| `validation/closed_box.py` | Nuked-PSG, another model of the Mega Drive's part, run without reading its source | where the two differ: 19 of 51 write sequences are identical at every tick, and the rest differ in eight listed ways | which of the two is right |

Results at commit `508cdb1` on 2026-12-22, PyPy 3.11: 290 tests pass; a fresh clone passes
288 and skips 2 that read fetched files (the capture is still compared by checksum). The
checks can fail: 41 faults were put into copies of the code one at a time and every one was
noticed (`78ec1bf`, 2026-12-07; no code has changed since). On 2026-12-30, 19 tests were added
for rules a fault could still break unnoticed: a fresh clone now passes 317, with ten more for the fault runner and the fetch script. docs/status.md has every count.

```console
python -m pytest -q                            # every test, about 10 s
python scripts/fetch_references.py             # the capture and the pinned documents
python validation/faults.py                    # the 41 faults, about 3 minutes
python validation/closed_box.py --sweeps       # needs the separately built GPL harness
```

## Where it sits in the family

This is one of a family of emulators that keeps versions of each part. The Python one (this)
is the specification, where hardware behaviour is defined and corrected;
[sn76489-rust](https://github.com/alewman/sn76489-rust) transcribes it line by line and must
match it at every tick. A bug found in the Rust version is reported here, fixed here, and
carried down by merges. The family's Master System, ColecoVision, Mega Drive, Sega CD and
TI-99/4A machines in Python (not public) depend on this core; docs/status.md has their pins.

## More to read

- [docs/spec.md](docs/spec.md): the chip's behaviour, each statement with its source;
  [docs/phase0.md](docs/phase0.md): every source, its licence, and what it can settle.
- [docs/what-is-known.md](docs/what-is-known.md): every behaviour by part, the provisional
  decisions, why sample playback is quieter; [docs/claims.md](docs/claims.md): claim by claim.
- [docs/validation.md](docs/validation.md): what was run and what it showed, and the
  recordings still needed; [docs/status.md](docs/status.md); [docs/api.md](docs/api.md).
- [docs/provenance.md](docs/provenance.md), [docs/restart.md](docs/restart.md): where each
  fact came from, what was not read and why, the rules the core was rebuilt under.

## Licence and credits

MIT; see [LICENSE](LICENSE). No code was ported from anywhere. Nothing from outside is
committed: the capture and the documents are fetched by script.
**History.** This core was rebuilt in November 2026. Its predecessor followed a GPL-licensed
model's source code too closely to be published under the MIT licence, and was withdrawn.
This version is written from manufacturer documents and hardware measurements under the rules
in [docs/restart.md](docs/restart.md); the model is only run, as a closed box, to find
differences.

- **John Kortink** captured the white-noise sequence of the SN76489 in a BBC Micro and worked
  out the rule that produces it ("SN76489 sound chip details", 2002). The discrete variant's
  noise is his finding, and it is the only hardware capture this core is judged against.
- **Maxim** (SMS Power) wrote the account of Sega's part that most of this rests on, with
  captures by **Charles MacDonald**.
- Texas Instruments' data sheets and Sega's Mark III, Game Gear and Genesis manuals are cited
  and quoted a sentence at a time; none is reproduced.
- **Nuked-PSG** (Nuke.YKT, GPL-2.0-or-later) was run as a closed box and its source was not
  read; it is built outside this repository and nothing from it is here. **MAME's `sn76496`
  device** (BSD-3-Clause, Nicola Salmoria) was read and not run. Genesis Plus GX, Gearsystem,
  BlastEm, openMSX and the earlier core were neither run nor read (docs/validation.md).
- The core grew from the sound generator that sms-python carried before it adopted a core
  (sms-python `db518bd`, 2026-09-18), written from Maxim's page and TI's data sheet. It lived
  in `seed/` during the build and remains in this repository's history. docs/validation.md
  says which of its tests were kept and which were corrected, and why.
