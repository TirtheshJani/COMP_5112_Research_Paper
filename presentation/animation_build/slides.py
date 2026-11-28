"""Builds the Reachy Mini jigsaw animation deck.

python slides.py          -> Reachy_Mini_Jigsaw_Animation_Build.pptx (animated)
python slides.py steps    -> steps.pptx, one static slide per build step (for the PDF handout and QA)
"""
import sys

from lib import *  # noqa: F401,F403

NAMES = ['0°', '90°', '180°', '270°']
OK_C = RGBColor(0x8F, 0xD1, 0x9E)
PEND_C = RGBColor(0xF2, 0xC1, 0x4E)
PANEL = RGBColor(0x2D, 0x28, 0x55)


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def finish(slide, clicks, upto):
    """upto=None: add click animations. upto=n: keep clicks 1..n visible, delete the rest."""
    if upto is None:
        add_timing(slide, clicks)
        return
    for c in clicks[upto:]:
        for stage in c:
            for shp in stage:
                el = shp._element
                if el.getparent() is not None:
                    el.getparent().remove(el)


def arrow(shapes, x1, y1, x2, y2, color, w=2.0, nm='Arrow'):
    ln = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(w)
    lnel = ln.line._get_or_add_ln()
    tail = etree.SubElement(lnel, qn('a:tailEnd'))
    tail.set('type', 'triangle')
    tail.set('w', 'med')
    tail.set('len', 'med')
    return name(ln, nm)


# ---------------------------------------------------------------- slide 1
def slide_title(prs, upto=None):
    s = blank(prs)
    bg(s, INK)
    s.shapes.add_picture('board.png', Inches(8.35), Inches(0.75), Inches(4.3), Inches(6.02)).name = 'Puzzle front'
    s.shapes.add_picture('backgrid.png', Inches(6.55), Inches(1.55), Inches(2.6), Inches(4.0)).name = 'Puzzle back grid'
    text(s, 0.7, 1.5, 5.7, 0.4, 'COMP 5112  ·  WORK IN PROGRESS', size=14, color=LAV, bold=True, nm='Kicker')
    text(s, 0.7, 2.0, 5.7, 2.2, 'Locating jigsaw pieces with Reachy Mini', size=40, color=WHITE,
         font=HEAD, bold=True, nm='Title')
    text(s, 0.7, 4.35, 5.6, 1.3,
         'The back of each piece carries part of a strong-form orientable de Bruijn torus, so any complete '
         '5\u00a0x\u00a05 window gives the piece’s row, column and rotation. Expected behaviour shown; '
         'robot test scheduled for 27 Nov.',
         size=17, color=LAV, nm='Subtitle')
    text(s, 0.7, 6.3, 5.6, 0.4, 'Tirthesh Jani  ·  Lakehead University', size=14, color=WHITE, nm='Byline')
    s.notes_slide.notes_text_frame.text = 'Work in progress. The decoder, the camera reader and the simulated experiments are built and tested in software. The robot test is scheduled for 27 November, so the robot behaviour in these slides is expected behaviour, not a measured result. The front of each piece is part of a picture cut into 35 pieces. The back is a 72 by 52 patch of a strong-form orientable de Bruijn torus with 3.6 mm cells.'
    finish(s, [], upto)
    return 0


