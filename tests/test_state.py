# SPDX-License-Identifier: MIT
"""Save states (docs/api.md, "Save states"): a chip saved part way through a run and
loaded into a fresh chip of the same part continues exactly as the chip that was never
interrupted, level for level; the loaded chip saves the same value again; a state of
another part, version or shape is refused before anything changes.

Every field of ``SN76489.STATE`` is a seeded fault in validation/faults.py (left out of
``load_state``); these tests catch each one.
"""

from __future__ import annotations

import random

import pytest
from helpers import variant_id

from sn76489_python import GAME_GEAR_PSG, SEGA_VDP_PSG, SN76489, SN76489AN, TMS9919, YM7101_PSG

ALL = (SN76489AN, SEGA_VDP_PSG, GAME_GEAR_PSG, YM7101_PSG, TMS9919)


def stream(seed: int, writes: int = 400) -> list[tuple[int, str, int]]:
    """(input clocks to run first, port, byte): the write port, the Game Gear's stereo
    port and the Mega Drive's test bits, with every register and noise rate 3 reached,
    runs of odd lengths (so the tick remainder is not 0) and long enough runs for the
    noise divider and the tone counters to stand anywhere."""
    rng = random.Random(seed)
    out = []
    for _ in range(writes):
        roll = rng.random()
        if roll < 0.04:
            out.append((rng.randrange(0, 900), "stereo", rng.randrange(256)))
        elif roll < 0.07:
            out.append((rng.randrange(0, 900), "test", rng.randrange(0x1000)))
        elif roll < 0.2:
            out.append((rng.randrange(0, 900), "port", 0xE0 | rng.randrange(8)))  # noise
        else:
            out.append((rng.randrange(0, 900), "port", rng.randrange(256)))
    return out


def play(psg: SN76489, items) -> None:
    for clocks, port, value in items:
        psg.run(clocks)
        if port == "stereo":
            psg.write_stereo(value)
        elif port == "test":
            if psg.variant.test_override:
                psg.write_test(value)
        else:
            psg.write(value)


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("variant", ALL, ids=variant_id)
def test_a_loaded_chip_continues_as_the_one_never_interrupted(variant, seed):
    items = stream(seed * 31 + 7)
    half = len(items) // 2 + seed  # a different point in each run
    straight = SN76489(variant)
    play(straight, items[:half])
    saved = straight.save_state()
    assert straight.save_state() == saved  # saving changes nothing
    fresh = SN76489(variant)
    fresh.load_state(saved)
    assert fresh.save_state() == saved  # nothing lost on the way in
    assert fresh.samples == []
    straight.take_samples()
    play(straight, items[half:])
    play(fresh, items[half:])
    assert fresh.take_samples() == straight.take_samples()
    assert fresh.save_state() == straight.save_state()


@pytest.mark.parametrize("variant", ALL, ids=variant_id)
def test_the_state_is_plain_data_in_a_fixed_order(variant):
    saved = SN76489(variant).save_state()
    assert list(saved) == ["version", "variant", *SN76489.STATE]
    assert saved["version"] == SN76489.STATE_VERSION
    assert saved["variant"] == variant.name
    for name in SN76489.STATE:
        value = saved[name]
        assert type(value) is int or (type(value) is list and all(type(v) is int for v in value))


def test_every_attribute_is_saved_or_named_not_saved():
    # The two not saved: the configuration (named in the state) and the host's buffer.
    assert set(vars(SN76489(SN76489AN))) == {*SN76489.STATE, "variant", "samples"}


def test_the_saved_lists_are_copies():
    psg = SN76489(SN76489AN)
    saved = psg.save_state()
    saved["volume"][0] = 3
    assert psg.volume[0] != 3
    fresh = SN76489(SN76489AN)
    fresh.load_state(saved)
    saved["volume"][1] = 7
    assert fresh.volume[1] != 7


def test_the_state_version_is_the_one_api_md_prints():
    """docs/api.md, "Save states". A field added, removed or changed raises it, and this
    number and api.md's with it."""
    assert SN76489.STATE_VERSION == 1
    assert SN76489(SN76489AN).save_state()["version"] == 1


def test_a_refused_version_is_named():
    saved = SN76489(SN76489AN).save_state()
    saved["version"] = 2
    with pytest.raises(ValueError, match="version 2, not 1"):
        SN76489(SN76489AN).load_state(saved)
    with pytest.raises(ValueError, match="version None, not 1"):
        SN76489(SN76489AN).load_state([1, 2, 3])  # not a state at all


def test_loading_drops_the_levels_not_yet_taken():
    """docs/api.md: a loaded chip has made no levels."""
    psg = SN76489(SN76489AN)
    saved = psg.save_state()
    psg.run(160)
    assert len(psg.samples) == 10
    psg.load_state(saved)
    assert psg.take_samples() == []


@pytest.mark.parametrize("channel", range(3))
def test_a_loaded_counter_at_zero_falls_due_alone(channel):
    """spec 5.1: each generator counts its own counter and toggles when that one is at zero.
    A chip that runs never shows a zero beside counters still counting; a state can."""
    psg = SN76489(SEGA_VDP_PSG)
    saved = psg.save_state()
    saved["tone"] = [9, 9, 9]
    saved["counters"] = [5, 5, 5]
    saved["counters"][channel] = 0
    psg.load_state(saved)
    psg.run(16)
    after = [4, 4, 4]
    after[channel] = 9
    assert psg.counters == after
    assert psg.outputs == [int(tone != channel) for tone in range(3)]


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.update(version=2),
        lambda s: s.update(variant="Sega VDP PSG"),
        lambda s: s.pop("lfsr"),
        lambda s: s.update(extra=1),
        lambda s: s.update(volume=[0, 0, 0]),
        lambda s: s.update(noise="7"),
        lambda s: s.update(tone=7),
        lambda s: s.update(tone=[1, "2", 3]),
        lambda s: s.update(counters=[1, None, 3]),
    ],
    ids=[
        "version",
        "variant",
        "missing",
        "extra",
        "length",
        "kind",
        "not-a-list",
        "in-a-list",
        "none",
    ],
)
def test_a_state_that_does_not_fit_is_refused_before_anything_changes(change):
    source = SN76489(SN76489AN)
    play(source, stream(3, 100))
    saved = source.save_state()
    change(saved)
    target = SN76489(SN76489AN)
    play(target, stream(4, 50))
    before = target.save_state()
    with pytest.raises(ValueError):
        target.load_state(saved)
    assert target.save_state() == before
