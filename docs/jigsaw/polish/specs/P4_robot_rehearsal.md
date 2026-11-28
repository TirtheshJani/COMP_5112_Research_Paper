# P4 spec: Friday with the robot, the gate, and the rehearsal

Covers audit finding A13 and everything that only the robot can settle. Documents and one session with TJ; almost no code. Needs P0 to P3 merged.

## Why

The existing Friday runbook is sound and stays the backbone: it clears the UNVERIFIED marks and produces the physical results for the paper. This adds what the polish work introduced, in an order that protects the paper first and the nice-to-haves second.

## Requirements

- **R1 Paper before polish.** `FRIDAY_RUNBOOK.md` steps 1 to 7 run first and unchanged, except that every `scripts/run_demo.py --source robot ...` line gains a note that `jigsaw-demo --mode robot --host <IP>` is the same loop with the new viewer. If time runs out, the physical capture (step 7) has been done.
- **R2 Checks the polish needs**, added as step 6b, 15 minutes:
  - the launcher frees the app slot by itself (L2), and what the robot does when the app stops (does the head stay up?);
  - the 3D head nods when the robot nods, in the same direction, which settles the UNVERIFIED mark on `headToScene`;
  - `get_current_head_pose` on a second thread does not disturb gestures or audio;
  - the on-screen buttons work while the robot speaks.
- **R3 The on-robot gate**, step 8b, 30 minutes, after the capture: deploy with `DEPLOY_ROBOT.md`, run `bench_reader.py` on the robot, start the app from Reachy Mini Control, present five pieces.

| Result on the CM4 | Decision |
|---|---|
| 1.5 reads per second or more, and 5 of 5 pieces announced correctly | Reachy Mini Control is the main way to start the demo |
| 0.8 to 1.5, or correct but visibly slow | Laptop launcher is the main way; the app is shown once as "it also runs on the robot" if TJ wants |
| below 0.8, an install failure, or any wrong announcement | Laptop launcher only; the app is removed from the robot; a wrong announcement is a finding (CLAUDE.md rule 5) |

  The numbers and the decision go into `docs/jigsaw/handoff/DECISIONS.md`.
- **R4 Demo checklist v2** replaces `DEMO_CHECKLIST.md`. Same five pieces. The start is one action. Fallbacks become a ladder, each one a single action: (1) the chosen main path, (2) the other starter, (3) `Start Jigsaw Demo.cmd --mode sim`, which needs nothing but the laptop, (4) the recorded clip.
- **R5 Two recordings** are made and copied to the laptop: 60 s of the robot demo (already step 8), and 60 s of the simulation screen with sound, so there is a clip for each story.
- **R6 UNVERIFIED sweep.** After the session, `grep -rn UNVERIFIED jigsaw scripts viewer-ui/src apps` is run and every remaining mark is listed in the handoff with the reason it remains. Marks the session cleared are removed in the same commit as the evidence.
- **R7 Freeze.** After the rehearsal passes, tag the commit `demo-2026-11-30`. The checklist says: update nothing after this tag.

## Review focus

1. The room's Wi-Fi differs from home: the checklist's evening-before step proves `jigsaw-demo --mode auto --host <IP>` on the room network or a travel router.
2. Laptop audio is muted or goes to the projector's HDMI: the simulation's sound check is a checklist line.
3. The browser blocks sound until a click: the checklist says click the page once.
4. The robot app and the laptop launcher are both started: the second one reports the busy app slot; the checklist says which one to close.
5. Someone presses a key in the browser during the talk: keys W, A, N, R only, none of them destructive except R, which the checklist mentions.

## Out of scope

New features. Anything in the paper text. The 720p K correction measurement (still listed as not covered).

## Done when

The runbook outcomes are filled in, the gate decision is logged, checklist v2 has been walked through once with every line ticked or annotated, both clips exist, and the tag is pushed.
