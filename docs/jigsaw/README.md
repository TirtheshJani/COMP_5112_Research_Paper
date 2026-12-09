# Reachy jigsaw documents

A person shows a piece grid-side up to the robot, over a coloured reading mat. The camera finds the grid, reads the cells it can see, and decodes every complete 5 x 5 window. All windows must agree on one placement; the piece is the one under the centre of the visible cells. The robot says the row, the column and how to turn the piece, and nods. The same reader feeds the two simulated experiments and the physical test in the paper.

```
frame source --> vision.read_grid --> decode.decode_grid --> stable filter --> voice + gesture
(robot | replay |  (mat silhouette,    (every complete      (3 equal reads)    viewer (3D + board)
 renderer)          grid lines,          5 x 5 window,                          CSV log
                    homography,          one placement)
                    cells + mask)             ^
                                   window table of the 72 x 52 back grid
```

| File | What it is |
|---|---|
| `../DESIGN_RULES.md` | The rules the code follows, numbered; comments in the code cite them |
| `CONTRACTS.md` | The frozen interfaces: types, function signatures, CSV columns, viewer events |
| `DECISIONS.md` | The decision log: each decision, why, and what would reverse it |
| `VERIFICATION_REPORT.md` | The reproduction of the simulated results and the check of `results/sim_summary.md` against the committed CSVs (written 23 Nov, against the outline) |
| `FRIDAY_RUNBOOK.md` | The steps for the session with the robot and the printed puzzle, with the outcome of each step so far |
| `ROBOT_CHECKLIST.md` | The short version of the robot session: what a person does, and what a pass looks like |
| `DEPLOY_ROBOT.md` | How to install the Reachy Mini Control app on the robot |
| `DEMO_CHECKLIST.md` | The checklist for a live demo |
| `ROBOT_NOTES.md` | What is known about this Reachy Mini and its SDK, with the file each fact comes from |
| `reference/jigsaw_proto.zip` | The first prototype (framed square pieces), kept for history |

Older planning notes, task specs and session notes were removed from the repository on 8 Dec 2026. Documents that cite them by name (for example `HANDOFF_S3` or `S8_verification.md`) can be read from the git history, for example `git show 6e4f5e1:docs/jigsaw/handoff/HANDOFF_S3.md`.
