# SPDX-License-Identifier: MIT
"""The TMS9919 (SN94624) of the TI-99/4A, against Texas Instruments' own documents.

Spec section 16. The sources, both TI's (tier 2), in ti99-python's reference tree:

- [CTD] "TI-99/4A Console and Peripheral Expansion System Technical Data", the
  schematic sheet with U511 (PDF page 67, read as a 300-dpi page image): the sound
  chip's CLK pin takes "3.5MHZ" through W104 or GROMCLK through W502, with the note
  "SN76489 USES 3.58 MHZ CLOCK SUPPLIED THRU W104 COAX / SN94624 USES 447 KHZ
  SUPPLIED THRU W502"; its READY pin joins the console's READY/HOLD line.
- [GPL] "GPL Programmer's Guide", appendix C, "Sound Generator Chip (SGC) Control
  Summary": "N = 111860 / f"; "The lowest frequency possible is 110 Hz and the
  highest is 55,938 Hz"; attenuation "A = attenuation/2", 1000 = 16 dB, 1111 = off.

GROMCLK is the TMS9918A's master clock divided by 24: 10,738,635 / 24 = 447,443
(ti99-python docs/video-and-sound.md; [CTD] fig. A says "447 kHz"), and the
"3.58 MHz" is the same crystal divided by 3, 3,579,545.
"""

from __future__ import annotations

import random
from itertools import pairwise

import pytest
from helpers import changes, solo, write_tone, write_volume

from sn76489_python import SN76489, SN76489AN, SN94624, TMS9919

VDP_CRYSTAL = 10_738_635
GROMCLK = VDP_CRYSTAL / 24  # 447,443.125 Hz
SN76489_CLOCK = VDP_CRYSTAL // 3  # 3,579,545 Hz


def test_both_names_are_one_part():
    # C10: TI's block diagram says TMS9919, its schematic and MAME say SN94624.
    assert SN94624 is TMS9919


def test_a_tick_is_two_input_clocks():
    psg = SN76489(TMS9919)
    psg.run(1)
    assert psg.take_samples() == []
    psg.run(1)
    assert len(psg.take_samples()) == 1
    psg.run(447_443)
    assert len(psg.take_samples()) == 447_443 // 2


def tone_cycle_clocks(value: int) -> float:
    """Input clocks per full cycle of tone 0 at tone value ``value``, measured."""
    psg = solo(TMS9919, 0)
    write_tone(psg, 0, value)
    ticks = 2 * value * 6 + 4
    psg.run(ticks * TMS9919.clocks_per_tick)
    levels = [pair[0] for pair in psg.take_samples()]
    edges = changes(levels)
    half_cycles = [b - a for a, b in pairwise(edges)]
    # A square wave: every half cycle the same length (after the first reload).
    assert len(set(half_cycles[1:])) == 1, half_cycles
    return 2 * half_cycles[-1] * TMS9919.clocks_per_tick


@pytest.mark.parametrize("value", [1, 2, 3, 100, 254, 1017, 1023])
def test_the_gpl_guides_formula(value):
    # [GPL] C-3: N = 111860 / f. With GROMCLK as the input clock the cycle is 4N
    # input clocks, f = 447,443 / 4N = 111,860.8 / N.
    cycle = tone_cycle_clocks(value)
    assert cycle == 4 * value
    f = GROMCLK / cycle
    assert f * value == pytest.approx(111_860, rel=1e-5)


def test_the_gpl_guides_range():
    # [GPL] C-4: "The lowest frequency possible is 110 Hz and the highest is
    # 55,938 Hz." The lowest is N = 1017 (TI BASIC's limit of 110 Hz; the 10-bit
    # register reaches 1023, 109.3 Hz); the highest, N = 2, comes to 55,930 Hz,
    # 0.015 % from the printed figure (TI's rounding, not a different divider: a
    # divide-by-16 would give 1/8 of it).
    assert GROMCLK / tone_cycle_clocks(1017) == pytest.approx(110, abs=0.01)
    assert GROMCLK / tone_cycle_clocks(2) == pytest.approx(55_938, rel=2e-4)


def test_the_schematics_two_parts_are_interchangeable():
    # [CTD] PDF page 67: the console takes either an SN76489 at 3.58 MHz (W104) or
    # an SN94624 at 447 kHz (W502); the same programs ran on both. Fed the same
    # writes at the same moments, the two produce the same output, level for level.
    rng = random.Random(9919)
    ti_chip = SN76489(TMS9919)
    discrete = SN76489(SN76489AN)
    for _ in range(400):
        gromclk = rng.randrange(0, 400)
        ti_chip.run(gromclk)
        discrete.run(gromclk * 8)  # 3,579,545 = 447,443.125 x 8
        value = rng.randrange(256)
        ti_chip.write(value)
        discrete.write(value)
    ti_chip.run(20_000)
    discrete.run(160_000)
    assert ti_chip.take_samples() == discrete.take_samples()


def test_ready_lasts_as_long_as_the_discrete_chips():
    # The discrete chip holds READY about 32 input clocks (spec 3.8, TI's data
    # sheet). Interchangeable on one board, the SN94624 is taken to hold it for the
    # same time: 4 clocks of 447 kHz = 32 of 3.58 MHz = 8.94 us. PROVISIONAL (D14,
    # U16); MAME's SN94624 holds it 4 input clocks too (emulator tier).
    assert TMS9919.ready_clocks * 8 == SN76489AN.ready_clocks
    assert TMS9919.ready_clocks / GROMCLK == pytest.approx(SN76489AN.ready_clocks / SN76489_CLOCK)


def test_attenuation_as_the_gpl_guide_prints_it():
    # [GPL] C-3: "A = attenuation/2 (e.g. A=0000 = 0 db = highest volume; A=1000 =
    # 16 db = medium volume; A=1111 = 30 db = off)". 30 dB is the 2 dB step's
    # last value; the data sheet's Table 1 calls code 15 off (spec 7.2).
    for attenuation, decibels in ((0, 0), (8, 16)):
        psg = SN76489(TMS9919, silent_start=True)
        write_tone(psg, 0, 1)
        write_volume(psg, 0, attenuation)
        psg.run(8)
        top = max(pair[0] for pair in psg.take_samples())
        assert top == pytest.approx(10 ** (-decibels / 20))
    psg = solo(TMS9919, 0)
    write_volume(psg, 0, 15)
    psg.run(2_000)
    assert {pair[0] for pair in psg.take_samples()} == {0.0}
