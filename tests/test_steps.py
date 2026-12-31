# SPDX-License-Identifier: MIT
"""One byte written, or one tick run, from a random state, with ALL the state compared.

`Paper` states the rules a second time, in the form of TI's data sheets: bytes as the
printed formats, registers as strings of bits, the attenuators as weights in dB, the shift
register as a row of stages. Nothing in it was read off the core's output. Where each rule
comes from, and which are only this repository's choice, is docs/test-sources.md.
"""

from __future__ import annotations

import dataclasses
import random

import pytest

from sn76489_python import (
    GAME_GEAR_PSG,
    SEGA_VDP_PSG,
    SN76489,
    SN76489AN,
    TMS9919,
    YM7101_PSG,
    PSGVariant,
)


@dataclasses.dataclass
class Part:
    core: PSGVariant
    stages: int
    #: The stages exclusive-ORed for white noise, counted from the output end.
    feedback: tuple[int, int]
    n_of_zero: int
    attenuators_on: str
    #: Input clocks to one count of the tone counters: TI's "N/16 rate", or "N/2".
    count: int = 16
    stereo: bool = False
    override: bool = False
    first_register: str = "000"
    second_byte_everywhere: bool = True
    shifts_on: int = 1


PARTS = {
    "SN76489AN": Part(SN76489AN, 15, (0, 1), 1024, "0000"),
    "TMS9919": Part(TMS9919, 15, (0, 1), 1024, "0000", count=2),
    "Master System": Part(SEGA_VDP_PSG, 16, (0, 3), 1, "1111"),
    "Game Gear": Part(GAME_GEAR_PSG, 16, (0, 3), 1, "1111", stereo=True),
    "Mega Drive": Part(YM7101_PSG, 16, (0, 3), 1, "1111", override=True),
    # A board's own, with every open question answered the other way.
    "other": Part(
        dataclasses.replace(
            YM7101_PSG,
            name="other",
            lfsr_bits=15,
            white_noise_taps=0b10001,
            stereo=True,
            tone_zero_period=7,
            power_on_attenuation=6,
            power_on_latch=3,
            data_byte_reaches_all_registers=False,
            noise_shift_level=0,
            clocks_per_tick=5,
        ),
        15, (0, 4), 7, "0110", 5, True, True, "011", False, 0,
    ),
}  # fmt: skip

