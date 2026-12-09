"""One-click start of the demo (P3 spec L1 to L6): find the robot's daemon, free its app slot, pick the mode.

`import jigsaw.launch` needs no reachy_mini (docs/DESIGN_RULES.md rules 2 and 3); it needs the viewer extra (Flask).
"""
import argparse
import json
import logging
import os
import time
import urllib.request
import webbrowser
from collections.abc import Callable, Mapping

import numpy as np

from jigsaw.session import open_session, run_session

log = logging.getLogger(__name__)

DEFAULT_HOST = "reachy-mini.local"
DAEMON_PORT = 8000


def http_get(url: str, timeout: float) -> dict | None:
    """GET url and parse the JSON body (`null` gives None)."""
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def http_post(url: str, timeout: float) -> dict | None:
    """POST to url with an empty body and parse the JSON answer (`null` or empty gives None)."""
    req = urllib.request.Request(url, data=b"", method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def _url(host: str, path: str) -> str:
    return f"http://{host}:{DAEMON_PORT}{path}"


def probe_robot(host: str, timeout: float = 2.0, get: Callable[[str, float], dict] = http_get) -> dict | None:
    """The daemon status at host, or None when nothing answers (refused, timed out, name not resolved, not JSON)."""
    try:
        return get(_url(host, "/api/daemon/status"), timeout)
    except (OSError, ValueError, TimeoutError):
        return None


def free_app_slot(host: str, get=http_get, post=http_post, wait_s: float = 10.0, sleep=time.sleep) -> bool:
    """Stop the app the daemon is running, if any, and wait until the slot is free. False if it is still busy
    after wait_s polls (one per second)."""
    # UNVERIFIED: docs/source/SDK/apps.md "Via the REST API" (reachy-mini 1.15.0); P4 step 6b runs it on the robot.
    # The GET returned null with no app running on the robot on 28 Nov (read-only check, DECISIONS entry 40).
    current = get(_url(host, "/api/apps/current-app-status"), 2.0)
    if current is None:
        return True
    name = (current.get("info") or {}).get("name", "an app")
    print(f"stopping the running app: {name}")
    # UNVERIFIED: docs/source/SDK/apps.md "Via the REST API" (reachy-mini 1.15.0); P4 step 6b runs it on the robot
    post(_url(host, "/api/apps/stop-current-app"), 5.0)
    for _ in range(int(wait_s)):
        sleep(1.0)
        if get(_url(host, "/api/apps/current-app-status"), 2.0) is None:
            return True
    return False


def pick_mode(status: Mapping | None) -> str:
    """"robot" for a daemon driving real hardware, "sim" for no daemon or a simulated one."""
    if status is None or status.get("simulation_enabled") or status.get("mockup_sim_enabled"):
        return "sim"
    return "robot"


def wait_for_ctrl_c() -> None:
    """Block until Ctrl+C (KeyboardInterrupt reaches main, which exits cleanly)."""
    while True:
        time.sleep(1.0)


def parse(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="jigsaw-demo", description="Start the Reachy Jigsaw demo: the robot if one "
                                 "answers, else the simulation, with the viewer in the browser.")
    ap.add_argument("--mode", choices=["auto", "robot", "sim", "replay"], default="auto")
    ap.add_argument("--host", default=None, help=f"robot address (default $JIGSAW_HOST, else {DEFAULT_HOST})")
    ap.add_argument("--frames", default=None, help="folder of saved frames for --mode replay")
    ap.add_argument("--port", type=int, default=8765, help="viewer port")
    ap.add_argument("--seed", type=int, default=0, help="simulation story seed")
    ap.add_argument("--once", action="store_true", help="the simulation plays its story once instead of looping")
    ap.add_argument("--voice-in", action="store_true", help="robot only: also listen for spoken commands")
    ap.add_argument("--max-frames", type=int, default=None, help="exit after this many frames")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    ap.add_argument("--keep-app", action="store_true", help="do not stop the app the robot is running")
    a = ap.parse_args(argv)
    if a.mode == "replay" and a.frames is None:
        ap.error("--mode replay needs --frames DIR")
    return a


def summary(out: dict) -> str:
    """The one-line summary scripts/run_demo.py prints."""
    said = ", ".join(f"R{r.row + 1} C{r.col + 1} turn {r.turn}" for r in out["announced"]) or "nothing"
    return f"{out['frames']} frames, {out['dropped']} dropped, {out['gave_up']} give-ups; announced: {said}"


def _head_pose(gestures) -> str:
    """Where the gesture code left the head, for the log after Ctrl+C (P3 Review Focus 3)."""
    for name in ("current_head_pose", "pose"):
        get = getattr(gestures, name, None)
        if callable(get):
            try:
                return str(np.round(np.asarray(get(), dtype=float), 3).tolist())
            except Exception as e:  # the robot may already be gone; the exit must stay clean
                return f"unknown ({e!r})"
    return "unknown"


def _choose(a: argparse.Namespace, host: str, probe) -> str:
    if a.mode != "auto":
        print(f"mode {a.mode} (--mode {a.mode})" if a.mode != "sim" else "simulation (--mode sim)")
        return a.mode
    status = probe(host)
    mode = pick_mode(status)
    if status is None:
        print(f"no robot at {host}: starting the simulation (pass --host <IP> or set JIGSAW_HOST to name the robot)")
    elif mode == "sim":
        print(f"the daemon at {host} is simulated: starting the simulation")
    else:
        print(f"robot found at {host}: starting the robot demo")
    return mode


def main(argv: list[str] | None = None, *, probe=probe_robot, free=free_app_slot, open_browser=webbrowser.open,
         wait=wait_for_ctrl_c) -> int:
    """jigsaw-demo (P3 spec L1 to L5). 0 when done or stopped with Ctrl+C, 2 when --mode robot cannot connect."""
    a = parse(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    host = a.host or os.environ.get("JIGSAW_HOST") or DEFAULT_HOST
    s = None
    try:
        mode = _choose(a, host, probe)
        if mode == "robot" and not a.keep_app:
            try:
                if not free(host):
                    print(f"the app running on {host} did not stop within 10 s; the robot may refuse the connection")
            except (OSError, ValueError) as e:      # --mode robot skips the probe, so this is the first HTTP call
                print(f"cannot reach the daemon at {host}: {e} (pass --host <IP> or set JIGSAW_HOST)")
                if a.mode == "robot":
                    return 2
                print("falling back to the simulation")
                mode = "sim"
        kw = dict(host=host, frames_dir=a.frames, seed=a.seed, loop=not a.once, viewer_port=a.port,
                  voice_in=a.voice_in and mode == "robot")
        try:
            s = open_session(mode, **kw)
        except (OSError, ImportError) as e:      # ConnectionError is an OSError; ImportError: no reachy_mini here
            if a.mode == "robot" or mode != "robot":
                print(str(e))
                return 2
            print(str(e))
            print("falling back to the simulation")
            s = open_session("sim", **kw)
        if s.url is None:
            print(f"viewer not started: port {a.port} is in use; the demo runs without the page")
        else:
            print(f"viewer at {s.url}")
            if not a.no_browser:
                open_browser(s.url)
        out = run_session(s, max_frames=a.max_frames)
        print(summary(out))
        if a.max_frames is None:
            print("frames done; the viewer stays up until Ctrl+C")
            wait()
    except KeyboardInterrupt:
        print("stopped (Ctrl+C)" + (f"; head pose {_head_pose(s.gestures)}" if s is not None else ""))
    finally:
        if s is not None:
            s.close()
    return 0
