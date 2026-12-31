<!-- SPDX-License-Identifier: MIT -->
# Claims

Each claim the repository makes, with the evidence for it and the tier of that
evidence. Tiers are [phase0.md](phase0.md)'s: 1 a capture from hardware, 2 the
manufacturer, 3 a community document checked on hardware, 5 an emulator. Section
numbers are [spec.md](spec.md)'s. "Checked by" names what was run on 2026-11-12;
all of it passed on PyPy 3.11 unless a difference is stated. The current counts,
with their commits and dates, are in [status.md](status.md); the same ground as one
table of behaviours by part is [what-is-known.md](what-is-known.md).

**Not claimed anywhere:** that any variant is exact to a console; that the
Sega variants' noise, volume curve, tone value 0, power-on state or test bits
match hardware; that the core equals any other emulator.

## Claims with evidence above the emulator tier

| # | Claim | Evidence | Tier | Checked by |
|---|---|---|---|---|
| 1 | `SN76489AN` white noise equals John Kortink's capture of a BBC Micro's chip: 32,767 of 32,767 bits, inverted, at rotation 20,863 | the capture itself (S9) | 1 | `tests/test_capture.py` |
| 2 | Its noise register has 15 stages and its periodic noise pulses once in 15 shifts | S9 | 1 | `test_capture.py`, `test_manuals.py` |
| 3 | The register map, the latch and data bytes, the two-byte tone load [2, 3] | TI data sheet, Sega's manuals | 2 | `test_manuals.py` |
| 4 | A tone value n gives a cycle of exactly 32n input clocks, for all 51 notes of the Game Gear manual and for n = 1 [5.2, 5.5] | Sega's Game Gear manual, psg-6 and psg-7 | 2 | `test_manuals.py` |
| 5 | Tones have a 50 % duty [5.3] | the same, psg-7 | 2 | `test_manuals.py` |
| 6 | Sixteen attenuation steps of 2 dB, the last one off; channels are summed [7] | TI Table 1, Sega's tables | 2 (nominal: TI gives tolerances) | `test_manuals.py` |
| 7 | Noise shifts at N/512, N/1024, N/2048, or once per cycle of the third tone's output [6.1] | TI Table 3 as S2 prints it, Sega's manual | 2 | `test_manuals.py` |
| 8 | On Sega's parts periodic noise is one pulse in 16, matching all 33 rows of the manual's synchronous-noise table [6.2.1, 6.2.2] | Sega's Game Gear manual, psg-7 and psg-8 | 2 | `test_manuals.py` |
| 9 | A write to the noise control clears the shift register [6.4.1] | TI data sheet, Sega's manual | 2 | `test_manuals.py` |
| 10 | The Game Gear's stereo register: eight bits, each one channel to one side, all set at power-on [9] | Sega's Game Gear manual, main-4 | 2 | `test_manuals.py` |
| 11 | The Game Gear is silent after power-on [10.1] | the same, psg-1 | 2 | `test_manuals.py` |
| 12 | Maxim's worked write sequences; a latch byte alone moves a tone [3.2] | SMS Power wiki (S6) | 3 | `test_community.py` |
| 13 | A data byte reaches the attenuation and noise registers on Sega's parts [3.6] | S6 | 3 | `test_community.py` |
| 14 | Sega's white noise follows the rule "16 stages, taps 0 and 3, reset to the top bit" [6.2.4]. This is agreement with a rule; **no capture of a Sega part exists** | S6 | 3 | `test_community.py` |
| 15 | Every noise write restarts the register, even an unchanged value [6.4.2] | S6, S24 | 3 | `test_community.py` |
| 16 | Sega's Master System parts start silent with zeroed registers [10.2] | S6, hedged in the source | 3 | `test_community.py` |
| 17 | The discrete chip is not silent at power-on [10.4] | MacDonald's SC-3000H notes (S10) | 3 | `test_community.py` |
| 18 | `TMS9919` (= `SN94624`): a tone value N is a cycle of 4N input clocks, so at GROMCLK (447,443 Hz) f = 111,860.8 / N, TI's "N = 111860 / f", for N = 1 to 1023; fed one eighth of the SN76489AN's clock it gives the SN76489AN's output level for level [16.2] | TI's GPL Programmer's Guide (S25), TI's console schematic (S26) | 2 | `test_tms9919.py` (2026-12-03) |
| 19 | `SN76489A`, `SN76496`, `SN76496A` are the SN76489AN's data: f = N / 32n, 32 clocks a write, the same attenuation and feedback tables [17] | TI's data sheets S1 and S2 | 2 | `test_ti_names.py` (2026-12-30) |

## Provisional: decisions, not evidence

Held as data on `PSGVariant`. The tests pin them so a change is seen; they prove
nothing about hardware.

