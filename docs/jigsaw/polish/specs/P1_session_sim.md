# P1 spec: session wiring and the simulation

Covers audit findings A2, A3, A4, A6, A7, A8, A10 (server side) and A12 (speech). Python only. Interfaces are in `../CONTRACT_CHANGE_P.md`; this file says what they must do.

## Why

The demo has three situations: the robot is there, the robot is not there, and the robot is there but something fails in the room. Today only the first has a real path. This workstream gives all three the same loop (`jigsaw.app.run`) with different parts plugged in, and makes the no-robot case good enough to show on a projector.

## Requirements

### Simulation (`jigsaw/sim.py`)

- **S1 Paced by the clock, not by the reader.** `StorySource.frames()` renders the scene for the current time and yields at most `fps` frames per second. A slow reader skips moments; it never falls behind or races ahead. (Today the renderer yields as fast as it is read, which is how pieces get lost.)
- **S2 A fixed opening, then the rest.** `script(seed)` returns 35 beats, one per piece. The first five are `DEMO_BEATS`, the same pieces and turns as DEMO_CHECKLIST: (0,0) turn 0, (1,2) turn 1, (3,4) turn 2, (5,1) turn 0 with a finger for the first 8 s, (6,3) turn 3. The other 30 pieces follow in an order and with turns drawn from the seed.
- **S3 One beat** is: empty mat 1.2 s, slide in 0.6 s, hold 7 s (finger beats hold `finger_s` + 7 s), slide out 0.6 s. During the hold the piece wobbles by at most 2.5 degrees so the picture is alive but the turn is never in doubt.
- **S4 Stable picture.** Within one beat the piece position, tilt, mat brightness and finger position do not jump from frame to frame: each beat renders with its own fixed seed, and only the angle and the slide vary.
- **S5 Reads are real.** Frames go through the unchanged `PieceReader`. Each demo beat reads as its own piece and turn; the empty mat rejects as `no_grid`; the finger frames reject as `no_window`, so the robot gives up with "Move your fingers to the edge of the piece." and then, when the finger lifts, announces the piece.
- **S5a The finger is a thumb drawn by `sim.py`**, not `photograph(finger=True)`: a skin-coloured stroke 90 px wide (0.4 of the piece) from the bottom edge of the frame to the centre of the piece, with a round tip. Checked while planning: at 90 px all 24 trial frames rejected as `no_window`; at 130 px they became `no_grid`, which would end the presentation instead of causing a give-up; the renderer's own thin finger was still read in every one of 60 seeds.
- **S6 Pose works.** Frames carry `K_SIM` and `D = None`, so `piece_pose` returns a pose and the 3D view shows the piece.
- **S7 Loop.** With `loop=True` the story restarts after the last beat and calls `on_restart` first, which the session uses to clear the board. With `loop=False` `frames()` ends.
- **S8 Uses the renderer as it is.** `render.py` is not edited. The slide is a translation of the finished frame with the edge colour repeated.

### Head (`SimHead`, `HeadPublisher`, `HeadGestures`)

- **S9** `SimHead.nod()` and `shake()` block for the same durations as the robot's gestures (the `NOD` and `SHAKE` tables in `jigsaw/robot/reachy.py`) and `pose()` returns the interpolated head pose at any moment, identity when idle.
- **S10** `HeadPublisher` publishes a `head` event only when the pose differs from the last one published, and survives a `get_pose` that raises or returns None.
- **S11** `HeadGestures` holds the gesture code that `ReachyRobot` has today, so a simulated daemon (no camera, no audio) can nod. `ReachyRobot` behaves exactly as before; `owns_mini=False` stops `close()` from closing a `ReachyMini` it was given.

### Sound and commands

- **S12 Browser audio.** `BrowserAudio.play` stores the clip, publishes an `audio` event and blocks for the clip's length, whether or not a page is open. The page plays `GET /audio/<id>.wav`.
- **S13 Speech without Piper.** `synthesizer()` returns a function that looks a sentence up in the speech pack, falls back to `tts.synthesize`, and if neither is available returns silence of 0.06 s per character with one warning. The demo never fails because a voice file is missing; the sentence is on screen either way.
- **S14 Speech pack.** `scripts/build_speech_pack.py` writes all 143 sentences (35 positions x 4 turns, 3 rejects) at 16 kHz, 16-bit, to `assets/voice/speech_pack.npz`, which is git-ignored like the voice file.
- **S15 On-screen commands.** `POST /command` feeds a `CommandQueue`; the session merges it with the voice listener when there is one. `"stop"` is refused over HTTP: a stray click must not end a demo.
- **S16 Reset reaches the app.** A `"reset"` clears the app's board and its `Stable`, so the same piece can be announced again without restarting.

### Session (`jigsaw/session.py`)

- **S17** `open_session` builds this table and nothing else:

| mode | frames | gestures | audio out | head pose from | voice in |
|---|---|---|---|---|---|
| `robot` | `ReachyRobot` | the robot | the robot | `current_head_pose` | if `voice_in` |
| `sim`, no `mini` | `StorySource` | `SimHead` | `BrowserAudio` | `SimHead.pose` | never |
| `sim`, with `mini` (simulated daemon) | `StorySource` | `HeadGestures(mini)` | `BrowserAudio` | `current_head_pose` | never |
| `replay` | `ReplaySource` | `SimHead` | `BrowserAudio` | `SimHead.pose` | never |

- **S18** It starts the viewer on the given host and port, publishes the `mode` event, starts the `HeadPublisher`. If the port is taken, `Session.url` is None and the session still runs.
- **S19** `run_session` runs `app.run` with `synthesizer()`. When `stop` is set it pushes `"stop"` and closes the source, so the loop ends within one sentence. `Session.close()` is safe to call twice.

## Review focus (things no happy-path test covers)

1. No browser is open, or the page never unlocks sound: the story must still advance at the same pace.
2. Two pages are open: both get the `mode`, the board and the audio; nothing is consumed by one page.
3. `reset` arrives while a sentence is playing: the board clears after the sentence, and no announce for the old piece follows.
4. `stop` is set while `play` is blocking: the session ends after that sentence, not after the story.
5. `get_current_head_pose` raises on a second thread: one warning, no crash, the demo continues without head motion.

## Out of scope

Editing any core module, `scripts/run_demo.py` (it keeps working as it is), the experiment scripts. Matching the JPEG to its frame event (DECISIONS 28, still cosmetic). Any viewer UI code (P2).

## Done when

`uv run pytest` passes with the new tests, ruff is clean, and `git diff --stat main -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results` prints nothing.
