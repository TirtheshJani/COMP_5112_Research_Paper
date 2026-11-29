"""Head pose publisher (P1 S10): head events only when the pose changed; a failing get_pose costs one warning."""
import time

import numpy as np
from test_app import ListBus

from jigsaw.viewer.head import HeadPublisher

I16 = [float(v) for v in np.eye(4).ravel()]
TILTED = [float(v) for v in np.array([[0.98, 0, 0.17, 0], [0, 1, 0, 0], [-0.17, 0, 0.98, 0], [0, 0, 0, 1]]).ravel()]


def test_tick_publishes_only_when_the_pose_changed():
    bus, poses = ListBus(), [I16, I16, TILTED, TILTED, None, I16]
    pub = HeadPublisher(bus, lambda: poses.pop(0))
    assert [pub.tick() for _ in range(6)] == [True, False, True, False, False, True]
    assert [e["pose"] for e in bus.events] == [I16, TILTED, I16]
    assert all(e["type"] == "head" for e in bus.events)


def test_tick_survives_a_failing_get_pose(caplog):
    def boom():
        raise RuntimeError("socket closed")
    pub = HeadPublisher(ListBus(), boom)
    assert pub.tick() is False and pub.tick() is False
    assert sum("head pose unavailable" in r.message for r in caplog.records) == 1


def test_start_and_stop():
    bus = ListBus()
    pub = HeadPublisher(bus, lambda: I16, hz=200.0)
    pub.start()
    time.sleep(0.1)
    pub.stop()
    assert len(bus.events) == 1 and not pub._thread.is_alive()
