import re
import sys
import threading
import tomllib
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
reachy_mini = pytest.importorskip("reachy_mini")
sys.path.insert(0, str(ROOT / "apps" / "reachy_jigsaw"))
from reachy_jigsaw import main as app_main  # noqa: E402


def test_class_attributes_and_the_sdk_regex():
    assert app_main.ReachyJigsaw.custom_app_url == "http://0.0.0.0:8042"
    assert app_main.ReachyJigsaw.dont_start_webserver is True
    text = Path(app_main.__file__).read_text(encoding="utf-8")
    m = re.search(r'custom_app_url\s*(?::\s*[^=]+)?\s*=\s*["\']([^"\']+)["\']', text)   # local_common_venv.py:226
    assert m and m.group(1) == "http://0.0.0.0:8042"


def test_entry_point_is_declared():
    cfg = tomllib.loads((ROOT / "apps/reachy_jigsaw/pyproject.toml").read_text(encoding="utf-8"))
    assert cfg["project"]["entry-points"]["reachy_mini_apps"] == {"reachy_jigsaw": "reachy_jigsaw.main:ReachyJigsaw"}
    assert "reachy_mini_python_app" in (ROOT / "apps/reachy_jigsaw/README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("status,mode", [({"mockup_sim_enabled": True}, "sim"),
                                         ({"simulation_enabled": False, "mockup_sim_enabled": False}, "robot")])
def test_run_opens_the_right_session_and_always_closes_it(monkeypatch, status, mode):
    calls, closed = [], []
    session = types.SimpleNamespace(close=lambda: closed.append(1), url="http://127.0.0.1:8042/")
    monkeypatch.setattr(app_main, "open_session", lambda m, **kw: calls.append((m, kw)) or session)

    def boom(s, stop=None):
        raise RuntimeError("camera lost")

    monkeypatch.setattr(app_main, "run_session", boom)
    mini = types.SimpleNamespace(client=types.SimpleNamespace(get_status=lambda: types.SimpleNamespace(model_dump=lambda: status)))
    app = app_main.ReachyJigsaw()
    with pytest.raises(RuntimeError):
        app.run(mini, threading.Event())
    (m, kw), = calls
    assert m == mode and kw == {"mini": mini, "viewer_host": "0.0.0.0", "viewer_port": 8042, "voice_in": False}
    assert closed == [1]


def test_the_app_calls_none_of_the_banned_sdk_methods():
    text = Path(app_main.__file__).read_text(encoding="utf-8")
    for name in ("wake_up(", "goto_sleep(", "play_move(", "play_sound(", "start_head_tracking(", "enable_wobbling(", "goto_target("):
        assert name not in text, name                                  # docs/DESIGN_RULES.md rules 6 and 7
