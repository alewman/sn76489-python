#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Does MAME give TI's names different chips? One write stream to three of its devices.

    MAME_ROMPATH=... python validation/mame_names.py

A detector (spec section 17), run as a closed box: MAME 0.285's SN76489A (in starjack),
SN76496 (ibmpcjr) and SN76489 (mrdo) get the same writes at the same clock counts, from a
Lua script, while the machine's own program is held in a loop; MAME's sound hook gives each
device's output before mixing, one value per 2 input clocks. Nothing is kept.
"""

from __future__ import annotations

import os
import random
import resource
import subprocess
import tempfile
from pathlib import Path

# machine: device, its clock / 2, CPU, address space, port, program region, bytes that hold it
MACHINES = {
    "starjack": (":sn1", 1_250_000, ":soundcpu", "program", 0xA000, ":soundcpu", "0=F3 1=18 2=FE"),
    "ibmpcjr": (":sn76496", 3_579_545 / 2, ":maincpu", "io", 0xC0, ":bios", "FFF0=FA FFF1=EB FFF2=FE"),
    "mrdo": (":sn1", 2_050_000, ":maincpu", "program", 0x9801, ":maincpu", "0=F3 1=18 2=FE"),
}  # fmt: skip
SCRIPT = """
local m = manager.machine
local tag, rate, cpu, space, port, region, hold = table.unpack(SETUP)
for at, byte in hold:gmatch("(%x+)=(%x+)") do
  m.memory.regions[region]:write_u8(tonumber(at, 16), tonumber(byte, 16))
end
local out = io.open("levels", "w")
local target = m.devices[cpu].spaces[space]
m.sounds[tag].hook = true
KEEP = emu.register_sound_update(function(samples)
  for _, level in ipairs(samples[tag][1]) do out:write(string.format("%.6g\\n", level)) end
end)
RUN = coroutine.create(function()
  for _, event in ipairs(EVENTS) do
    emu.wait((event[1] + 0.5) / rate - m.time:as_double())
    target:write_u8(port, event[2])
  end
end)
coroutine.resume(RUN)
STOP = emu.add_machine_stop_notifier(function() out:close() end)
"""


def stream(seed: int, length: int) -> list[tuple[int, int]]:
    """(time in units of 2 input clocks, byte): the registers set once, then random bytes."""
    chance = random.Random(seed)
    events = [(2000 + i, 0x80 | i << 4 | (0x0F if i & 1 else 5)) for i in range(8)]
    time = 2100
    while time < length:
        noise = chance.choice((0xE4, 0xE5, 0xE6, 0xE7, 0xE0, 0xE3, 0xF0))
        events.append((time, chance.choice((noise, chance.randrange(256), chance.randrange(256)))))
        time += chance.choice((40, 400, 3000, 20000))
    return events


def limits() -> None:
    resource.setrlimit(resource.RLIMIT_AS, (6_000_000_000, 6_000_000_000))


def levels(machine: str, events: list[tuple[int, int]]) -> list[float]:
    setup = ", ".join(repr(item) for item in MACHINES[machine])
    table = ", ".join(f"{{{time}, {value}}}" for time, value in events)
    with tempfile.TemporaryDirectory(prefix="psg-") as folder:
        Path(folder, "run.lua").write_text(f"SETUP = {{{setup}}}\nEVENTS = {{{table}}}\n{SCRIPT}")
        subprocess.run(
            ["mame", machine, "-rompath", os.environ["MAME_ROMPATH"], "-homepath", "."]
            + ["-cfg_directory", "./cfg", "-nvram_directory", "./nvram", "-video", "none"]
            + ["-sound", "none", "-nothrottle", "-noreadconfig", "-skip_gameinfo"]
            + ["-seconds_to_run", "1", "-autoboot_delay", "0", "-autoboot_script", "run.lua"],
            cwd=folder, capture_output=True, timeout=120, preexec_fn=limits,
        )  # fmt: skip
        return [float(line) for line in Path(folder, "levels").read_text().splitlines()]


def main() -> int:
    length, differing = 1_240_000, 0
    for seed in range(3):
        events = stream(seed, 1_200_000)
        a, b, plain = (levels(machine, events)[:length] for machine in MACHINES)
        same = sum(x != y for x, y in zip(a, b, strict=True))
        other = sum(abs(x) != abs(y) for x, y in zip(a, plain, strict=True))
        differing += same
        print(f"seed {seed}: {len(events)} writes, {length} levels; SN76489A against SN76496: "
              f"{same} differ; SN76489A against SN76489, sign left out: {other} differ")  # fmt: skip
    return 1 if differing else 0


if __name__ == "__main__":
    raise SystemExit(main())
