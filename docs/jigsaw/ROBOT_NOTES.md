# Robot notes: this Reachy Mini (23 Nov 2026, with the checks of 30 Nov and 1 Dec)

What we know about the Reachy Mini used in this project, for anyone who connects to it or reruns the probes. Each value names the file it comes from.

## Robot and software

- Robot: Reachy Mini Wireless (`wireless_version: true`, `camera_specs_name: "wireless"`, `simulation_enabled: false`; results/probes/p1.txt).
- Daemon: version 1.15.0, state "running", Wi-Fi address 10.0.0.100, HTTP port 8000 (`/api/daemon/status` in results/probes/p1.txt).
- SDK on the laptop: reachy-mini 1.15.0, pinned in the `robot` group of pyproject.toml; GStreamer runtime gstreamer-bundle 1.28.3; Python 3.13.12 (results/probes/versions.txt). SDK and daemon versions matched on 23 Nov. By 30 Nov the daemon was 1.15.1, and p4.txt shows the SDK warning `SDK=1.15.0, daemon=1.15.1` at connect.
- Connect from code: `jigsaw.robot.reachy.connect("10.0.0.100")`, which calls `ReachyMini(connection_mode="network", host="10.0.0.100")`. Media arrive over WebRTC (`GstWebRTCClient`, results/probes/p2.txt). Whether `reachy-mini.local` resolves on this Windows laptop is not recorded, so pass the IP.
- Demo starters (P3, 29 Nov): the Reachy Mini app `reachy_jigsaw` (apps/reachy_jigsaw, serves its page on port 8042, started from Reachy Mini Control) and the laptop launcher `jigsaw-demo` / `Start Jigsaw Demo.cmd` (page on 8765). Both open the same `jigsaw.session`.
- Before connecting: robot on and booted, laptop on the same Wi-Fi, the conversation app stopped in the robot's dashboard.
- Never call `wake_up()`, `goto_sleep()`, `play_move()`, `play_sound()`, `start_head_tracking()` or `enable_wobbling()` (docs/DESIGN_RULES.md rule 7). Only `jigsaw/robot/reachy.py` calls `goto_target` and `push_audio_sample` (rule 6).

## What each probe showed

| Probe | Saved output | Result |
|---|---|---|
| p1 status | results/probes/p1.txt | Daemon reachable over HTTP. `/api/camera/specs` lists 7 modes; default R1280x720at30fps; R1920x1080at30fps has crop factor 1.115. Sensor K at 3840 x 2592 (fx 2001.8, fy 2003.1, cx 1905.9, cy 1328.3) and 12 distortion coefficients. |
| p2 camera | results/probes/p2.txt | WebRTC media work from this laptop with no extra GStreamer setup. First frame after 1.53 s, shape (720, 1280, 3) uint8. 194 non-None `get_frame()` results in 10 s (19.4 per s; repeated frames were not checked). K and D readable over the network; K at 720p as the SDK gives it: fx 667.27, fy 556.41, cx 635.29, cy 368.98. No red object was held, so the channel order is not settled. The SDK logged `No Reachy Mini Audio USB device found!` at connect. (This was the 23 Nov run; the file now holds the 30 Nov run with a red object held: channel means about [56, 7, 165], so frames are BGR; 160 frames in 10 s.) |
| p3 live read | results/probes/p3.txt | A live run of 290 frames at 3.7 per s: 204 `reject:no_match`, 86 `reject:no_grid`, no Read (so no wrong Read). The piece and distance used are not recorded. (This was the 23 Nov run; the file now holds the 1 Dec run on the poster board: 223 frames, 0 accepted.) |
| p4 nod | results/probes/p4.txt | On 23 Nov the file was empty (p4 had run only on the mockup simulator). On 30 Nov it ran on the robot: nod and shake with no `MoveBusyError`; the file ends `done: nod and shake`. |
| p7 mat | results/probes/p7.txt | 1 Dec, poster board filling the view: all 5 frames read as paper (paper fraction 1.000, limit 0.05), so the probe failed with `use a more strongly coloured, brighter mat`. |
| live session | results/robot_live_2026-12-13/ | 13 Dec (daemon 1.16.0, vibrant red matte mat): 405 frames over 136.6 s, 140 grid-extracted, 40 accepted reads, 12 announcements across 11 distinct laser-cut pieces (3 orientations), 3 give-ups, 0 wrong reads. |
| p5 motion and media | not run yet | Written 23 Nov; needs the robot. Writes results/probes/motion_media.md ending with `settling_time_s: <value>`. |
| p6 focus | not run yet | Written 23 Nov; needs the robot and a printed piece. Writes results/probes/focus_check.md. |

## Still UNVERIFIED on the robot

- The 720p K correction in `jigsaw.robot.reachy.correct_k` (fy x 1.2, cy = (3.6 cy - 216) / 3), taken from the project instructions (docs/jigsaw/DECISIONS.md entry 7), not measured.
- Gestures: `goto_target` blocking until the move ends, and `MoveBusyError` while another move runs.
- Audio out (`push_audio_sample` non-blocking, 16 kHz) and audio in (float32 (N, 2) or None, 16 kHz).
- Whether gestures drop frames or glitch audio, and the settling time after a gesture (p5).
- Working distance and resolution for reading (p6), and whether a remote client can get 1920 x 1080 at all: the SDK's WebRTC client refuses `set_resolution` while streaming and the daemon has no route to set it.

## Facts about the SDK

Read from `reachy-mini` 1.15.0 on 23 Nov. "(sim)" means a probe ran it against the SDK's own daemon in mockup-simulator mode; "(probe)" means it still needs the robot.

- Python 3.11 or later; `pip install reachy-mini` (on Linux the GStreamer bindings need `libgirepository1.0-dev`; on Windows the wheels include GStreamer).
- `ReachyMini(connection_mode="network", host="reachy-mini.local")` connects to a remote robot; it is a context manager. Default port 8000. (sim)
- HTTP API under `/api`: `/api/daemon/status`, `/api/camera/specs`, `/api/state/full`. (sim)
- `mini.media.get_frame()` returns a BGR `(H, W, 3)` uint8 array or `None` (SDK docstring). (probe: p2)
- `mini.media.camera.K`, `.D`, `.resolution`; resolutions include 1280 x 720 at 30 and 60 fps, 1920 x 1080 and 2304 x 1296. (probe: p2, whether K and D come through WebRTC)
- `goto_target(head=create_head_pose(pitch=..., yaw=..., degrees=True), duration=...)` waits for the move to finish. (sim: p4)
- Media in the simulator needs the GStreamer webrtc plugin; without it the daemon starts but serves no camera. Camera work therefore needs the robot.
- The daemon owns the camera and audio. Stop the conversation app (`rocky_mini`) before the jigsaw app connects.
