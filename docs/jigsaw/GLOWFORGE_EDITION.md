# Wooden copy on a Glowforge

This is the same 35-piece puzzle as the Letter print (7 rows by 5 columns, 36 mm pieces, 180 x 252 mm), cut from 3 mm plywood. The robot reads it exactly like the card copy, because the grid side is still a paper print and the cuts follow the same curves as `jigsaw/geometry.py`.

Files, made by `python scripts/make_glowforge.py`, in `print/glowforge/`:

| File | What it is |
|---|---|
| `cut_picture_side_up.svg` | The cut file, 190 x 262 mm canvas. Blue cuts out the blank (the puzzle's outer rectangle). Red is the 58 inner edges, seen from the picture side; edges that meet the border run 1 mm past it. |
| `sample_2x2.svg` | Four middle pieces with their own knobbed outline, about 96 mm square. A two-minute test of settings and fit. |
| `print_sheets.pdf` | Page 1 the picture with no cut lines, page 2 the back grid. Trim marks on both. |

## Material

Use 1/8 in (3 mm) plywood. Proofgrade Medium Plywood (basswood, birch or maple) is the easy choice: the Glowforge knows its settings and a 12 x 20 in sheet holds the puzzle with room left over. Plain 1/8 in Baltic birch or basswood from an art or hardware store also works, with a test cut first. Proofgrade Medium Draftboard (MDF, also 1/8 in) has the smoothest face for the prints but darker, smellier edges. 2 mm chipboard (book board) is a cheaper fallback that is still much stiffer than cardstock.

Do not cut PVC, vinyl, or anything that might contain them. That includes "waterproof" or vinyl sticker paper and laminated prints. PVC gives off chlorine gas that harms people and the machine. Avoid foam board and corrugated cardboard too. Check the library's material rules: many makerspaces only allow Proofgrade or their own approved stock.

For the prints, use matte paper sticker sheets: full-sheet Letter label paper made of paper, not vinyl. Glossy paper makes glare under the robot's camera. Plain paper with spray adhesive also works. Do not use wet white glue, because it stretches the paper and the cells stop being 3.6 mm.

## Steps

1. **Print.** Print page 1 and page 2 of `print_sheets.pdf` on separate sticker sheets, single-sided, at 100 % ("Actual size", no "Fit to page"). Measure the 50 mm ruler on each page. If it is not 50 mm, fix the printer setting and print again.
2. **Test cut.** On a scrap of the same plywood with sticker paper on both sides, cut `sample_2x2.svg`. The four pieces should drop out cleanly, the paper on the bottom should be cut through, and the pieces should fit together with a little play. If the bottom paper holds on, add power or a second pass and test again.
3. **Cut the blank.** Pin the sheet down so it cannot move. Open `cut_picture_side_up.svg` and place it on the sheet. Set the blue step to Cut and the red step to Ignore. Cut. Then **do not move the sheet or the design**: the hole the blank leaves is the jig that lines up the second cut. Take the blank out and pencil "TOP" on its edge at the end that was at the top of the design.
4. **Trim the prints.** Pencil an arrow on the backing of each print pointing to the top of the page. Trim the picture on its marks, which gives exactly 180 x 252 mm. Trim the grid on its marks, one cell in from the edge of the grid, which also gives 180 x 252 mm. A steel ruler and a sharp knife work best.
5. **Stick the prints, flush with the edges of the blank.** Peel any masking off the blank. Lay it down with TOP away from you and stick the grid, its top also away from you. Check the corner: with the grid upright, the top row from the top-left corner reads white, black, white, black, and the third row starts with four black cells. Turn the blank over sideways, like turning a page in a book, keep TOP away from you, and stick the picture upright. Press both down firmly, edges first.
6. **No masking tape.** Tape over the picture can tear the print when it comes off (the library tutorial below lost prints this way). One pass makes less soot than two. The grid side faces down while cutting, so it stays clean.
7. **Cut the pieces.** Put the blank back in its hole, picture side up, TOP at the top of the design. Set the focus by hand at the blank's lowest point, so a slight bow doesn't leave the edge pieces uncut. Set the blue step to Ignore and the red step to Cut, with the settings that worked in step 2. The prints cover the plywood's QR code, so pick the settings by hand if the app asks. Cut.
8. **Check with the robot.** Show it two or three pieces and compare its answers with page 3 of `print/reachy_debruijn_jigsaw.pdf` (the answer key).

## Two-visit route with spray adhesive (from the Barrie library tutorial)

A Barrie Public Library hub tutorial made photo puzzles on the same kind of Glowforge with chipboard, 3M Super 77 and a matte aerosol varnish. Its lessons: Aleene's Tacky Spray peeled, Super 77 held; speed 260 did not cut through, full power with two passes charred, and speed 200, power 100 (not Full Power), one pass worked on their chipboard; autofocus on a bowed board left the edge pieces uncut until focus was set by hand at the lowest point.

Spray glue needs time to dry, so the jig cannot stay in the machine between steps. Instead: on visit 1, cut two blanks (blue step only) from bare board. At home, glue the trimmed grid flush using a right-angle stop, glue the picture oversize and trim it flush, varnish the picture side only, and press overnight. On visit 2, cut the blue rectangle from a fresh sheet to make the jig, drop the mounted blank in, set the focus by hand, and cut the red step. Print both pages yourself at 100 %: photo counters resize to fit 8x10, which would move the grid off the cuts.

## How exact it needs to be

The cuts can sit up to 3 mm off the back grid and every piece still reads (HANDOFF_S5: 875 of 875 reads with up to 3 mm front/back misregistration and 0.5 mm cutting slop, at least 4 readable windows per piece). Trimming the prints and dropping the blank back into its hole is good to about 1 mm. The laser removes about 0.2 mm along each cut, which leaves the usual small play between laser-cut pieces.

The thing that does break the puzzle is the grid stuck upside down or turned the wrong way relative to the picture. That is what the corner check in step 5 is for.

## Checks run on these files

- `tests/test_laser.py`: the canvas is in millimetres with the blank at 180 x 252 mm; there is one red path per inner edge (58), and each path follows the geometry's curve to within 0.001 mm; the 20 border overcuts are 1 mm long and point outward; the cut lines split the blank into exactly 35 regions; the sample is four pieces.
- The SVG rendered in Chromium at 300 dpi measures 180.0 x 251.98 mm, and every red pixel is within 0.12 mm (about one pixel) of the geometry's edges, with full coverage.
- Page 2 of `print_sheets.pdf` rendered at 300 dpi matches the back grid in all 3,744 cells (0 mismatches). The trim marks sit on the grid line one cell in.
