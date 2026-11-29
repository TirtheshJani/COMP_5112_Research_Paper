# HANDOFF_P2: viewer polish

Branch `polish/p2-viewer`, worktree `.worktrees/p2-viewer`, branched from `main` at `ac743d7` (after P0). Plan: `docs/jigsaw/polish/plans/2026-11-25-p2-viewer.md`, Tasks 1 to 6. Spec: `docs/jigsaw/polish/specs/P2_viewer.md`. Event shapes: `docs/jigsaw/polish/CONTRACT_CHANGE_P.md` section 1. No Python file, no frozen file and no `CONTRACTS.md` signature was changed. Not merged, not pushed: the orchestrator runs the review and the merge.

## What was built

| Spec | Where | What |
|---|---|---|
| state | `viewer-ui/src/state.ts` | `mode`, `audio`, `arrivals` in the page state; `frame.cells`, `announce.rotate_deg`, `mode` and `audio` events. An `announce` records `arrivals[key]`, a `board` event never adds one and drops the ones no longer placed. Unknown events and missing keys are ignored. The page-local reconnect `reset` clears everything, `mode` included. |
| sample | `tests/data/events_polish.jsonl` | 54 events: mode sim, empty board, 5 `no_grid`, 6 reads of row 1, col 2, turn 1 (grid, rvec and tvec copied from the turn 1 reads of `events_sample.jsonl`, `cells` [13, 14]), announce with `rotate_deg` 90, board, audio 1, a 10-step head nod, 5 `no_grid`, 16 `no_window` with grid and cells but no pose, give_up "Move your fingers to the edge of the piece.", audio 2, 5 `no_grid`. |
| V1 | `Controls.tsx` `ModeBadge` | Footer badge: SIMULATION (amber), LIVE ROBOT (green), REPLAY (grey); absent before a `mode` event. |
| V4 | `useCommands.ts`, `Controls.tsx` | Four buttons with their key in a `<kbd>` (hidden from the accessible name); W, A, N, R keys when no field has focus and no modifier is held; `POST /command`; "command not sent" next to the connection dot for 2 s on any failure. Reset falls back to `POST /reset` when `/command` answers 404 or 405 (an older server). |
| V3 | `useAudio.ts`, `SoundBar.tsx` | One `new Audio("/audio/<id>.wav").play()` per clip id, rejection swallowed; yellow full-width bar until the first click or key press; clips that arrive while locked or muted are skipped, not queued; `?mute=1` hides the bar and fetches nothing; `window.__audioPlayed` for tests. |
| V5 to V10 | `scene.ts`, `ScenePanel.tsx` | Reachy Mini from three.js primitives (base, body, rounded-box head with two dark lenses, two antennas tilted 15 degrees outward); head eased by slerp with `easeFactor(dt, 80)`; field of view 87.6 degrees at 16:9 from fx 667.27 (results/probes/p2.txt), its UNVERIFIED mark removed; piece sized by `pieceSizeMm(cells)` with a cols x rows cell texture, eased the same way, faded over 0.5 s after the pose goes null; 220 mm green mat 4 mm behind it; "Row r, column c" label sprite on a read; `data-head-pitch` on the scene host. W8 hooks kept. |
| V11, V12 | `BoardPanel.tsx`, `style.css` | `data-arrival` = turn / fade / none and `--from-deg` on each piece `<g>`; the picture and its clip turn together about the cell centre over 0.8 s ease-out, or fade in; none for a late join; `prefers-reduced-motion` skips it. Caption "Puzzle complete" at 35 of 35. |
| V13 | `jigsaw/viewer/static/` | Rebuilt by `npm run e2e` and committed. |
| V14 | `e2e/polish.spec.ts` | No text outside SVG under 28 px at 1920 x 1080. |
| screens | `e2e/screens.spec.ts`, `docs/jigsaw/polish/screens/` | idle, read, give-up and complete at 1920 x 1080, device scale factor 2 (3840 x 2160 PNG). |

Tests added: 13 unit tests (`state.test.ts` 5, `useCommands.test.ts` 1, `scene.test.ts` 5, `board.test.ts` 2) and 11 e2e tests in `polish.spec.ts` (V1, V4, failed note, V3, mute, play() rejects, V6, V8/V10, V11, V11 pivot, V14), plus the 2 screenshot tests (skipped unless `SCREENS=1`).

## Commands and output (real, from this worktree)

Setup and baseline (before any change):

```
$ uv sync --inexact --extra dev --extra viewer --extra print
$ cd viewer-ui && npm ci && npx playwright install chromium
$ npx vitest run
      Tests  16 passed (16)
$ npm run e2e
  9 passed (1.3m)
```