# ---------------------------------------------------------------- slide 2
def slide_read(prs, upto=None):
    s = blank(prs)
    bg(s, WHITE)
    title(s, 'Expected result: placing a piece from one window')

    # column 1: the held piece
    cap1 = caption(s, 0.6, 1.4, 3.4, 1, 'Read one 5\u00a0x\u00a05 window',
                   'Any complete window on the piece can be used.', 'Caption 1')
    C, PX, PY = 0.3, 0.6, 2.5
    grid(s, PX, PY, C, SEEN, 'Held piece (back)')
    text(s, PX, PY + 10 * C + 0.1, 3.5, 0.3, 'Back of piece R3 C2, held rotated by 90°', size=12,
         color=GRAY, nm='Piece label')
    win = rect(s.shapes, PX + WX * C - 0.03, PY + WY * C - 0.03, 5 * C + 0.06, 5 * C + 0.06, line=BLUE, lw=4,
               nm='Window outline')

    # column 2: four turns
    cap2 = caption(s, 4.35, 1.4, 4.4, 2, 'Check all four rotations',
                   'The rotation is unknown, so the window is looked up at 0, 90, 180 and 270 degrees.', 'Caption 2')
    cc, cands, labels, marks = 0.17, [], [], []
    for k in range(4):
        x, y = 4.4 + k * 1.12, 2.5
        cands.append(grid(s, x, y, cc, np.rot90(W, -k), f'Candidate turn {k}'))
        labels.append(text(s, x - 0.12, y + 5 * cc + 0.08, 1.09, 0.3, NAMES[k], size=11, color=GRAY,
                           align=PP_ALIGN.CENTER, nm=f'Candidate label {k}'))
        marks.append(mark(s, x + 5 * cc / 2 - 0.17, y + 5 * cc + 0.42, D['rot'][k] is not None, f'Result {k}'))
    hit = text(s, 4.4, 4.3, 4.3, 0.6,
               [[('One rotation matches: ', {'size': 14}),
                 ('back-grid row 24, column 34', {'size': 14, 'bold': True, 'color': GREEN})]],
               nm='Table hit')

    robot(s, 4.45, 5.1)
    text(s, 4.45, 6.72, 1.6, 0.3, 'Reachy Mini', size=12, color=GRAY, nm='Robot label')
    say = bubble(s, 6.15, 5.2, 2.55, 1.0, 'Row 3, column 2. Turn it a quarter turn to the left.', 'Reachy says')
    nod = text(s, 6.15, 6.3, 2.5, 0.3, 'Planned: speech and a nod', size=12, italic=True, color=GREEN, nm='Nod')

    # column 3: the board
    cap3 = caption(s, 9.25, 1.4, 3.5, 3, 'Map to the front',
                   'The back is mirrored, so this position is row 3, column 2 on the picture side.', 'Caption 3')
    BX, BY, BH = 9.45, 2.5, 4.25
    BW = BH * 5 / 7
    board = s.shapes.add_picture('board.png', Inches(BX), Inches(BY), Inches(BW), Inches(BH))
    board.name = 'Puzzle front'
    lines = s.shapes.add_group_shape()
    for c in range(1, 5):
        ln = lines.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(BX + c * BW / 5), Inches(BY),
                                        Inches(BX + c * BW / 5), Inches(BY + BH))
        ln.line.color.rgb, ln.line.width = WHITE, Pt(0.75)
    for r in range(1, 7):
        ln = lines.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(BX), Inches(BY + r * BH / 7),
                                        Inches(BX + BW), Inches(BY + r * BH / 7))
        ln.line.color.rgb, ln.line.width = WHITE, Pt(0.75)
    lines.name = 'Board lines'
    slot = rect(s.shapes, BX + BW / 5, BY + 2 * BH / 7, BW / 5, BH / 7, fill=PEACH, line=WHITE, lw=2.5,
                nm='Slot R3 C2')
    st = text(s, BX + BW / 5, BY + 2 * BH / 7, BW / 5, BH / 7, 'R3 C2', size=12, bold=True,
              align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, nm='Slot label')

    clicks = [
        [[win] + cap1],
        [cap2] + [st_ for k in range(4) for st_ in ([cands[k], labels[k]], [marks[k]])] + [[hit]],
        [cap3 + [board, lines], [slot, st]],
        [[say, nod]],
    ]
    s.notes_slide.notes_text_frame.text = 'Click 1: one complete 5 x 5 window is read from the back of the piece. The cells shown are the real cells of piece R3 C2, rotated by 90 degrees. Click 2: the rotation is unknown, so the window is looked up at all four rotations. Only one rotation is in the table, at back-grid row 24, column 34. In a strong-form pattern at most one rotation can match. Click 3: the back is a mirror image of the front, so this position corresponds to row 3, column 2 on the picture side. In the full decoder every complete window on the piece is decoded and all of them must agree. Click 4: the planned output is a spoken sentence and a nod. The decoder in the repository returns Read(row=2, col=1, turn=1) for this piece (zero-based). The turn wording has not been checked on real pieces yet.'
    finish(s, clicks, upto)
    return len(clicks)


