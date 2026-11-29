"""Head events for the 3D view (P1 S10): poll a head pose source and publish only when the pose changed.

get_pose returns 16 numbers (row-major 4 x 4, robot frame) or None. It may raise, for example when the robot's
connection drops: the publisher logs one warning, publishes nothing and keeps polling, so the demo carries on
without head motion.
"""
import logging
import threading
from collections.abc import Callable, Sequence

import numpy as np

log = logging.getLogger(__name__)


class HeadPublisher:
    """Polls get_pose hz times a second in a daemon thread and publishes {"type": "head", "pose"} on change."""

    def __init__(self, bus, get_pose: Callable[[], Sequence[float] | None], hz: float = 20.0) -> None:
        self.bus, self.get_pose, self.hz = bus, get_pose, hz
        self._last: np.ndarray | None = None
        self._warned = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def tick(self) -> bool:
        """One poll; True if it published."""
        try:
            pose = self.get_pose()
        except Exception as e:
            if not self._warned:
                log.warning("head pose unavailable (%r); the 3D view keeps the last pose", e)
                self._warned = True
            return False
        if pose is None:
            return False
        self._warned = False
        p = np.asarray(pose, dtype=float).reshape(-1)
        if self._last is not None and np.allclose(p, self._last, atol=1e-4):
            return False
        self._last = p
        self.bus.publish({"type": "head", "pose": [float(v) for v in p]})
        return True

    def _run(self) -> None:
        while not self._stop.is_set():
            self.tick()
            self._stop.wait(1.0 / self.hz)

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="head-publisher", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