The full pytest suite needs the `experiment` extra (statsmodels), so the worktree was synced as P0 did: `uv sync --inexact --extra dev --extra print --extra voice --extra viewer --extra experiment --extra robot`.

Each task: failing test first, then implementation, then the task's test file, the full e2e suite where touched, `uv run ruff check .` and the full `uv run pytest`. Every task ended with `All checks passed!` and `406 passed, 2 skipped`.

Final runs, after Task 6:

```
$ npx vitest run
 Test Files  5 passed (5)
      Tests  29 passed (29)

$ npm run e2e
  2 skipped
  20 passed (2.2m)

$ uv run pytest tests/test_viewer_server.py tests/test_viewer_outlines.py tests/test_viewer_replay.py
18 passed in 5.40s

$ git diff --stat main -- jigsaw ':!jigsaw/viewer/static' scripts tests ':!tests/data/events_polish.jsonl'
(nothing)

$ uv run ruff check .
All checks passed!
$ uv run pytest
406 passed, 2 skipped in 378.66s (0:06:18)

$ git diff --stat main -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results/sim_puzzle.csv results/sim_dense.csv results/sim_summary.md
(nothing)

$ SCREENS=1 npx playwright test e2e/screens.spec.ts
  2 passed (33.9s)
```

The `2 skipped` in e2e are the two screenshot tests. The `2 skipped` in pytest were already there in this environment (P0 recorded `408 passed` on a machine where they ran).

## Decisions taken without TJ

1. **Reset fallback on 405 as well as 404.** The plan says fall back to `POST /reset` when `/command` answers 404. The server on `main` answers 405 (its static route takes GET only), checked with Flask's test client. Falling back on either keeps the old W6 "reset clears the board" test passing unchanged.
2. **`useCommands.test.ts` stands in for a text field with `{ tagName: "INPUT" }`.** vitest runs in node and no DOM package is installed ("no new dependency"), so `document.createElement("input")` would throw. `commandForKey` reads `tagName` and `isContentEditable`, not `instanceof HTMLElement`.
3. **The first render is synchronous (`flushSync` in `main.tsx`).** The plan's "failed command" test presses W right after `page.goto`; with React's scheduled first render the key listener was not yet attached and the press was lost (confirmed: with a 1 s wait it passed). `main.tsx` is under `viewer-ui/**` but not in the plan's Task 2 file list.
4. **Sound unlocks on `click` and `keydown`, not `pointerdown`.** With `pointerdown`, the bar was removed between pointerdown and click, so the click went to the page beneath (Playwright: "html intercepts pointer events") and V3 could never pass. The spec's wording is "until the first click or key press". A skipped clip is not marked as played, so the next event with that id (a replay loop) can still play once.
5. **Clip ids are forgotten when the page-local reconnect reset clears `audio`**, so a restarted server that counts clips from 1 again is not silenced.
6. **App.tsx is unchanged in Task 4.** The plan says pass `frame.cells` and the decision; `ScenePanel` already receives the whole `frame`, which carries both.
7. **3D view position.** The viewer camera sits in front of the robot and to its right, so the lenses, the field of view and the mat are all visible; seen from behind, the lenses were hidden.
8. **The board turn pivots on the cell centre by nesting, not by `transform-box: fill-box; transform-origin: center`.** The plan's recipe turns about the centre of the whole picture, because a clipped `<image>`'s bounding box is the full picture. An extra e2e test pins the pivot. With the plan's recipe it is 160 px off; with the nesting it is within 5 px.
9. **`--from-deg` is `-rotate_deg` deg, as the plan's test expects, and the CSS rotates by `-1 * var(--from-deg)`.** `rotate_deg` is counter-clockwise positive (CONTRACT_CHANGE_P), while CSS `rotate()` is clockwise on screen. So `rotate(var(--from-deg))` would start the piece a quarter turn counter-clockwise and turn it clockwise, the opposite of the spoken "a quarter turn to the left". The pivot test checks that it starts 90 degrees clockwise.
10. **V6 polls the head pitch every 50 ms** (`intervals: [50]`). The plan's poll used Playwright's default back-off (up to 1 s), which stepped over the 0.3 s nod peak once in a full e2e run.
11. **The V14 check passed on its first run.** Task 2 set every new element to at least 28 px, so no fix in `style.css` was needed.
12. **The screenshot spec is skipped unless `SCREENS=1`.** Every run gives different PNGs (timing), so the plain `npm run e2e` would otherwise leave committed files changed. The shots use `?mute=1` so the sound bar does not cover a slide.
13. **The plan's baseline said 14 vitest tests; there were 16.**

## Still UNVERIFIED

