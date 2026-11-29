"""One-click start of the demo (P3 spec L1 to L6): find the robot's daemon, free its app slot, pick the mode.

`import jigsaw.launch` needs neither reachy_mini nor Flask (CLAUDE.md rules 2 and 3).
"""
import json
import time
import urllib.request
from collections.abc import Callable, Mapping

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