# ---------------------------------------------------------------- slide 3
def slide_misread(prs, upto=None):
    s = blank(prs)
    bg(s, WHITE)
    title(s, 'Expected result: a single misread cell is rejected')

    cap1 = caption(s, 0.6, 1.4, 3.4, 1, 'One cell misread',
                   'For example, glare changes one cell of the window.', 'Caption 1')
    LC, LX, LY = 0.56, 0.6, 2.5
    grid(s, LX, LY, LC, W, 'Read block')
    text(s, LX, LY + 5 * LC + 0.1, 3.0, 0.3, 'Same window as the previous slide', size=12, color=GRAY,
         nm='Block label')
    flip = rect(s.shapes, LX + FX * LC, LY + FY * LC, LC, LC, fill=WHITE if W[FY, FX] else CELL_ON, line=RED,
                lw=4, nm='Misread cell')

    cap2 = caption(s, 4.35, 1.4, 4.4, 2, 'No rotation matches',
                   'Rotated windows differ in at least two cells, so one error gives no valid match.', 'Caption 2')
    W2 = W.copy()
    W2[FY, FX] ^= 1
    cc, cands, labels, marks = 0.17, [], [], []
    for k in range(4):
        x, y = 4.4 + k * 1.12, 2.5
        cands.append(grid(s, x, y, cc, np.rot90(W2, -k), f'Candidate turn {k}'))
        labels.append(text(s, x - 0.12, y + 5 * cc + 0.08, 1.09, 0.3, NAMES[k], size=11, color=GRAY,
                           align=PP_ALIGN.CENTER, nm=f'Candidate label {k}'))
        marks.append(mark(s, x + 5 * cc / 2 - 0.17, y + 5 * cc + 0.42, False, f'Result {k}'))
    ask = text(s, 4.4, 4.3, 4.3, 0.6,
               [[('If no other window can be read, Reachy ', {'size': 14}),
                 ('asks for another view', {'size': 14, 'bold': True, 'color': RED}),
                 ('.', {'size': 14})]],
               nm='Ask again')
    robot(s, 4.45, 5.1)
    text(s, 4.45, 6.72, 1.6, 0.3, 'Reachy Mini', size=12, color=GRAY, nm='Robot label')
    say = bubble(s, 6.15, 5.2, 2.55, 1.0, 'I cannot read that one. Show me again.', 'Reachy says',
                 color=RED)
    shake = text(s, 6.15, 6.3, 2.5, 0.3, 'Planned: speech and a head shake', size=12, italic=True, color=RED, nm='Shake')

    cap3 = caption(s, 9.25, 1.4, 3.5, 3, 'Simulation results',
                   'Rendered images only. Not yet measured on the robot.', 'Caption 3')
    stat_a = text(s, 9.73, 2.5, 3.0, 1.8,
                  [[('0 of 21,600', {'size': 40, 'bold': True, 'font': HEAD, 'color': BLUE})],
                   [('wrong reads on simulated photos of the printed puzzle, for each decoder', {'size': 14, 'color': GRAY})]],
                  nm='Stat windows')
    stat_b = text(s, 9.73, 4.55, 3.0, 1.8,
                  [[('0 of 300', {'size': 40, 'bold': True, 'font': HEAD, 'color': GREEN})],
                   [('wrong reads with one forced misread (3\u00a0x\u00a03 test pattern). The orientation-only control gave 67 of 300.', {'size': 14, 'color': GRAY})]],
                  nm='Stat misreads')

    clicks = [
        [[flip] + cap1],
        [cap2] + [st_ for k in range(4) for st_ in ([cands[k], labels[k]], [marks[k]])],
        [[ask], [say, shake]],
        [cap3 + [stat_a], [stat_b]],
    ]
    s.notes_slide.notes_text_frame.text = 'Click 1: one cell of the same window is misread, for example because of glare. Click 2: none of the four rotations is in the table. Any two rotated windows in a strong-form pattern differ in at least two cells, so a single error cannot turn one valid window into another, and the window is rejected. Click 3: other windows on the piece can still give the answer. If none can be read, the planned behaviour is a head shake and a request to show the piece again. Click 4: simulation results so far. On rendered photos of the printed puzzle (perspective, tilt, blur and noise), 0 of 21,600 reads were wrong for each decoder. That sweep does not separate the strong form from the orientation-only control, because both gave 0 wrong reads. The difference shows in the 3 x 3 test with one forced misread: 0 of 300 wrong reads for the strong form and 67 of 300 for the control. None of this has been measured on the robot yet.'
    finish(s, clicks, upto)
    return len(clicks)


