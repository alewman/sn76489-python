# Validation ladder (proposed)

Written 2026-11-12 for the build that follows Phase 0. The rungs are ordered by how
far their judge can be trusted, the best first. A lower rung never overrules a
higher one. Source IDs are [phase0.md](phase0.md)'s; C and U numbers are
[spec.md](spec.md)'s.

Two things hold for every rung:

- **Each check names its source in the test itself**, as the seed's tests do.
- **Each rung must be able to fail.** Before a rung is called passed, break the model
  on purpose in ways that rung should catch (swap the noise taps, change the register
  length, drop the reset on a noise write, shift the volume table one step, ignore a
  data byte) and see it fail. The count of faults caught goes in the README beside
  the rung.

What the ladder cannot do is in the last section. Read it before claiming anything.

## Rung 0: the contract with the boards

Not a judge of the chip; it keeps the core usable.

- The names and calls in [api.md](api.md) exist and behave as it says: one
  `(left, right)` pair per `CLOCKS_PER_SAMPLE` input clocks, levels 0.0 to 4.0.
- `run(a)` then `run(b)` gives the same samples as `run(a + b)`, for any split.
- State is plain attributes; a state copied out and back continues identically.
- An instance has fewer than 80 attributes (PyPy turns a larger one into a dict).

**Exit**: all pass on CPython and PyPy 3.11.

## Rung 1: captures from hardware that are in hand

There is exactly one: John Kortink's white-noise sequence from a BBC Micro (S9,
`reference/kortink/white_noise.bin`, 32,767 bits), with his account of how he took
it.

- `SN76489AN` white noise, run from a noise-register write for 32,767 shifts, equals
  the capture as a rotation, in one polarity. State in the test which rotation and
  which polarity matched: the capture cannot fix either (U5, U7).
- The wiki's two files (S8) are the same data and add nothing, but the seed's test on
  them can stay as a cross-check that the pinned files are what Phase 0 analysed.

**Proves**: the discrete variant's register length, taps and sequence, against a real
TI chip. **Does not prove**: anything about Sega's parts, the reset alignment, or
that an SG-1000's SN76489AN matches a BBC Micro's chip.

**Exit**: 32,767 of 32,767 bits.

## Rung 2: the manufacturers' documents

Every check is a row of a printed table or a sentence, cited by document and page.

- Register address field, all eight codes (S1 Table 4, S4 section 3).
- Two-byte tone load and one-byte attenuation and noise loads (S1 section 6, S3).
- The latched register persists across data bytes (S1 section 4).
- f = N / (32 n): all 48 rows of the Game Gear manual's note table (S4 `psg-6`), to
  the three decimals printed; the 440 Hz worked example (S4 `psg-2`: n = 254,
  440.397 Hz).
- n = 1 gives N / 32 (S4 `psg-7`: "Maximum frequency is n = 1").
- 50 % duty on tones (S4 section 4).
- Attenuation: 16 rows, 0 to 28 dB and OFF (S3, S4 `psg-3`); the weights 2, 4, 8, 16
  add (S1 Table 1).
- Noise shift rates N/512, N/1024, N/2048 (S1 Table 3 as corrected by S2; S4).
- Noise rate 11 follows tone 2's output: one shift per full cycle (S1 block diagram,
  S4 `psg-4`).
- Sega variants, synchronous noise: one pulse in 16, 6.25 % duty; all 33 rows of the
  manual's synchronous-noise table (S4 `psg-8`), for example n = 428, 16.335 Hz.
- A noise-register write clears the shift register (S1, S4).
- Game Gear stereo: each of the eight bits routes the channel and side S4 `main-4`
  names; $FF after power-on; no effect on the other variants.
- Game Gear silent after power-on (S4 `psg-1`).

**Proves**: the model does what TI and Sega told programmers it does. **Does not
prove**: anything the manuals leave out, which is most of what is contested.

**Exit**: every row passes; each listed fault is caught.

## Rung 3: community documents checked on hardware

- S6's four worked write sequences and its table of Tone0 after each byte.
- A data byte reaches the attenuation register and the noise register on Sega's
  parts (S6, with the two games it names as the symptom).