#: "Register address field" (S2, Table 5): R0 R1 R2.
REGISTERS = {
    "000": ("frequency", 0), "001": ("attenuation", 0),
    "010": ("frequency", 1), "011": ("attenuation", 1),
    "100": ("frequency", 2), "101": ("attenuation", 2),
    "110": ("noise control", 3), "111": ("attenuation", 3),
}  # fmt: skip
#: "Noise generator frequency control" (S2, Table 3, the SN76496's, whose N/512 is one shift
#: in 32 counts): NF0 NF1, and the counts from one shift to the next.
COUNTS_A_SHIFT = {"00": 512 // 16, "01": 1024 // 16, "10": 2048 // 16}
#: The Game Gear's port $06, bit 7 first: the generator, and the side it is let through to.
STEREO = [(3, 0), (2, 0), (1, 0), (0, 0), (3, 1), (2, 1), (1, 1), (0, 1)]


def loudness(a: str) -> float:
    """ "Attenuation control" (S2, Table 1): the weights of A0 to A3 add up, all four are OFF."""
    if a == "1111":
        return 0.0
    decibels = sum(weight for weight, bit in zip((16, 8, 4, 2), a, strict=True) if bit == "1")
    return 10 ** (-decibels / 20)


class Divider:
    """Divides its clock by ``by``, then takes the next divisor; ``out`` is the divide-by-2
    after it."""

    def __init__(self, out: int) -> None:
        self.gone, self.by, self.out = 0, 0, out

    def count(self, divisor: int) -> bool:
        """One clock. True when the output turns over."""
        self.gone += 1
        if self.gone < self.by:
            return False
        self.gone, self.by, self.out = 0, divisor, 1 - self.out
        return True


class Paper:
    def __init__(self, name: str, *, silent: bool = False) -> None:
        self.part = part = PARTS[name]
        self.f = ["0" * 10] * 3  # F0 to F9, the most significant first
        self.a = ["1111" if silent else part.attenuators_on] * 4
        self.fb, self.nf = "0", "00"
        self.address = part.first_register
        self.sides = "11111111"
        self.debug = "000"  # the Mega Drive's debug register 0, bits 11, 10 and 9
        self.tones = [Divider(1), Divider(1), Divider(1)]
        self.rate = Divider(0)
        self.clear()
        self.odd_clocks = 0

    def clear(self) -> None:
        self.row = [1] + [0] * (self.part.stages - 1)  # from the input end to the output

    def write(self, byte: int) -> None:
        bits = f"{byte:08b}"  # TI's bit 0 to bit 7
        first = bits[0] == "1"
        if first:
            self.address = bits[1:4]
        kind, generator = REGISTERS[self.address]
        if kind == "frequency":
            old = self.f[generator]
            self.f[generator] = old[:6] + bits[4:] if first else bits[2:] + old[6:]
        elif not first and not self.part.second_byte_everywhere:
            pass
        elif kind == "attenuation":
            self.a[generator] = bits[4:]
        else:
            self.fb, self.nf = bits[5], bits[6:]
            self.clear()

    def tick(self) -> tuple[float, float]:
        """One count of the counters: what the two sides then carry."""
        shift = False
        for generator, tone in enumerate(self.tones):
            turned = tone.count(int(self.f[generator], 2) or self.part.n_of_zero)
            if generator == 2 and self.nf == "11":
                shift = turned and tone.out == self.part.shifts_on
        if self.nf != "11":
            shift = self.rate.count(COUNTS_A_SHIFT[self.nf] // 2) and self.rate.out == 1
        if shift:
            near = self.row[::-1]  # stage 0 is the output's
            fed = [near[stage] for stage in (self.part.feedback if self.fb == "1" else (0,))]
            self.row = [sum(fed) % 2, *self.row[:-1]]
        on = [tone.out for tone in self.tones] + [self.row[-1]]
        levels = [loudness(a) if bit else 0.0 for a, bit in zip(self.a, on, strict=True)]
        if self.debug[2] == "1":
            levels = [loudness(self.a[int(self.debug[:2], 2)])] * 4
        out = [0.0, 0.0]
        for (generator, side), through in zip(STEREO, self.sides, strict=True):
            if through == "1":
                out[side] += levels[generator]
        return out[0], out[1]

    def run(self, clocks: int) -> list[tuple[float, float]]:
        self.odd_clocks += clocks
        made = []
        while self.odd_clocks >= self.part.count:
            self.odd_clocks -= self.part.count
            made.append(self.tick())
        return made


def written(paper: Paper) -> dict:
    """The state in the core's own form (docs/api.md)."""
    return {
        "tone": [int(f, 2) for f in paper.f],
        "noise": int(paper.fb + paper.nf, 2),
        "volume": [int(a, 2) for a in paper.a],
        "stereo": int(paper.sides, 2),
        "latched": int(paper.address, 2),
        "counters": [tone.by - tone.gone for tone in paper.tones],
        "outputs": [tone.out for tone in paper.tones],
        "noise_counter": paper.rate.by - paper.rate.gone,
        "noise_input": paper.rate.out,
        "lfsr": int("".join(map(str, paper.row)), 2),
        "test": int(paper.debug, 2),
        "clock_remainder": paper.odd_clocks,
    }


def state(chip: SN76489) -> dict:
    return {name: value for name, value in vars(chip).items() if name not in ("variant", "samples")}


def scatter(chip: SN76489, paper: Paper, rng: random.Random) -> None:
    """Puts both into one random state."""

    def some(size: int) -> str:
        return "".join(rng.choice("01") for _ in range(size))

    # Half of the tone values are short, so that a run sees the counters end.
    paper.f = [some(10) if rng.random() < 0.5 else "0000000" + some(3) for _ in range(3)]
    paper.a = [some(4) for _ in range(4)]
    paper.fb, paper.nf, paper.address = some(1), some(2), some(3)
    if paper.part.stereo:
        paper.sides = some(8)
    if paper.part.override:
        paper.debug = some(3)
    for divider in (*paper.tones, paper.rate):
        divider.by = rng.choice((1, 2, 3, rng.randrange(1, 65)))
        divider.gone, divider.out = rng.randrange(divider.by), rng.randrange(2)
    paper.row = [rng.randrange(2) for _ in paper.row]
    paper.odd_clocks = rng.randrange(paper.part.count)
    for name, value in written(paper).items():
        setattr(chip, name, value)
    chip.samples = []


def same(chip: SN76489, paper: Paper, made: list[tuple[float, float]]) -> None:
    """The whole state, and the levels made (to a part in 10^9: the sums' order differs)."""
    assert state(chip) == written(paper)
    levels = chip.take_samples()
    assert len(levels) == len(made)
    for got, want in zip(levels, made, strict=True):
        assert got == pytest.approx(want, abs=1e-9)


every_part = pytest.mark.parametrize("part", PARTS)


@every_part
def test_every_byte_from_any_state(part: str) -> None:
    rng = random.Random(f"byte {part}")
    chip, paper = SN76489(PARTS[part].core), Paper(part)
    for byte in [*range(256)] * 4:
        scatter(chip, paper, rng)
        chip.write(byte)
        paper.write(byte)
        same(chip, paper, [])


@every_part
def test_one_tick_from_any_state(part: str) -> None:
    rng = random.Random(f"tick {part}")
    chip, paper = SN76489(PARTS[part].core), Paper(part)
    for _ in range(1500):
        scatter(chip, paper, rng)
        chip.run(paper.part.count)
        same(chip, paper, paper.run(paper.part.count))


@every_part
def test_any_number_of_clocks_from_any_state(part: str) -> None:
    rng = random.Random(f"clocks {part}")
    chip, paper = SN76489(PARTS[part].core), Paper(part)
    for clocks in [*range(40), *(rng.randrange(1500) for _ in range(120))]:
        scatter(chip, paper, rng)
        chip.run(clocks)
        same(chip, paper, paper.run(clocks))


@every_part
def test_the_two_other_ports_from_any_state(part: str) -> None:
    rng = random.Random(f"ports {part}")
    chip, paper = SN76489(PARTS[part].core), Paper(part)
    for byte in range(256):
        scatter(chip, paper, rng)
        chip.write_stereo(byte)
        if paper.part.stereo:
            paper.sides = f"{byte:08b}"
        same(chip, paper, [])
        word = rng.randrange(1 << 16)
        if paper.part.override:
            chip.write_test(word)
            paper.debug = f"{word:016b}"[4:7]
        else:
            with pytest.raises(AttributeError):
                chip.write_test(word)
        chip.run(paper.part.count)
        same(chip, paper, paper.run(paper.part.count))


@every_part
def test_power_on_from_any_state(part: str) -> None:
    rng = random.Random(f"on {part}")
    core = PARTS[part].core
    same(SN76489(core), Paper(part), [])
    same(SN76489(core, silent_start=True), Paper(part, silent=True), [])
    chip = SN76489(core)
    for silent in (False, True):
        scatter(chip, Paper(part), rng)
        chip.run(1000)
        chip.reset(silent_start=silent)
        same(chip, Paper(part, silent=silent), [])


@every_part
def test_a_state_saved_and_loaded_anywhere(part: str) -> None:
    rng = random.Random(f"save {part}")
    chip, paper = SN76489(PARTS[part].core), Paper(part)
    for _ in range(100):
        scatter(chip, paper, rng)
        saved = chip.save_state()
        chip = SN76489(PARTS[part].core)
        chip.run(rng.randrange(500))
        chip.load_state(saved)
        same(chip, paper, [])


@every_part
def test_a_long_run_of_random_bytes(part: str) -> None:
    """From power-on, so every state is one the chip came to by itself."""
    rng = random.Random(f"run {part}")
    chip, paper = SN76489(PARTS[part].core), Paper(part)
    for _ in range(1500):
        byte = rng.randrange(256)
        if rng.random() < 0.4:  # short tones and the noise, which random bytes rarely reach
            byte = rng.choice((0x00, 0x01, 0x80 | byte & 0x6F, 0xE0 | byte & 7, 0x90 | byte))
        chip.write(byte)
        paper.write(byte)
        clocks = rng.choice((0, 1, 7, 16, rng.randrange(900)))
        chip.run(clocks)
        same(chip, paper, paper.run(clocks))
