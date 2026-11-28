# Animation build: how Reachy Mini places a puzzle piece

COMP 5112 animation build assignment. Four slides, 14 click steps. Work in progress: slides 2 and 3 show expected
behaviour, slide 3 quotes the simulation results (results/sim_summary.md), and slide 4 gives the status of each stage.
The robot test is planned for 27 Nov 2026; update the slides after it.

- Browser link (Google Slides, plays the animations): https://docs.google.com/presentation/d/1SWsnlEtfxE0SnBwYG8EATNY4192DK-FbDQyugnFA6g8/present
- Downloadable file: `Reachy_Mini_Jigsaw_Animation_Build.pptx` (editable, animations on click)
- `Reachy_Mini_Jigsaw_Animation_Build_steps.pdf`: one page per build step, for a quick look without PowerPoint

The cells on slides 2 and 3 are the real back cells of piece R3 C2 from `data/patterns/strong_u5_256.npz`.
`jigsaw.decode.decode_grid` returns `Read(row=2, col=1, turn=1)` for that piece held a quarter turn off, and the
5 x 5 block with one flipped cell gives `Reject('no_match')`.

Rebuild (needs numpy, Pillow, python-pptx, lxml):

    python data.py      # picks the piece and the block, writes data.json (edit the pattern path at the top)
    python assets.py    # board.png and backgrid.png
    python slides.py    # the animated deck
    python slides.py steps   # steps.pptx, one static slide per build step