- Tone registers take effect on the latch byte alone (S6).
- Sega white noise: 16 stages, taps 0 and 3, reset to the top bit; period 57,337
  (S6's rule; the period is arithmetic on that rule, not a measurement).
- Every noise write restarts the register, even an unchanged value (S6, S24).
- The discrete chip is not silent at power-on (S10), in whatever form decision D5
  takes.
- The Mega Drive's test override (S15), in whatever form decision D7 takes.

**Proves**: agreement with the best public account of Sega's part. **Does not
prove**: that account. Its captures are unpublished and its one published "Sega"
file is not Sega's (C9).

**Exit**: all pass, and each test's docstring says "tier 3".

## Rung 4: recordings from a real console (none exist yet)

This is the rung that would turn most of the unknowns into measurements. It is
empty today. Nothing in hand is a recording of any Sega PSG.

What exists: S13 and S23 are test ROMs made for exactly this comparison, but they
show no verdict and nobody's recording of them is in hand. The owner has an early
Genesis with a flash cartridge; its PSG is the `YM7101_PSG` variant, and by S6's
account its noise matches the Master System's. No Master System, Game Gear or
SG-1000 is available.

The proposed method is Kortink's (S9), which needs only a line input: play the thing
under test with a second channel as a visible clock, record, threshold, and read the
bits or levels off against the clock. A probe program for the Genesis would play, each
after a spoken-length gap and a sync burst:

| Probe | Settles |
|---|---|
| White noise at rate 11 over tone 2 at a low, steady value, tone 2 audible | U3 (the sequence), U6 (which edge) |
| The same after noise writes placed at stepped delays | U7 |
| Periodic noise the same way | 16 stages on this part, at tier 1 |
| One tone at each of the 16 attenuations | U4 for this console |
| A channel at full volume with tone value 0, then 1, then 2, then a low tone | U1, C1 (levels and any ultrasonic leak) |
| First write after power-on is a data byte, then each attenuation raised in turn | U14 |
| Nothing written for two seconds after power-on | U12 |
| A tone rewritten at stepped delays within its cycle | U11 |
| The test override on, for each source channel | U15 |

The analysis script and the recordings' hashes would live in `validation/`; the
recordings themselves stay out of git.

**Proves**: behaviour of one Mega Drive's PSG, at tier 1. **Does not prove**: the
discrete chip (U2, U8, U13 need an SG-1000, SC-3000 or a bare SN76489AN), absolute
polarity (U5), or sub-tick write timing (U9).

**Exit**: each probe's result is written into spec.md as "measured", with the
recording's hash; the model matches each, or the difference is listed as open.

## Rung 5: reference models as closed-box detectors

Under restart.md rule 8. A model here is a **detector**: a difference says where to
look and proves nothing by itself. Nothing is fetched or built in Phase 0.

### Candidate models

| Model | Licence | Variants it claims | May its source be read? |
|---|---|---|---|
| Nuked-PSG | GPL or LGPL (restart.md rule 1; confirm from its licence file when fetched) | The Mega Drive VDP's PSG | **No.** Run only |
| MAME `sn76496` device | BSD-3-Clause (S19, header read) | SN76489, SN76489A, Sega PSG, Game Gear PSG and others | Yes: it is permissive and was read in Phase 0 |
| emu76489 | MIT (S20, licence read) | Sega's part | Yes; it follows S6 and MAME, so it is a weak, dependent witness |
| emu-russia SEGAChips `PSG.v`, simulated | CC0-1.0 (S16) | The Mega Drive VDP's PSG, traced from the die | Waits on decision D1. It can be *run* under rule 8's conditions without being read |
| Gearsystem, BlastEm (their PSG parts) | GPL-3 as restart.md lists them | Sega's part | **No.** Run only, and only if the first three leave a question open |

Genesis Plus GX is not proposed: restart.md rule 8 covers GPL and LGPL models, and
that one is under a non-commercial licence. See decision D9.

### The harness

- Lives in `validation/`. It is the only code that touches a model. Nothing built
  from a model is committed or shipped.
- For a model whose source may not be read, it is written from the model's public
  header alone: the calls to create the chip, clock it, write a byte and read the
  output. The model's `.c` files are not opened, searched or quoted, by a person or
  by a tool, including when a comparison fails.
- **What it feeds**: a *stream*, a list of `(input-clock time, port, byte)`. Two
  kinds:
  1. Synthetic streams written here, one per spec statement: every register code;
     every attenuation; tone values 0, 1, 2, 3, $3FF; each noise mode and rate;
     noise rate 11 across tone 2 values 0, 1, 2 and a large one; a noise write at
     each of 256 consecutive clock offsets; a tone rewrite at each offset within a
     cycle; a data byte as the first write after reset; every stereo mask.
  2. Streams exported from the boards while real games run, kept in the git-ignored
     `validation/streams/`.
- **What it compares**: the output level at every tick (every 16 input clocks), ours
  against the model's, after two normalisations stated in the report: scale (each
  model's full-volume single channel is called 1.0) and polarity. Where a model
  exposes per-channel outputs through its header those are compared separately,
  which localises a difference to a channel.
- **What it reports**: for each stream, the first tick that differs, the registers at
  that moment, and how many ticks differ in all. For the offset sweeps, a table of
  offset against delay, which characterises U7, U9 and U11 as that model sees them.
- **What happens on a difference**: look for the answer in phase0.md's documents and
  in rung 4's recordings, and in more measurements of the model's *outputs*. If
  nothing above tier 5 settles it, write it into spec.md as open, with what each
  model does. Two models agreeing is not a source.

**Proves**: where our model and others part ways. **Does not prove**: who is right.

**Exit**: every stream either matches or has a written entry in spec.md; the README
names each model that was run and says its code was not read.

## Rung 6: emulators at the board level

MAME running the same ROM as the board, audio compared by ear or by spectrum, as
sms-python and megadrive-python already do for other things. The coarsest check and
the last.

**Exit**: no difference a listener can point to in the boards' smoke lists, or each
one traced to a numbered unknown.

## What this ladder cannot establish

- With rung 4 empty, **every statement about Sega's parts rests on tier 2 documents
  that leave out the contested points, and on tier 3 accounts whose data is not
  public**. The README must say so. No claim of exactness to a console is supported.
- Sub-tick timing (U9) and power-on internals (U10) are not observable through a
  sound card, and a closed-box model's answer to them is only that model's opinion.
- The discrete chip has one capture, from a BBC Micro. Nothing here is measured on
  an SG-1000 or SC-3000.
