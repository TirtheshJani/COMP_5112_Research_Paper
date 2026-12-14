# Deploy Reachy Jigsaw to the robot (P3 spec L15)

Run these from the repository root in **Git Bash** on TJ's PC, in order. Each step says what you should see. Steps 1, 2, 7 and 8 change nothing on the robot; steps 3 to 6 install, step 9 starts the app, and "Remove everything" puts the robot back.

## What is already known (checked by running, 28 Nov)

| Fact | How it was checked |
|---|---|
| ssh works as `pollen` with the key `~/.ssh/rocky_reachy_ed25519` (no password) | R0, DECISIONS entry 38 |
| The app environment is `/venvs/apps_venv`, Python 3.12.12, and it has `pip` | R0 and `/venvs/apps_venv/bin/pip list` |
| It already has numpy 2.5.5, `opencv-python` 4.14.0.94 (plus `opencv-contrib-python` 5.1.0.95, so `cv2` reports 5.1.0) and reachy_mini 1.15.1 | `pip list` on the robot |
| Flask is **not** installed; it is the only thing `jigsaw[viewer]` must download | `pip list` on the robot |
| `GET /api/apps/current-app-status` returns `null` when no app runs | `curl` on the robot |
| 3.3 GB free on the SD card; `git archive HEAD` is about 20 MB | `df -h ~` on the robot; `git archive ... | wc -c` |
| The robot has internet (PyPI answers) | R0 |
| The CM4 reads 1.5 to 1.6 frames per second, 20 of 20 correct | R0, `results/probes/r0_bench_robot.txt` |

**Not yet run on the robot:** every install step below, the app itself, and `free_app_slot` (the launcher's stop of a running app). At 00:35 on 29 Nov the robot answered ping at 10.0.0.100 but not ssh or port 8000, so nothing was checked after that. If step 1 fails, power-cycle the robot and wait two minutes.

**PyPI has an unrelated package called `Jigsaw`** (3.2.1, "a plugin framework"). That is why step 5 installs the repository's `jigsaw` first and step 6 installs the app with `--no-deps`: pip must never resolve `jigsaw` from PyPI.

## Set up the shell (once per terminal)

```bash
unset SSL_CERT_FILE
IP=10.0.0.100                                   # the robot; check it in Reachy Mini Control if this fails
SSH="ssh -i $HOME/.ssh/rocky_reachy_ed25519 -o IdentitiesOnly=yes pollen@$IP"
SCP="scp -i $HOME/.ssh/rocky_reachy_ed25519 -o IdentitiesOnly=yes"
PIP=/venvs/apps_venv/bin/pip
PY=/venvs/apps_venv/bin/python
```

## Steps

1. **Reach the robot.**
   ```bash
   $SSH "hostname; df -h ~ | tail -1" && curl -s -m 5 http://$IP:8000/api/daemon/status
   ```
   Expect the hostname, about 3.3 GB free, and JSON with `"state":"running"` and `"simulation_enabled":false`.

2. **Save the app environment as it is now**, so step 10 can put it back exactly.
   ```bash
   $SSH "$PIP freeze > ~/apps_venv_before.txt && wc -l ~/apps_venv_before.txt"
   ```
   Expect a line count (about 150).

3. **Copy the committed repository.** `git archive` copies committed files only, so commit first.
   ```bash
   git status --short     # must print nothing except paper/final/
   git archive --format=tar HEAD | $SSH "rm -rf ~/reachy_jigsaw_src && mkdir ~/reachy_jigsaw_src && tar -x -C ~/reachy_jigsaw_src"
   ```
   Expect no output.

4. **Copy the speech pack** (git-ignored, about 12 MB; build it first with `uv run python scripts/build_speech_pack.py` if `assets/voice/speech_pack.npz` is missing).
   ```bash
   $SCP assets/voice/speech_pack.npz pollen@$IP:~/reachy_jigsaw_src/assets/voice/
   ```

5. **Install the repository's `jigsaw` with the viewer extra** (needs internet; about a minute).
   ```bash
   $SSH "$PIP install -e '/home/pollen/reachy_jigsaw_src[viewer]'"
   ```
   Expect `Successfully installed` with `jigsaw-0.2.0`, `flask-3...` and possibly `werkzeug`, `itsdangerous`, `blinker`. **If the line also names `numpy` or `opencv-python`, the environment differs from what was checked: run step 10 and inspect the environment before proceeding.**

6. **Install the app without dependencies.**
   ```bash
   $SSH "$PIP install --no-deps -e /home/pollen/reachy_jigsaw_src/apps/reachy_jigsaw"
   ```
   Expect `Successfully installed reachy_jigsaw-0.1.0`.

7. **Check imports and the entry point.**
   ```bash
   $SSH "cd ~/reachy_jigsaw_src && $PY -c 'import cv2, flask, jigsaw.session; print(cv2.__version__, flask.__version__)' && $PY -c \"from importlib.metadata import entry_points; print([e.name for e in entry_points(group='reachy_mini_apps')])\""
   ```
   Expect `5.1.0 3...` and a list that contains `reachy_jigsaw`. If `import cv2` fails on `libGL`, run `$SSH "$PIP uninstall -y opencv-python && $PIP install opencv-python-headless"` and repeat.

8. **Benchmark from the installed copy** (moves nothing).
   ```bash
   $SSH "cd ~/reachy_jigsaw_src && $PY scripts/bench_reader.py --frames 20 --seed 0"
   ```
   Pass: `20 frames, 20 correct, ... 1.5` or more reads per second. Under 1.5: see decision D1 in `ROBOT_CHECKLIST.md`.

9. **Start it.** In Reachy Mini Control, connected to the robot: Applications, Reachy Jigsaw, Start. The page opens at `http://<IP>:8042/` with the LIVE ROBOT badge. Without the GUI, the same thing over REST:
   ```bash
   curl -s -X POST http://$IP:8000/api/apps/start-app/reachy_jigsaw
   curl -s http://$IP:8000/api/apps/current-app-status          # the app's status
   curl -s -X POST http://$IP:8000/api/apps/stop-current-app    # stop
   curl -s http://$IP:8000/api/apps/current-app-status          # null again within 10 s
   ```

## Remove everything (step 10)

```bash
$SSH "$PIP uninstall -y reachy_jigsaw jigsaw"
$SSH "$PIP freeze > ~/apps_venv_after.txt; comm -13 <(sort ~/apps_venv_before.txt) <(sort ~/apps_venv_after.txt)"
```
The second command lists what the install added and is still there (Flask and its helpers). Remove them with `$SSH "$PIP uninstall -y <names>"`, then:
```bash
$SSH "rm -rf ~/reachy_jigsaw_src ~/jigsaw_bench ~/apps_venv_before.txt ~/apps_venv_after.txt"
```
`~/jigsaw_bench` is the copy R0 used on 28 Nov; it was never installed into the environment.
