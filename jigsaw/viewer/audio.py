"""Speech played by the projector page instead of the robot (P1 S12).

BrowserAudio is an AudioOut: play() stores the clip in an AudioStore, publishes {"type": "audio", "id", "seconds"}
and then blocks for the clip's length whether or not a page is open, so the story keeps its pace without a
browser. The page fetches GET /audio/<id>.wav (jigsaw.viewer.server).
"""
import io
import threading
import time
import wave
from collections import OrderedDict
from collections.abc import Callable

import numpy as np

KEEP = 8      # clips kept; a page that falls this far behind has missed the sentence anyway


class AudioStore:
    """The last KEEP clips as 16-bit mono WAV bytes, numbered from 1."""

    def __init__(self) -> None:
        self._clips: OrderedDict[int, bytes] = OrderedDict()
        self._next = 1
        self._lock = threading.Lock()

    def put(self, pcm: np.ndarray, rate: int) -> int:
        samples = np.round(np.clip(np.asarray(pcm, np.float32).reshape(-1), -1.0, 1.0) * 32767).astype("<i2")
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(int(rate))
            w.writeframes(samples.tobytes())
        with self._lock:
            clip_id = self._next
            self._next += 1
            self._clips[clip_id] = buf.getvalue()
            while len(self._clips) > KEEP:
                self._clips.popitem(last=False)
        return clip_id

    def get(self, clip_id: int) -> bytes | None:
        with self._lock:
            return self._clips.get(clip_id)


class BrowserAudio:
    """AudioOut over the event bus: publishes an audio event, then blocks for the clip's length."""

    def __init__(self, bus, store: AudioStore, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.bus, self.store, self._clock, self._sleep = bus, store, clock, sleep
        self._until = float("-inf")

    def play(self, pcm: np.ndarray, rate: int) -> None:
        n = len(pcm)
        seconds = n / rate
        clip_id = self.store.put(pcm, rate)
        self._until = self._clock() + seconds
        self.bus.publish({"type": "audio", "id": clip_id, "seconds": round(seconds, 2)})
        self._sleep(seconds)

    def is_playing(self) -> bool:
        return self._clock() < self._until
