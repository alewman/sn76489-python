# What the boards need

The surface the boards use, read off their own code (sms-python `board.py` and
`audio.py`; megadrive-python `board.py`) before the core was built. Both boards use
this core through it.

```python
from sn76489_python import (
    SN76489, PSGVariant, CLOCKS_PER_SAMPLE,
    SN76489AN,      # the discrete TI part: SG-1000, SC-3000 (aliases SN76489A, SN76496,
                    # SN76496A: spec section 17; SN76489A, SN76496 and SN76496A import too)
    SEGA_VDP_PSG,   # inside the Master System's VDP
    GAME_GEAR_PSG,  # the Game Gear's, with stereo
    YM7101_PSG,     # inside the Mega Drive's VDP
    TMS9919,        # the TI-99/4A's (alias SN94624): ti99-python, added 2026-12-03
)

psg = SN76489(SEGA_VDP_PSG)   # a variant is a value, not a subclass
psg.write(value)              # the one write-only port (latch and data bytes)
psg.write_stereo(value)       # Game Gear port $06
psg.run(cycles)               # advance by input clocks (the Z80's clock on these machines)
samples = psg.take_samples()  # what was produced since the last call
psg.stereo                    # the stereo register, readable by tests
```

- `take_samples()` gives one entry per `variant.clocks_per_tick` input clocks
  (`CLOCKS_PER_SAMPLE`, 16, on every part but the TMS9919's 2), each a
  `(left, right)` pair of levels from 0.0 to 4.0 (four channels at full volume).
  The boards resample from there.
- megadrive-python also calls `psg.write_test(value)` for the YM7101's test bits.
  It exists only on `YM7101_PSG`; on the other variants the call raises
  `AttributeError` (decision D7). `value` is the VDP's debug register 0 as
  written, of which the PSG reads bits 11-9. It is provisional and untested (spec
  section 11).
- The variants differ in data: the noise shift register's width and taps, the
  volume curve, stereo, the power-on state. What each field is and where its
  value comes from is the spec's job.
- sms-python's save states walk the core's objects, so state must be plain
  attributes (numbers, lists, bytearrays); a frozen dataclass is taken for
  configuration.

Two open questions sms-python recorded before this core existed
(`docs/undocumented-behavior.md`, open items 3 and 6) are spec.md's C3 (the
discrete chip's tone value 0: provisional, decision D4) and U3 with C9 (the
Sega PSG's noise sequence: no capture exists).

## Optional

Three things a board may use and need not:

- `SN76489(variant, silent_start=True)` and `psg.reset(silent_start=True)`: start
  every channel at attenuation 15. The discrete chip is not reset at power-on and
  otherwise starts sounding, as the hardware did (decision D5).
- `variant.volume_table`: sixteen amplitudes, the ideal 2 dB curve by default. A
  console's measured curve is passed as data:
  `dataclasses.replace(SEGA_VDP_PSG, volume_table=...)` (decision D11).
- `variant.ready_clocks`: 32 on the discrete chip, 4 on the TMS9919 (provisional,
  D14), 0 on Sega's parts. The core does nothing with it; a board that stalls its
  CPU on READY (the SC-3000's Z80, the TI-99/4A's TMS9900) reads it.

State a save-state walker will meet on an instance: `tone`, `noise`, `volume`,
`stereo`, `latched`, `counters`, `outputs`, `noise_counter`, `noise_input`,
`lfsr`, `test`, `clock_remainder` (ints and lists of ints), `samples` (a list of
`(left, right)` tuples, empty after `take_samples()`), and `variant` (frozen
configuration).

## Save states

Added 2026-12-07 for colecovision-python, whose save states name each part's fields
(a board that walks the attributes, as sms-python and megadrive-python do, is not
affected):

```python
value = psg.save_state()   # {"version": 1, "variant": "SN76489AN", "tone": [...], ...}
psg.load_state(value)      # into a chip of the same variant
```

- `save_state()` is plain data: `"version"` (`SN76489.STATE_VERSION`), `"variant"`
  (the part's `name`), then every field of `SN76489.STATE` in that order, integers and
  lists of integers (copies). `samples` is not in it: it is the host's buffer.
- `load_state(value)` refuses (`ValueError`) a state of another version or variant,
  with fields missing, extra or out of order, or a list of the wrong length or holding
  something not an integer, before it changes anything. It empties `samples`.
- A chip saved at any point between two calls and loaded into a fresh chip of the
  same variant continues exactly as the chip that was never interrupted, level for
  level (`tests/test_state.py`); `validation/faults.py` leaves each field out of
  `load_state` in turn and every one is caught.
- `STATE_VERSION` goes up whenever a field is added, removed or changes meaning.
