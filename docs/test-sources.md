<!-- SPDX-License-Identifier: MIT -->
# Where the expected values of the step tests come from

`tests/test_steps.py` puts the chip into a random state, writes one byte or runs it, and
compares the whole state after it, and every level made, with the rules written a second time
(its class `Paper`). No value was read off this core. The other test files name their sources
in place.

| Kind | Meaning |
| --- | --- |
| M | a manufacturer's document |
| H | a measurement of a real chip, as its author reports it |
| E | an emulator's word, taken as a provisional default ([claims.md](claims.md), P rows): the test shows only that the core does what was decided |
| D | decided in this repository: nothing speaks to it |

S numbers are [phase0.md](phase0.md)'s, section numbers [spec.md](spec.md)'s. **Page**: `read`
means that the page itself was read when the row was written; `OPEN` means that only this
repository's own account of it was read, and the page has still to be put beside it.

| Rule in `Paper` | Kind | Source | Page |
| --- | --- | --- | --- |
| The register codes | M | S2, Table 5 (S1's Table 4 prints 000 twice) | read, 4-43 |
| The bits of each byte, x ignored | M | S1, section 6; S2, "Data formats" | read, 4-43 |
| A second byte alone goes to the register last addressed, for a frequency | M | S1, section 4; S2, "CPU interface" | read, 4-43 |
| The same for an attenuator or the noise control, on Sega's parts | H | S6 (3.6) | OPEN |
| The same on the discrete chip and the TMS9919 | E | S19 (P5, P8) | OPEN |
| A tone counter takes n, counts at N/16, and at zero turns the output over and takes n again | M | S1, section 1; S2, "Tone generators" | read, 4-40 |
| N/2 on the TMS9919 | M | S25, S26 (16.2); S2 says the same of the SN76494 | S2 read, 4-40; the rest OPEN |
| A new n waits until the counter takes it | D | the reading of S1 and S2, which say only when it is taken (5.4) | read |
| n of 0: 1,024 on TI's parts, 1 on Sega's | E | S19 (P1, P2) | OPEN |
| The weights 2, 4, 8 and 16 dB, 1111 off; the four outputs summed | M | S1 and S2, Table 1 | read, 4-41 |
| FB 1 is white noise; the shift rates; rate 11 from the third tone's output after its divide-by-2 | M | S2, Tables 2 and 3 and the block diagram; S1, Figure 4 | read, 4-37 and 4-41 |
| A write to the noise control clears the register | M | S1 and S2: "Whenever the noise control register is changed" | read, 4-41 |
| ... even one of the same value | H | S6, S24 (6.4.2) | OPEN |
| ... and leaves one bit at the input end | H | S9, "seems to be" (6.4.1) | OPEN |
| 15 stages, fed from the last two | H | S9 | OPEN |
| 16 stages on Sega's parts | M | S4 (6.2.1) | OPEN |
| ... fed from stages 0 and 3 | H | S6 (6.2.4): no capture is published | OPEN |
| Periodic noise: the last stage goes round | H | S9, S6 (6.2.2) | OPEN |
| The third tone's rising edge shifts; the rate's divider goes on through a noise write, stands still at rate 11, and takes a new rate when it next turns over | D | [spec.md](spec.md), section 15 | - |
| The Game Gear's port, $FF at power-on | M | S4 (9) | OPEN |
| No such port on the other parts | D | 9.4 | - |
| The Mega Drive's three test bits | H | S15 (11): the hardware is not named | OPEN |
| What they do to the levels, and that the generators go on | D | D7 | - |
| Sega's parts silent at power-on | M | S4 for the Game Gear (10.1), S6 for the others (10.2) | OPEN |
| TI's at full volume | E | S19 (P3) | OPEN |
| Register 000 addressed at power-on | H | S7, against S19 (P4) | OPEN |
| Counters, outputs, dividers and the row at power-on | D | 10.6 | - |
| The part "other" | D | every switch of `PSGVariant` set the other way | - |

| Test | What it varies |
| --- | --- |
| `test_every_byte_from_any_state` | every part, all 256 bytes, four states each |
| `test_one_tick_from_any_state` | one count of every counter and divider |
| `test_any_number_of_clocks_from_any_state` | runs of 0 to 1,500 clocks, starting inside a tick |
| `test_the_two_other_ports_from_any_state` | the stereo port and the test bits, and a tick after them |
| `test_power_on_from_any_state` | a new chip, a used one after `reset()`, and `silent_start` |
| `test_a_state_saved_and_loaded_anywhere` | `save_state()` and `load_state()` from random states |
| `test_a_long_run_of_random_bytes` | from power-on: the whole state after every byte |