| # | Behaviour | Basis | Tier |
|---|---|---|---|
| P1 | Tone value 0 on Sega's parts behaves as value 1 (D3) | MAME's note, "Verified on SMS hardware", against Maxim | 5 |
| P2 | Tone value 0 on the discrete chip is a period of 1,024 (D4) | MAME's note; an inference from TI's description | 5 |
| P3 | The discrete chip powers on at attenuation 0 with tone values 0 (D5) | that it sounds: S10, tier 3. The values: MAME | 5 |
| P4 | Tone 0 is latched at power-on (D6) | Maxim's 2003 text; MAME says otherwise | 3, disputed |
| P5 | A data byte reaches attenuation and noise on the discrete chip | MAME | 5 |
| P6 | `write_test`: bit 9 enables, bits 11-10 choose the channel whose level replaces all four outputs (D7) | one paragraph on Plutiedev, hardware not named | 3, untested |
| P8 | `TMS9919` holds READY 4 input clocks, the discrete chip's 8.94 us; its noise, tone value 0, data bytes and power-on are the discrete chip's (D14) | READY: TI's 4 clocks for the SN76494 (S2, 4-42), whose design is described alike. The rest: the interchangeable fitting of S26; MAME (S19) agrees | READY 2, for the sister part; the rest 5 |
| P9 | The `SN76496`'s noise sequence, tone value 0, data bytes and power-on state are the SN76489AN's (D15) | TI's "replacement for the SN76489A in all applications" (S2), which names none of them | 2, by implication |
| P7 | Sample playback (a channel at tone value 0 or 1) averages half the channel's level | follows from claim 4 and P1 | as those |

## Choices: nothing speaks to them

Unsigned levels (polarity); a write takes effect at the next tick; the starting
state of counters, flip-flops and divider; a new tone value waits for the next
reload; noise at rate 3 shifts when the third tone rises; after a noise write the
output is the register's last stage and the rate divider is not restarted; the
fixed-rate divider stands still during rate 3; `write_stereo` does nothing off the
Game Gear. Each is labelled CHOICE in the code and pinned in
`tests/test_provisional.py` or `tests/test_manuals.py`.

## Claims about the checks themselves

| # | Claim | Evidence |
|---|---|---|
| C1 | Each rung can fail: 41 deliberate faults, every one noticed; rung 0 notices 5, rung 1 5, rung 2 13, rung 3 13, the provisional tests 16, the TI-99/4A tests 10 (5 of them the TMS9919's own faults, noticed by nothing else), the save-state tests 14 (noticed by none of these others). `tests/test_steps.py`, added later, notices 38 | `validation/faults.py`, run 2026-11-12 with 22, 2026-12-03 with 27, 2026-12-07 with 41 (this row said 27 until 2026-12-22; [validation.md](validation.md), "Save states", has the run) |
| C2 | Against Nuked-PSG run as a closed box, `YM7101_PSG` is identical at every tick on 19 of 51 streams, and differs on the rest in the ways [validation.md](validation.md) lists | `validation/closed_box.py --sweeps`, run 2026-11-12. Tier 5: a detector |
| C3 | Timing differences 2 to 5 of that list account for all of the difference on 24 more streams; 8 are left: 4 test-override, 4 that leave noise rate 3 for a fixed rate. 6 left with the fitted rule for rate 3 (FITTED to the model's output): the 4 test-override, and 2 with one tick each unexplained. TI's block diagram draws a fixed divide-by-16 without a control input; what the second divider does at a rate change and at rate 3 is not drawn. The core's rule is a CHOICE, and fits the closed box best of the three tried (spec section 15, U19) | the same; `validation/as_observed.py`; `closed_box.py --divider fitted`, run 2026-12-30; [validation.md](validation.md), rung 5 |
| C4 | Nuked-PSG's source was not read; the harness uses only calls declared in its header | `nuked_harness.c`, now nuked-harness's `psg-stream` (a GPL tool outside this repository, `$EMU_TOOLS_GPL/tools/nuked/build/psg-stream`); the header's state structure was visible and is not used |
| C5 | One value was chosen after seeing the closed box: the tone flip-flops start set (the seed's value), because the first comparison was inverted. It is a choice with no source either way. No other constant was tuned to a detector | git history: commit "Rung 5: Nuked-PSG as a closed box, and the starting state taken from the seed" |
| C6 | MAME's device was read (BSD-3-Clause) and not run | validation.md |
| C7 | The live SMS Power page equals the snapshot the spec was written from | fetched 2026-11-12, same SHA-256 |

## What has no evidence at all

Rung 4 is empty: no recording of a Sega console's PSG exists here. Until one does,
claims 12 to 16 and every provisional row stand at the tier shown and no higher.
