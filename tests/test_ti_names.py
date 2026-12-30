# SPDX-License-Identifier: MIT
"""TI's other names for the discrete chip, against TI's pages (spec section 17).

S1 is the data sheet "SN 76489 AN"; S2 the data sheet "SN76494, SN76494A, SN76496, SN76496A"
(D2801, June 1984, revised January 1989), cited by its printed page.
"""

from __future__ import annotations

import pytest
from helpers import changes, solo, write_tone

from sn76489_python import (
    SN76489,
    SN76489A,
    SN76489AN,
    SN76496,
    SN76496A,
    TMS9919,
)

NAMES = {"SN76489A": SN76489A, "SN76496": SN76496, "SN76496A": SN76496A}


@pytest.mark.parametrize("name", NAMES)
def test_the_names_are_one_part(name):
    # S1 page 1 (footnote); S2 page 4-37: "a replacement for the SN76489A in all
    # applications", "interchangeable".
    assert NAMES[name] is SN76489AN


@pytest.mark.parametrize("value", [1, 2, 254, 1023])
def test_the_sn76496s_tone(value):
    # S2 page 4-40: f = N / 32n for the SN76496, so a full cycle is 32n input clocks.
    psg = solo(SN76496, 0)
    write_tone(psg, 0, value)
    psg.run(32 * value * 4 + 64)
    edges = changes([left for left, _ in psg.take_samples()])
    assert (edges[-1] - edges[-3]) * SN76496.clocks_per_tick == 32 * value


@pytest.mark.parametrize("rate, clocks", [(0, 512), (1, 1024), (2, 2048)])
def test_the_sn76496s_fixed_noise_rates(rate, clocks):
    # C12: S1's Table 3 (N/512, N/1024, N/2048), eight times S2's printed row.
    # Periodic noise is one pulse in 15 shifts, one shift wide.
    psg = SN76489(SN76496, silent_start=True)
    psg.write(0xE0 | rate)
    psg.write(0xF0)
    psg.run(clocks * 15 * 3)
    edges = changes([left for left, _ in psg.take_samples()])
    assert (edges[1] - edges[0]) * SN76496.clocks_per_tick == clocks
    assert (edges[2] - edges[0]) * SN76496.clocks_per_tick == clocks * 15


def test_a_write_takes_32_clocks():
    # S2 page 4-42: "The SN76496 and SN76496A require approximately 32 clock cycles."
    assert SN76496.ready_clocks == 32


def test_the_part_without_the_divide_by_eight():
    # S2 pages 4-37, 4-40, 4-42: the SN76494 has f = N / 4n and 4 clock cycles a write.
    # There is no row for it; the TMS9919's row has these two numbers by another road
    # (spec 16, 17.5).
    assert (TMS9919.clocks_per_tick * 2, TMS9919.ready_clocks) == (4, 4)
