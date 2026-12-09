---
title: Reachy Jigsaw
emoji: 👋
colorFrom: red
colorTo: blue
sdk: static
pinned: false
short_description: Reachy Mini reads the back of a jigsaw piece and says where it goes
tags:
 - reachy_mini
 - reachy_mini_python_app
---

# Reachy Jigsaw

Reachy Mini reads the back of a jigsaw piece held over a strongly coloured mat and says where it goes; the page on port 8042 shows the board, the 3D robot and the camera's field of view. It runs the same session as the laptop launcher (`jigsaw-demo`), in simulation when the daemon is simulated.

It is installed from the COMP 5112 repository and is not published on Hugging Face.

Install, after the repository's `jigsaw` package (full steps in `docs/jigsaw/DEPLOY_ROBOT.md`):

```bash
pip install -e "<repo>[viewer]"
pip install --no-deps -e "<repo>/apps/reachy_jigsaw"
```

## Try it on the laptop without the robot

1. From the repository root, once: `uv pip install --no-deps -e apps/reachy_jigsaw` (a plain `uv sync` removes it again; `uv sync --inexact` keeps it).
2. Start a simulated daemon: `uv run reachy-mini-daemon --mockup-sim --no-media`.
3. Open Reachy Mini Control, connect to the local daemon, then choose Applications, Reachy Jigsaw, Start.
4. The page shows the SIMULATION badge. Click the page once to turn on sound.
5. Stop frees the app slot within a few seconds.

`uv run python scripts/check_app_sim.py` runs the same check without the GUI and prints PASS or FAIL.
