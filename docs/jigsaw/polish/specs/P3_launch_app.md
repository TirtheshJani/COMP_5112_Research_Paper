# P3 spec: one-click launcher and the Reachy Mini app

Covers audit findings A9, A11, A12. Needs P1 merged; the end-to-end check needs P2 merged too.

## Why

Starting the demo should be one action, and Reachy Mini Control should be able to do it. Two starters, one session underneath:

- `jigsaw-demo` (and a double-click file) on the laptop. This is the path that has been tested for a week: computation on the laptop, robot over Wi-Fi.
- The Reachy Mini app `reachy_jigsaw`, listed and started in Reachy Mini Control. With a simulated daemon it runs on the laptop. With the Wireless robot it runs on the robot's CM4.

## Requirements

### Launcher (`jigsaw/launch.py`)

- **L1** `jigsaw-demo` with no arguments means `--mode auto`: look for a daemon at `--host`, else `$JIGSAW_HOST`, else `reachy-mini.local` (`GET http://<host>:8000/api/daemon/status`, 2 s timeout). A real robot gives mode `robot`. No answer, or a daemon that reports `simulation_enabled` or `mockup_sim_enabled`, gives mode `sim`, and the terminal says in one line which and why.
- **L2** Before connecting to a real robot it frees the app slot: if `GET /api/apps/current-app-status` shows a running app, it prints the app's name, sends `POST /api/apps/stop-current-app` and waits up to 10 s. This replaces "stop the conversation app in the dashboard". `--keep-app` skips it. Marked UNVERIFIED until Friday.
- **L3** It opens the default browser at the viewer URL once the server answers (`--no-browser` to skip), prints the URL, and keeps the viewer alive after the frames end until Ctrl+C. With `--max-frames` it exits when the frames are done.
- **L4** Flags: `--mode auto|robot|sim|replay`, `--host`, `--frames DIR` (replay), `--port 8765`, `--seed 0`, `--once` (simulation does not loop), `--voice-in` (robot only, off by default: the buttons are the reliable control), `--max-frames`, `--no-browser`, `--keep-app`.
- **L5** If the robot connection fails in `auto`, it falls back to `sim` and says so. In `--mode robot` it exits with code 2 and the existing three-check help text.
- **L6** `Start Jigsaw Demo.cmd` in the repo root runs `uv run --no-sync jigsaw-demo %*` from its own folder with `SSL_CERT_FILE` cleared, and pauses on exit so an error stays readable.

### Reachy Mini app (`apps/reachy_jigsaw/`)

- **L7** Generated with `reachy-mini-app-assistant create reachy_jigsaw apps` (no `--publish`), then edited. `reachy-mini-app-assistant check apps/reachy_jigsaw` is run and its output recorded; a complaint about the missing Hugging Face remote is expected and accepted.
- **L8** `reachy_jigsaw/main.py` has `class ReachyJigsaw(ReachyMiniApp)` with `custom_app_url = "http://0.0.0.0:8042"` as a literal and `dont_start_webserver = True`: our Flask viewer serves that port, so there is one web server, not two.
- **L9** `run(reachy_mini, stop_event)` reads the daemon status from the connected instance, picks the mode with `jigsaw.launch.pick_mode`, opens the session with `mini=reachy_mini`, `viewer_host="0.0.0.0"`, `viewer_port=8042`, `voice_in=False`, and runs it with `stop=stop_event`. It never calls `wake_up`, `goto_sleep`, `play_move` or `play_sound` (CLAUDE.md rule 7).
- **L10** The app distribution depends on `jigsaw[viewer]` and `reachy-mini`. Both are installed editable, from the repo on the laptop or from a copy of it on the robot, so the repo-relative data paths (A12) keep working and no wheel is built.
- **L11** `jigsaw` itself still imports and passes its tests without `reachy_mini` installed (CLAUDE.md rules 2 and 3).

### Proof without the robot

- **L12** `scripts/check_app_sim.py` starts `reachy-mini-daemon --mockup-sim --no-media`, starts the app through the daemon's REST API exactly as Reachy Mini Control does, reads `http://127.0.0.1:8042/events`, and passes when the first event is `mode` with source `sim` and an `announce` and a `head` event arrive within 60 s. It then stops the app through the API, checks that the app slot is free within 10 s, stops the daemon and prints `PASS`. It also prints the sign of the head pitch the daemon reports during the nod next to `SimHead`'s, which settles the UNVERIFIED mark in `jigsaw/sim.py`.
- **L13** One manual step for TJ, written out click by click: Reachy Mini Control connected to that local daemon, Applications, Reachy Jigsaw, Start, the page opens inside the app.

### For the robot (used on Friday by P4)

- **L14** `scripts/bench_reader.py --frames 20 --seed 0` renders 20 frames at 1280 x 720, reads each, and prints reads per second and how many read correctly. It imports only `jigsaw` and runs on the CM4.
- **L15** `docs/jigsaw/polish/DEPLOY_ROBOT.md` gives the exact commands to copy the repo to the robot, install both packages into `/venvs/apps_venv`, copy the speech pack, run the benchmark, and remove everything again.

## Review focus

1. The daemon answers but the camera does not (app still holding it): the existing "no camera frame in 5 s" error, then exit 2 in `robot` mode and simulation in `auto`.
2. Port 8765 or 8042 is taken: the terminal names the port and the demo still runs.
3. Ctrl+C during a sentence or a gesture: one clean exit, no traceback, the head left where the gesture code leaves it and that position logged.
4. The app is stopped by the daemon (SIGINT) while blocked in speech: exits within 10 s.
5. `reachy-mini.local` does not resolve on this Windows laptop (seen before): the probe fails fast and the message says to pass `--host` or set `JIGSAW_HOST`.

## Out of scope

Publishing to Hugging Face. Building wheels or fixing A12 for non-editable installs. Running speech recognition on the robot. A relay that keeps computation on the laptop while the app runs on the robot.

## Done when

The scripted check (L12) passes, TJ has done L13 once, `uv run pytest` and ruff are clean, and the frozen-core diff from P1 is still empty.
