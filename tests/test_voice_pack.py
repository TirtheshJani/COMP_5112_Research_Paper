"""Prebuilt speech pack (P1 S13, S14): every sentence at 16 kHz, with Piper and then silence as fallbacks."""
import numpy as np
import pytest

from jigsaw.voice import tts
from jigsaw.voice.pack import build_pack, load_pack, synthesizer


def tone(text):                                   # fake synthesize: 0.1 s at 22,050 Hz, amplitude from the text length
    return np.full(2205, min(0.9, len(text) / 100), np.float32), 22050


def test_pack_round_trip(tmp_path):
    n = build_pack(tmp_path / "p.npz", synthesize=tone)
    assert n == 143
    clips = load_pack(tmp_path / "p.npz")
    assert set(clips) == set(tts.all_sentences())
    text = "Row 2, column 3. Turn it a quarter turn to the left."
    assert clips[text].dtype == np.int16 and len(clips[text]) == 1600


def test_missing_pack_loads_as_none(tmp_path):
    assert load_pack(tmp_path / "missing.npz") is None


def test_synthesizer_prefers_the_pack(tmp_path, monkeypatch):
    build_pack(tmp_path / "p.npz", synthesize=tone)
    monkeypatch.setattr(tts, "synthesize", lambda t: pytest.fail("tts called"))
    text = "Row 1, column 1. It is the right way up."
    pcm, rate = synthesizer(tmp_path / "p.npz")(text)
    # median, not max: robot.reachy.resample rings by about 6 percent at the fake tone's hard edges
    assert rate == 16000 and pcm.dtype == np.float32 and len(pcm) == 1600 and abs(float(np.median(pcm)) - 0.4) < 0.01
    assert np.allclose(pcm, load_pack(tmp_path / "p.npz")[text] / 32767)


def test_synthesizer_falls_back_to_tts_then_to_silence(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(tts, "synthesize", tone)
    say = synthesizer(tmp_path / "missing.npz")
    assert say("hello")[1] == 22050

    def no_voice(text):
        raise FileNotFoundError("Piper voice not found")
    monkeypatch.setattr(tts, "synthesize", no_voice)
    say = synthesizer(tmp_path / "missing.npz")
    pcm, rate = say("x" * 50)
    assert rate == 16000 and len(pcm) == 48000 and not pcm.any()            # 50 chars x 0.06 s
    say("again")
    assert sum("speech is silent" in r.message for r in caplog.records) == 1


def test_other_tts_errors_are_not_hidden(tmp_path, monkeypatch):
    def broken(text):
        raise RuntimeError("Piper returned no audio")
    monkeypatch.setattr(tts, "synthesize", broken)
    with pytest.raises(RuntimeError):
        synthesizer(tmp_path / "missing.npz")("hello")
