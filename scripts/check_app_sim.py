"""Prove the Reachy Mini app end to end against a simulated daemon (P3 spec L12, plan Task 4).

    uv run python scripts/check_app_sim.py

Starts `reachy-mini-daemon --mockup-sim --no-media`, starts the app `reachy_jigsaw` through the daemon's REST API
exactly as Reachy Mini Control does, reads the viewer's /events on port 8042, then stops the app through the API
and checks that the app slot is free within 10 s. Prints PASS or FAIL: <reason> (exit 0 or 1). Nothing here
touches a real robot: every URL is 127.0.0.1.

HTTP and the event stream use only the standard library. The head pitch comparison imports jigsaw.sim.SimHead
(with a fake clock) so that it compares against the code the simulation actually runs.
"""
import json
import math
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "results" / "probes" / "check_app_sim_daemon.log"
DAEMON = "http://127.0.0.1:8000"
VIEWER = "http://127.0.0.1:8042"
APP = "reachy_jigsaw"


class Fail(Exception):
    pass


def get(url: str, timeout: float = 3.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def post(url: str, timeout: float = 30.0):
    req = urllib.request.Request(url, data=b"", method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def poll(what: str, test, timeout_s: float, every: float = 0.5):
    """Call test() until it returns something truthy; Fail naming the step after timeout_s."""
    end, last = time.monotonic() + timeout_s, None
    while time.monotonic() < end:
        try:
            got = test()
            if got:
                return got
        except (OSError, ValueError) as e:
            last = e
        time.sleep(every)
    raise Fail(f"{what} within {timeout_s:g} s (last error: {last!r})")


def port_free(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def daemon_command() -> list[str]:
    exe = shutil.which("reachy-mini-daemon", path=str(Path(sys.executable).parent)) or shutil.which("reachy-mini-daemon")
    if exe is None:
        raise Fail("reachy-mini-daemon not found (uv sync --extra robot)")
    return [exe, "--mockup-sim", "--no-media"]


def events(timeout_s: float):
    """Yield the JSON events of the viewer's stream until timeout_s has passed."""
    end = time.monotonic() + timeout_s
    with urllib.request.urlopen(VIEWER + "/events", timeout=5.0) as r:
        while time.monotonic() < end:
            line = r.readline().decode("utf-8").strip()
            if line.startswith("data: "):
                yield json.loads(line[6:])


def is_identity(pose) -> bool:
    return all(abs(v - (1.0 if i in (0, 5, 10, 15) else 0.0)) < 1e-6 for i, v in enumerate(pose))


def simhead_pitch_sign() -> int:
    """Sign of -pose[8] at the largest |pose[8]| of SimHead's nod, sampled every 10 ms."""
    from jigsaw.sim import SimHead

    t = [0.0]
    head = SimHead(clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s))
    head.nod()                                   # runs the fake clock to the end; replay it from the start
    total, peak = t[0], 0.0
    for i in range(int(total / 0.01)):
        t[0] = i * 0.01
        p8 = head.pose()[8]
        peak = p8 if abs(p8) > abs(peak) else peak
    return int(math.copysign(1, -peak))


def check(collect_s: float = 60.0) -> list[str]:
    report = []
    if not port_free(8000) or not port_free(8042):
        raise Fail("port 8000 or 8042 is already in use; stop the other daemon or demo first")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as log:
        daemon = subprocess.Popen(daemon_command(), stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
        try:
            status = poll("daemon state running", lambda: (s := get(DAEMON + "/api/daemon/status")) and
                          s.get("state") == "running" and s, 60)
            if not status.get("mockup_sim_enabled"):
                raise Fail(f"daemon is not in mockup simulation: {status}")
            report.append(f"daemon running, mockup_sim_enabled {status.get('mockup_sim_enabled')}")
            post(DAEMON + f"/api/apps/start-app/{APP}")
            report.append(f"POST /api/apps/start-app/{APP}")
            poll("viewer answers on 8042", lambda: urllib.request.urlopen(VIEWER + "/", timeout=2).status == 200, 30)
            first, announce, heads = None, None, []
            for e in events(collect_s):
                if first is None:
                    first = e
                    if e != {"type": "mode", "source": "sim"}:
                        raise Fail(f"first event is {e}, not mode sim")
                elif e.get("type") == "announce" and announce is None:
                    announce = e
                elif e.get("type") == "head" and not is_identity(e["pose"]):
                    heads.append(e["pose"])
                if announce is not None and len(heads) >= 5:
                    break
            if first is None or announce is None or len(heads) < 5:
                raise Fail(f"within {collect_s:g} s: first={first}, announce={announce}, non-identity head events={len(heads)}")
            if (announce["row"], announce["col"], announce["turn"]) != (0, 0, 0):
                raise Fail(f"first announce is {announce}, not row 0, col 0, turn 0")
            report.append(f"first event {first}; announce R{announce['row'] + 1} C{announce['col'] + 1} turn "
                          f"{announce['turn']}: {announce['text']!r}; {len(heads)} non-identity head events")
            peak = max(heads, key=lambda p: abs(p[8]))
            daemon_sign, sim_sign = int(math.copysign(1, -peak[8])), simhead_pitch_sign()
            report.append(f"head pitch sign: daemon {daemon_sign:+d} (pose[8] {peak[8]:+.4f}), SimHead {sim_sign:+d} "
                          f"{'MATCH' if daemon_sign == sim_sign else 'MISMATCH'}")
            t0 = time.monotonic()
            post(DAEMON + "/api/apps/stop-current-app")
            poll("app slot free after stop", lambda: get(DAEMON + "/api/apps/current-app-status") is None or None, 10, 0.25)
            report.append(f"app stopped, slot free {time.monotonic() - t0:.1f} s after POST stop-current-app")
        finally:
            try:
                if get(DAEMON + "/api/apps/current-app-status") is not None:
                    post(DAEMON + "/api/apps/stop-current-app")
            except (OSError, ValueError):
                pass
            daemon.terminate()
            try:
                daemon.wait(15)
            except subprocess.TimeoutExpired:
                daemon.kill()
    return report


def main() -> int:
    try:
        for line in check():
            print(line)
    except Fail as e:
        print(f"FAIL: {e}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