- `viewer-ui/src/scene.ts` `headToScene`: the frame of the `head` event pose (robot frame, x forward, z up) is from the SDK docs; P4 clears it on the robot.

## Noticed outside these files

- `main` moved after the branch point (`da308fb`, `c4c7dbd`, `94f7279`: P0 R0 benchmark, CI viewer extra, handoff line). Because of that, `git diff --stat main -- results` lists `results/probes/r0_bench_robot.txt`. This branch never touched it: `git diff --stat ac743d7 -- results` prints nothing. Expect a clean merge.
- Vite warns that the bundle is over 500 kB (three.js). It is harmless for a local page.
- `scripts/replay_events.py` renders `no_window` frames on clutter with no grid in the JPEG, while the event carries a grid, so the amber overlay sits over a picture without a mat. That is cosmetic, and it is in a P1/S7 file.

## Open questions

- Does P1's `TURN_ROTATE_DEG` give +90 for turn 1, matching the sentence "a quarter turn to the left"? The page turns the piece counter-clockwise for a positive `rotate_deg`.
- Should the slides use the screenshots with the sound bar? They are taken muted, without it.

## Review

The reviewer-subagent step, the merge and the push were left to the orchestrator, as instructed.

## Review findings

The reviewer reported four findings. Two were confirmed and fixed; two were not confirmed and were left alone. Each fix changed a test only: no source file under `viewer-ui/src`, no build output and no frozen file changed.

| Id | Finding | Confirmed | What happened |
|---|---|---|---|
| F1 | The test titled "sound bar stays and nothing throws when play() rejects" never unlocks sound, so play() is never called and the rejection path is untested. | yes | Fixed in `75f03d1`. An assertion that the 404 audio route is fetched failed first (`Expected: > 0, Received: 0`). The test now checks the bar while locked, clicks it, waits for the clip fetch, then asserts no page error and an empty `__audioPlayed`. Mutation check: with the `.catch` removed from `useAudio.ts` the test fails with `NotSupportedError: Failed to load because no supported source was found.`; the mutation was reverted and the build rebuilt to the committed bytes. |
| F2 | The test pinned to "head stays at last pose when events stop" only checks easeFactor numerically and cannot fail if the hold behaviour breaks. | yes | Fixed in `15c05de`. A new e2e test in `polish.spec.ts`, "head stays at the last pose when head events stop", replays (on its own port, 8773, from a temporary events file) one head event pitched 10 degrees, then 8 s of frames with no head event, and asserts `data-head-pitch` stays above 9.5 for 4 s. Mutation check: with `ScenePanel` resetting the head target 1 s after the last head event, the new test fails (`Expected: > 9.5, Received: 0`) while the unit test `ease converges and holds` still passes. Mutation reverted, build rebuilt to the committed bytes. Review focus 3 is now pinned by this e2e test; the unit test stays as a check of `easeFactor` alone. |
| F3 | W9 (disconnect and recover) crashed the Playwright worker once in the full e2e run, so the suite can be flaky. | no | Not changed. W9 passed in the full e2e run after the fixes (`ok 21 ... W9 ... (8.2s)`). |
| F4 | Unlock on any keydown, including modifier-only keys, may not count as a browser user activation, so the clip would be marked played yet stay silent. | no | Not changed and not investigated: it was not confirmed and is outside the fix list. Note for whoever picks it up: `useAudio` adds the id to its `played` set before calling `play()`, while `__audioPlayed` only gets ids whose `play()` resolved. |

Decisions taken without TJ while fixing:

1. **F2 is pinned by an e2e test, not a unit test.** vitest runs in node with no DOM or WebGL, so `ScenePanel` cannot be rendered there, and the fix list allows no refactor that moves the head target into `scene.ts`. The test writes its events file to the OS temp folder, not to `tests/data/`, because the plan forbids new files there except `events_polish.jsonl`.
2. **The plan file keeps its old pin text.** The fix is recorded here instead of editing `docs/jigsaw/polish/plans/2026-11-25-p2-viewer.md`.

Runs after both fixes:

```
$ npx vitest run
 Test Files  4 passed (4)
      Tests  29 passed (29)

$ npm run e2e
  2 skipped
  21 passed (2.5m)

$ uv run ruff check .
All checks passed!

$ uv run pytest
406 passed, 2 skipped in 377.41s (0:06:17)

$ git diff --stat main -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results/sim_puzzle.csv results/sim_dense.csv results/sim_summary.md
(nothing)
```

vitest now prints `Test Files  4 passed (4)`; the "Final runs" block above says 5 for the same 29 tests. The four test files are `state`, `scene`, `board` and `useCommands`.
