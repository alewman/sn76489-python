# SPDX-License-Identifier: MIT
"""scripts/fetch_references.py keeps no download that was cut short (offline)."""

import hashlib
import http.client
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import fetch_references as fetch

WHOLE = b"the whole file"


class Dropped(io.BytesIO):
    def read(self, size=-1):
        raise http.client.IncompleteRead(b"the wh", 8)


@pytest.fixture
def run(tmp_path, monkeypatch):
    pin = fetch.Pin("a/file.txt", "https://example.invalid/f", hashlib.sha256(WHOLE).hexdigest())
    monkeypatch.setattr(fetch, "REFERENCE", tmp_path)
    monkeypatch.setattr(fetch, "PINS", (pin,))
    monkeypatch.setattr(fetch, "prefer_ipv4", lambda: None)
    monkeypatch.setattr(sys, "argv", ["fetch_references.py"])

    def with_response(response):
        monkeypatch.setattr(fetch.urllib.request, "urlopen", lambda *a, **k: response)
        return fetch.main()

    return with_response


@pytest.mark.parametrize("response", [Dropped(), io.BytesIO(WHOLE[:6])], ids=["raises", "silent"])
def test_a_cut_download_is_not_kept(run, response, tmp_path, capsys):
    assert run(response) == 1
    assert "FAILED   a/file.txt" in capsys.readouterr().out
    assert list((tmp_path / "a").iterdir()) == []
    assert run(io.BytesIO(WHOLE)) == 0  # and the next run is not held up by it
    assert (tmp_path / "a/file.txt").read_bytes() == WHOLE
