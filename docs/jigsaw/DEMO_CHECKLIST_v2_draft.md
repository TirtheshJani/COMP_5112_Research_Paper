# Demo checklist v2, 1 Dec (DRAFT, prepared 29 Nov without the robot)

This draft replaces `DEMO_CHECKLIST.md` once the Phase 4 gate has run (`docs/jigsaw/polish/ROBOT_CHECKLIST.md` step 15). Fill the four placeholders from the gate, walk it once with the robot, tick or annotate every line, then rename it over `DEMO_CHECKLIST.md`.

- `<main>`: the gate's main path. Expected (CM4 read 1.5 to 1.6 per second on 28 Nov): **Reachy Mini Control: Applications, Reachy Jigsaw, Start.** If the gate chose D1c or the laptop: **double-click `Start Jigsaw Demo.cmd`**.
- `<other>`: the starter that is not `<main>`.
- `<robot clip>`, `<sim clip>`: the two file names in `results/clips/` and on the USB stick.
- `<IP>`: the robot's address on the room's network (10.0.0.100 at home). `<dist>`: the distance in `results/probes/focus_check.md`.

Commands run from the repo root in Git Bash after `unset SSL_CERT_FILE`.

## The evening before

- [ ] Charge the robot.
- [ ] Join the laptop and the robot to the room's network or the travel router. Write down `<IP>`.
- [ ] On that network: `uv run jigsaw-demo --host <IP>` once. See the first line `robot found at <IP>` and the LIVE ROBOT badge. Ctrl+C.
- [ ] Update nothing after the tag `demo-2026-12-01`: no `git pull`, no `uv sync`, no robot, SDK or Windows updates.
- [ ] Play `<robot clip>` and `<sim clip>` once with sound, through the speakers the room will use.
- [ ] `Start Jigsaw Demo.cmd --mode sim`, click the page once, and confirm the sentence is heard from where the audience will sit. Check that Windows sends sound to the right output (not the projector's HDMI if it has no speakers).
- [ ] Pack the five pieces below, the spare (row 3, column 3), the green card, the USB stick with both clips.

## Thirty minutes before

1. Robot on; wait until `curl -s -m 5 http://<IP>:8000/api/daemon/status` answers.
2. `<main>`. (No dashboard step: both starters free the app slot.)
3. The projector shows the page (in Reachy Mini Control, or `http://127.0.0.1:8765` from the launcher). Click the page once so the browser plays sound.
4. Hold the spare piece at `<dist>` over the green card: sentence, nod, green outline.
5. Press "Reset board" (or R) so the talk starts with an empty board.

Do not run both starters at once. If the second one reports the app slot busy, close the one that is not `<main>`.

## During: five pieces, in this order

Hold each piece at `<dist>`, grid to the robot, picture toward you. Take it away between pieces so the card is empty.

| # | Piece | Picture as you see it | Expected |
|---|---|---|---|
| 1 | Row 1, column 1 | upright | "Row 1, column 1. It is the right way up." and a nod |
| 2 | Row 2, column 3 | turned a quarter turn clockwise | "Row 2, column 3. Turn it a quarter turn to the left." |
| 3 | Row 4, column 5 | upside down | "Row 4, column 5. Turn it upside down." |
| 4 | Row 6, column 2 | upright, thumb flat across the middle of the grid | after about 15 unread frames, a shake and "Move your fingers to the edge of the piece." or "I cannot read that one. Show me again." Lift the thumb: "Row 6, column 2. It is the right way up." |
| 5 | Row 7, column 4 | turned a quarter turn counter-clockwise | "Row 7, column 4. Turn it a quarter turn to the right." |

Keys in the page: W ("where does this go"), A ("again"), N ("next piece"), R (reset: clears the board). Only R changes anything; avoid it during the five pieces.

A correct read with the thumb on is not a failure. A wrong row, column or turn is a finding: note the piece and turn, change nothing during the demo, report it afterwards (CLAUDE.md rule 5).

## If something fails: in this order, one action each

1. `<other>`.
2. `Start Jigsaw Demo.cmd --mode sim` and say "this is the simulation of the same reader"; the badge says SIMULATION. It needs nothing but the laptop.
3. Play `<robot clip>`.
4. Play `<sim clip>`.

If only the sound fails: the sentence is on the page in large type; read it aloud.

## After

1. Wait for the last nod or shake to finish (every gesture ends at neutral), then stop: in Reachy Mini Control, Stop (if `<main>` was the app), or Ctrl+C in the launcher's window.
2. If the launcher printed `stopped (Ctrl+C); head pose ...` with a pose that is not level, run `uv run python scripts/probes/p4_nod.py --host <IP> --move`: one nod and one shake, each ending at neutral.
3. Power the robot off. Never call `goto_sleep()` (CLAUDE.md rule 7).