# ---------------------------------------------------------------- slide 4
def slide_pipeline(prs, upto=None):
    s = blank(prs)
    bg(s, INK)
    text(s, 0.6, 0.38, 12.1, 0.75, 'Pipeline and current status', size=32, font=HEAD, bold=True,
         color=WHITE, nm='Title')
    steps = [
        ('Camera frame', 'Robot camera frames are sent to the laptop.', 'Robot test pending', PEND_C),
        ('Read the cells', 'Find the grid on the reading mat and read each complete cell.', 'Tested in simulation', OK_C),
        ('Window lookup', 'Each complete 5\u00a0x\u00a05 window is checked at four rotations.', 'Tested in simulation', OK_C),
        ('Accept or reject', 'All windows must agree, on 3 frames in a row.', 'Tested in software', OK_C),
    ]
    BW, BH, Y, GAP = 2.1, 2.75, 1.85, 0.42
    boxes = []
    for i, (h, b, st_txt, st_col) in enumerate(steps):
        x = 0.6 + i * (BW + GAP)
        box = rect(s.shapes, x, Y, BW, BH, fill=PANEL, shape=MSO_SHAPE.ROUNDED_RECTANGLE, nm=f'Stage {i + 1} box')
        box.adjustments[0] = 0.08
        badge = step_badge(s, x + 0.2, Y + 0.22, i + 1, f'Stage {i + 1} badge')
        t = text(s, x + 0.2, Y + 0.72, BW - 0.4, BH - 0.85,
                 [[(h, {'bold': True, 'size': 18, 'color': WHITE})], [(b, {'size': 15, 'color': LAV})],
                  [(st_txt, {'size': 13, 'bold': True, 'color': st_col})]],
                 nm=f'Stage {i + 1} text')
        group = [box, badge, t]
        if i:
            group.insert(0, arrow(s.shapes, x - GAP + 0.06, Y + BH / 2, x - 0.06, Y + BH / 2, LAV,
                                  nm=f'Arrow {i}'))
        boxes.append(group)

    outs = [('Speech', 'not yet run'), ('Nod or shake', 'robot test pending'), ('3D viewer', 'tested with replays')]
    OX, OH = 0.6 + 4 * (BW + GAP) + 0.12, 0.8
    OW = 12.73 - OX
    src_x, src_y = 0.6 + 3 * (BW + GAP) + BW, Y + BH / 2
    out_groups = []
    for i, (h, b) in enumerate(outs):
        oy = Y + i * (OH + (BH - 3 * OH) / 2)
        pill = rect(s.shapes, OX, oy, OW, OH, fill=PEACH, shape=MSO_SHAPE.ROUNDED_RECTANGLE, nm=f'Output {h}')
        pill.adjustments[0] = 0.5
        tf = pill.text_frame
        tf.margin_left = Inches(0.3)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r1 = p.add_run()
        r1.text = h
        r1.font.size, r1.font.bold, r1.font.name, r1.font.color.rgb = Pt(15), True, BODY, INK
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r2 = p.add_run()
        r2.text = b
        r2.font.size, r2.font.name, r2.font.color.rgb = Pt(12), BODY, INK
        a = arrow(s.shapes, src_x + 0.06, src_y, OX - 0.06, oy + OH / 2, LAV, w=1.5, nm=f'Arrow to {h}')
        out_groups.append([a, pill])

    foot = text(s, 0.6, 5.35, 12.1, 1.4,
                [[('Next: robot test on 27 Nov. ', {'size': 20, 'bold': True, 'color': WHITE, 'font': HEAD}),
                  ('All 35 printed pieces at 8 angles (280 presentations), read with the same decoder as the '
                   'simulation, to check whether the simulation results hold on the robot.', {'size': 17, 'color': LAV})]],
                nm='One decoder')
    clicks = [[boxes[0]], [boxes[1]], [boxes[2]], [boxes[3]], out_groups, [[foot]]]
    s.notes_slide.notes_text_frame.text = 'Status of each stage. The decoder and the camera reader are built and tested in simulation. The robot interface code is written but has not been run against the robot. The speech code is written, but the text-to-speech voice has not been installed or run. The 3D viewer is built and tested with replayed events. The next step is the physical test on 27 November: 35 printed pieces at 8 angles each, 280 presentations, read with the same decoder used in the simulation.'
    finish(s, clicks, upto)
    return len(clicks)


SLIDES = [slide_title, slide_read, slide_misread, slide_pipeline]

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'steps':
        prs = new_prs()
        for f in SLIDES:
            n = f(new_prs())               # count clicks
            for k in range(n + 1):
                f(prs, upto=k)
        prs.save('steps.pptx')
    else:
        prs = new_prs()
        for f in SLIDES:
            f(prs)
        prs.save('Reachy_Mini_Jigsaw_Animation_Build.pptx')
    print('ok')
