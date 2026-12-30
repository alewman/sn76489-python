# SPDX-License-Identifier: MIT
"""The SN76489 programmable sound generator and its Sega relatives.

Written from documents (``docs/spec.md``), not from another program's source:
``docs/restart.md`` has the rules. The names below are the whole public surface
(``docs/api.md``).
"""

from sn76489_python.chip import CLOCKS_PER_SAMPLE, SN76489
from sn76489_python.variants import (
    GAME_GEAR_PSG,
    SEGA_VDP_PSG,
    SN76489A,
    SN76489AN,
    SN76496,
    SN76496A,
    SN94624,
    TMS9919,
    YM7101_PSG,
    PSGVariant,
)

__all__ = [
    "CLOCKS_PER_SAMPLE",
    "GAME_GEAR_PSG",
    "SEGA_VDP_PSG",
    "SN76489",
    "SN76489A",
    "SN76489AN",
    "SN76496",
    "SN76496A",
    "SN94624",
    "TMS9919",
    "YM7101_PSG",
    "PSGVariant",
]
