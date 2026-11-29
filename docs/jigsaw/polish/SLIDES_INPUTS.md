# Slide inputs for Phase 6.1 (prepared 29 Nov, before the robot session)

Phase 6.1 changes slides 2 to 4 of `presentation/animation_build/slides.py` from "expected" to "measured", rebuilds the deck, and updates the Google Slides copy in place. The robot numbers do not exist yet, so `slides.py` was **not** edited tonight. This file lists every string that will change, the replacement, and where each number comes from, so the edit after Phase 2 is mechanical. `{...}` marks a value to copy from the named file after the session.

## Numbers already fixed (simulation, checked against `results/sim_summary.md` on 29 Nov)

| Slide text now | Source line in `sim_summary.md` | Status |
|---|---|---|
| "0 of 21,600" wrong reads on simulated photos, for each decoder (slide 3) | Prediction 3: 0 of 21600 for each pattern and decoder | matches |
| "0 of 300" with one forced misread; control "67 of 300" (slide 3) | Prediction 2: 67 of 300 (orient), 0 of 300 (strong) | matches |
| slide 3 notes: same three numbers | same | matches |

Not on the slides but available if wanted: 0 of 21,436 reads with at most one misread cell were wrong, per decoder (Prediction 1).

## Strings that change after the robot session

| Slide | `slides.py` now | After Phase 2 | Source |
|---|---|---|---|
| 1 notes | "The robot test is scheduled for 27 November, so the robot behaviour in these slides is expected behaviour, not a measured result." | "The robot test ran on {date}: {n_correct} of {n_reads} reads correct, {n_wrong} wrong." | `results/physical_summary.md` |
| 2 title | "Expected result: placing a piece from one window" | "Result: placing a piece from one window" | none |
| 2 | "Planned: speech and a nod" | "Speech and a nod (measured on the robot)" | runbook step 6 outcome |
| 2 notes | "the planned output is a spoken sentence and a nod ... The turn wording has not been checked on real pieces yet." | "the output is a spoken sentence and a nod. The turn wording was checked on real pieces on {date} (runbook step 5)." | runbook step 5 outcome |
| 3 title | "Expected result: a single misread cell is rejected" | "Result: a single misread cell is rejected" | none |
| 3 | "Planned: speech and a head shake" | "Speech and a head shake (measured on the robot)" | runbook step 6 |
| 3 caption | "Rendered images only. Not yet measured on the robot." | "Rendered images, and on the robot: {n_wrong} wrong of {n_reads} reads (Wilson 95 percent {lo} to {hi} percent)." | `results/physical_summary.md` |
| 3 notes | "None of this has been measured on the robot yet." | "On the robot, 35 pieces at 8 angles: {n_wrong} wrong of {n_reads}." | `results/physical_summary.md` |
| 4 stage 1 | "Robot test pending" | "Tested on the robot" | runbook steps 1 and 7 |
| 4 outputs | ('Speech', 'not yet run'), ('Nod or shake', 'robot test pending'), ('3D viewer', 'tested with replays') | ('Speech', 'runs on the robot'), ('Nod or shake', 'tested on the robot'), ('3D viewer', 'live, in Reachy Mini Control') | gate, ROBOT_CHECKLIST step 15 |
| 4 footer | "Next: robot test on 27 Nov. All 35 printed pieces at 8 angles (280 presentations) ..." | "Robot test: all 35 printed pieces at 8 angles (280 presentations): {n_wrong} wrong of {n_reads} reads." | `results/physical_summary.md` |
| 4 notes | "The robot interface code is written but has not been run against the robot. The speech code is written, but the text-to-speech voice has not been installed or run. The 3D viewer is built and tested with replayed events. The next step is the physical test on 27 November ..." | State what ran: the robot interface (runbook), the Piper voice (a prebuilt speech pack of 143 sentences, built 28 Nov in P1), the 3D viewer live from the app, and the physical numbers. | P1 handoff, gate entry 39 |

Already true tonight, whatever the robot shows: the speech voice is installed and runs locally (P1 built `assets/voice/speech_pack.npz` with Piper, 143 sentences), and the 3D viewer runs live in the simulation and in the Reachy Mini app against a simulated daemon (`results/probes/check_app_sim.txt`). Only claims about the robot itself wait for Phase 2.

## How to apply (Phase 6.1, after Phase 2)

1. Edit the strings above in `presentation/animation_build/slides.py`, numbers copied from the files named, never typed from memory.
2. Rebuild as `presentation/animation_build/README.md` says.
3. Update the Google Slides copy in place (TJ, in the browser) so the link and the animations survive.
