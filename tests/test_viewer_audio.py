"""Browser audio (P1 S12): clips kept as WAV, an audio event per clip, play() blocks for the clip's length."""
import io
import wave

import numpy as np

from jigsaw.viewer.audio import AudioStore, BrowserAudio
from jigsaw.viewer.events import EventBus


def test_store_returns_wav_and_keeps_only_the_last_eight():
    s = AudioStore()
    ids = [s.put(np.zeros(1600, np.float32), 16000) for _ in range(9)]
    assert s.get(ids[0]) is None
    wav = s.get(ids[-1])
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == (16000, 1, 2, 1600)


def test_store_clips_to_full_scale():
    s = AudioStore()
    clip = s.put(np.array([2.0, -2.0, 0.5], np.float32), 16000)
    with wave.open(io.BytesIO(s.get(clip))) as w:
        samples = np.frombuffer(w.readframes(3), "<i2")
    assert samples[0] == 32767 and samples[1] == -32767 and abs(int(samples[2]) - 16384) <= 1


def test_browser_audio_blocks_without_any_subscriber():
    bus, slept = EventBus(), []
    t = [100.0]
    out = BrowserAudio(bus, AudioStore(), clock=lambda: t[0], sleep=slept.append)
    out.play(np.zeros(8000, np.float32), 16000)
    assert slept == [0.5] and out.is_playing()
    t[0] = 100.6
    assert not out.is_playing()


def test_two_subscribers_both_get_mode_and_audio():
    bus = EventBus()
    bus.publish({"type": "mode", "source": "sim"})
    a, b = bus.subscribe(), bus.subscribe()
    BrowserAudio(bus, AudioStore(), sleep=lambda s: None).play(np.zeros(160, np.float32), 16000)
    for sub in (a, b):
        assert next(sub) == {"type": "mode", "source": "sim"}
        e = next(sub)
        assert e["type"] == "audio" and e["seconds"] == 0.01
