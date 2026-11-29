import time

from jigsaw.launch import free_app_slot, pick_mode, probe_robot


def test_pick_mode():
    assert pick_mode(None) == "sim"
    assert pick_mode({"simulation_enabled": False, "mockup_sim_enabled": False}) == "robot"
    assert pick_mode({"simulation_enabled": True}) == "sim"
    assert pick_mode({"simulation_enabled": None, "mockup_sim_enabled": True}) == "sim"


def test_probe_returns_the_status_or_none():
    urls = []

    def get(url, timeout):
        urls.append(url)
        return {"state": "running"}

    assert probe_robot("10.0.0.100", get=get) == {"state": "running"}
    assert urls == ["http://10.0.0.100:8000/api/daemon/status"]

    def refused(url, timeout):
        raise OSError("refused")

    assert probe_robot("10.0.0.100", get=refused) is None


def test_probe_returns_none_fast_on_a_name_that_does_not_resolve():
    t0 = time.monotonic()
    assert probe_robot("no-such-host.invalid", timeout=2.0) is None
    assert time.monotonic() - t0 < 5


def test_free_app_slot_stops_a_running_app_and_waits(capsys):
    state = [{"info": {"name": "reachy_mini_conversation_app"}, "state": "running"}] * 2 + [None]
    posts = []
    ok = free_app_slot("h", get=lambda u, t: state.pop(0), post=lambda u, t: posts.append(u) or {}, sleep=lambda s: None)
    assert ok and posts == ["http://h:8000/api/apps/stop-current-app"]
    assert "reachy_mini_conversation_app" in capsys.readouterr().out


def test_free_app_slot_does_nothing_when_the_slot_is_free():
    posts = []
    assert free_app_slot("h", get=lambda u, t: None, post=lambda u, t: posts.append(u), sleep=lambda s: None) and posts == []


def test_free_app_slot_gives_up_after_wait_s():
    busy = {"info": {"name": "x"}, "state": "running"}
    clock = iter(range(100))
    assert free_app_slot("h", get=lambda u, t: busy, post=lambda u, t: {}, wait_s=3, sleep=lambda s: next(clock)) is False
