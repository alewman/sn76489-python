# sn76489-python

The SN76489 programmable sound generator and its Sega relatives, as a readable
pure-Python core for the family's boards (sms-python, megadrive-python).

**Status (2026-11-12): a restart, not yet a core.** Read
[docs/restart.md](docs/restart.md) first: it says why this repository starts
over and the rules it starts under. [docs/api.md](docs/api.md) is what the
boards need from it.

`seed/` holds the starting point: the PSG that sms-python carried before it
adopted a core (sms-python `db518bd`, 2026-09-18), written from Maxim's SN76489
page on the SMS Power wiki and TI's data manual, with its tests. It is the
model to grow from. It is not yet shaped as a package.

MIT.
