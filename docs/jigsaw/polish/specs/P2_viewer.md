# P2 spec: the viewer

Covers audit findings A3 to A6 (page side), A7, A10 and the general look. TypeScript in `viewer-ui/`, plus the committed build in `jigsaw/viewer/static/`. Event shapes are in `../CONTRACT_CHANGE_P.md`.

## Why

The page is what the room looks at. Today the camera and board panels are good and the middle panel is a grey ellipsoid that says "No piece pose". The page is silent, has no controls, and gives no sign of whether it shows a robot or a simulation.

## Requirements

### State and honesty

- **V1 Mode badge.** A `mode` event sets a badge in the footer: `SIMULATION` (amber) for `sim`, `LIVE ROBOT` (green) for `robot`, `REPLAY` (grey) for `replay`. Text, not colour alone. Before any `mode` event there is no badge.
- **V2 Idle prompt.** The status line already shows "Show Reachy the back of a piece." when there is no sentence. Keep it, and keep it after a reset.

### Sound

- **V3** An `audio` event plays `/audio/<id>.wav` once. Browsers block sound until a click, so the page shows a full-width "Click to turn the sound on" bar until the first click or key press, then never again in that page load. `?mute=1` in the URL turns sound off and hides the bar. A failed fetch or a blocked play is ignored.

### Controls

- **V4** Footer buttons: "Where does it go?" (`ask`), "Say it again" (`again`), "Next piece" (`next`), "Reset board" (`reset`). Each sends `POST /command`. Keys W, A, N and R do the same when no input has focus. There is no stop button. A failed request shows "command not sent" next to the connection dot for 2 s.

### 3D panel

- **V5 Recognisable robot.** Replace the ellipsoid with a simple Reachy Mini built from primitives: a base, a body, a head with two dark eye lenses, two antennas. No downloaded model, no new dependency.
- **V6 The head moves smoothly.** The head group eases toward the latest `head` pose every animation frame (spherical interpolation, time constant about 80 ms), so 20 events per second look continuous.
- **V7 The camera's view is drawn to scale.** Field of view 87.6 degrees horizontal at 16:9, from fx 667.27 at 1280 px in `results/probes/p2.txt`. This replaces the 70 degree placeholder and its UNVERIFIED mark.
- **V8 The piece is what was read.** When a frame has a pose, draw a rectangle of `cells[1] * 3.6` by `cells[0] * 3.6` mm at that pose, textured as a cell grid, and ease its position the same way as the head. On a read, a label above it says "Row r, column c". It fades out over 0.5 s after the pose goes null, so a single rejected frame does not make it blink.
- **V9 A reading mat** is drawn as a green plane behind the piece, so the scene explains the setup.
- **V10** The existing W8 test hooks stay: `data-testid="scene"`, `data-piece-visible`, and `window.__sceneRenders`, and the panel still renders at 30 frames per second or more at 1920 x 1080.

### Board

- **V11 Turn animation.** When a piece is announced with `rotate_deg` other than 0, its picture appears in the slot rotated by minus `rotate_deg` (how the person holds it) and turns to upright over 0.8 s, about the centre of its cell. With `rotate_deg` 0 it fades in. A page that joins late shows placed pieces upright with no animation.
- **V12 Completion.** At 35 of 35 the caption reads "Puzzle complete".

### Build

- **V13** `npm run build` output is committed to `jigsaw/viewer/static/`, and `tests/test_viewer_server.py::test_committed_build_is_served_with_its_assets` passes, so the demo still needs no Node.
- **V14** Nothing under 28 px at 1920 x 1080 (the existing rule in `style.css`).

## Review focus

1. Sound is never unlocked: the page must stay fully usable and never throw.
2. An unknown event type or a missing new key (an older server): ignored, no crash, old behaviour.
3. Head events stop mid-gesture (server restart): the head eases to the last pose and stays; on reconnect the state resets as today.
4. A key is pressed while the page has no connection: the "command not sent" note, nothing else.
5. `rotate_deg` missing on an announce: treated as 0.

## Out of scope

Server code (P1). A photoreal robot model. Orbit controls. Matching JPEGs to frame events.

## Done when

`npx vitest run`, `npm run e2e` and the Python viewer tests pass; four screenshots of the page (idle, read, give-up, complete) at 1920 x 1080 are saved under `docs/jigsaw/polish/screens/` for the slides.
