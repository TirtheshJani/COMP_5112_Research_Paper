import json
import numpy as np
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

D = json.load(open('data.json'))
SEEN = np.array(D['seen'], np.uint8)
WY, WX = D['win']
W = np.array(D['w'], np.uint8)
FY, FX = D['flip']

INK = RGBColor(0x1E, 0x1A, 0x3C)      # night indigo
LAV = RGBColor(0xB9, 0xA7, 0xD9)
PEACH = RGBColor(0xF2, 0xA8, 0x7E)
BLUE = RGBColor(0x2E, 0x6F, 0xD8)
GREEN = RGBColor(0x2F, 0x9E, 0x5B)
RED = RGBColor(0xD6, 0x3C, 0x42)
GRAY = RGBColor(0x6B, 0x68, 0x80)
LINE = RGBColor(0xB0, 0xAE, 0xBC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CELL_ON = RGBColor(0x14, 0x12, 0x28)
HEAD, BODY = 'Cambria', 'Calibri'

def new_prs():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    return prs


def name(sh, n):
    sh.name = n
    return sh


def text(slide, x, y, w, h, runs, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, nm='Text', italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(runs, str):
        runs = [[(runs, {})]]
    for pi, para in enumerate(runs):
        p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
        p.alignment = align
        if pi:
            p.space_before = Pt(6)
        for t, o in para:
            r = p.add_run()
            r.text = t
            f = r.font
            f.size = Pt(o.get('size', size))
            f.bold = o.get('bold', bold)
            f.italic = o.get('italic', italic)
            f.name = o.get('font', font)
            f.color.rgb = o.get('color', color)
    return name(tb, nm)


def rect(shapes, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE, nm='Rect'):
    s = shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(lw)
    s.shadow.inherit = False
    return name(s, nm)


def grid(slide, x, y, cell, bits, nm, flip=None):
    g = slide.shapes.add_group_shape()
    for i in range(bits.shape[0]):
        for j in range(bits.shape[1]):
            rect(g.shapes, x + j * cell, y + i * cell, cell, cell,
                 fill=CELL_ON if bits[i, j] else WHITE, line=LINE, lw=0.5, nm=f'{nm} cell {i},{j}')
    return name(g, nm)


def title(slide, t):
    text(slide, 0.6, 0.38, 12.1, 0.75, t, size=32, font=HEAD, bold=True, nm='Title')


def step_badge(slide, x, y, n, nm):
    c = rect(slide.shapes, x, y, 0.36, 0.36, fill=BLUE, shape=MSO_SHAPE.OVAL, nm=nm)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(n)
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(14), True, BODY, WHITE
    return c


def caption(slide, x, y, w, n, head, body, nm):
    b = step_badge(slide, x, y, n, nm + ' badge')
    t = text(slide, x + 0.48, y - 0.02, w - 0.48, 1.0,
             [[(head, {'bold': True, 'size': 15})], [(body, {'size': 14, 'color': GRAY})]], nm=nm)
    return [b, t]


def robot(slide, x, y, nm='Reachy Mini'):
    g = slide.shapes.add_group_shape()
    sh = g.shapes
    for dx in (0.32, 1.08):   # antennas
        ln = sh.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x + dx), Inches(y + 0.32), Inches(x + dx + (-0.12 if dx < 1 else 0.12)), Inches(y))
        ln.line.color.rgb = INK
        ln.line.width = Pt(2)
        rect(sh, x + dx + (-0.12 if dx < 1 else 0.12) - 0.06, y - 0.06, 0.12, 0.12, fill=INK, shape=MSO_SHAPE.OVAL, nm='antenna tip')
    rect(sh, x, y + 0.3, 1.4, 0.95, fill=RGBColor(0xF4, 0xF3, 0xF8), line=INK, lw=1.5,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, nm='head')
    for ex in (0.22, 0.8):
        rect(sh, x + ex, y + 0.5, 0.38, 0.38, fill=INK, shape=MSO_SHAPE.OVAL, nm='eye')
        rect(sh, x + ex + 0.08, y + 0.57, 0.1, 0.1, fill=WHITE, shape=MSO_SHAPE.OVAL, nm='eye glint')
    rect(sh, x + 0.35, y + 1.25, 0.7, 0.28, fill=LAV, line=INK, lw=1.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE, nm='body')
    return name(g, nm)


def bubble(slide, x, y, w, h, msg, nm, color=INK):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = WHITE
    s.line.color.rgb = color
    s.line.width = Pt(1.75)
    s.shadow.inherit = False
    s.adjustments[0] = -0.62   # tail points left, to the robot
    s.adjustments[1] = 0.25
    tf = s.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.12)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = msg
    r.font.size, r.font.name, r.font.color.rgb, r.font.bold = Pt(15), BODY, color, True
    return name(s, nm)


def mark(slide, x, y, ok, nm):
    sh = MSO_SHAPE.OVAL
    c = rect(slide.shapes, x, y, 0.34, 0.34, fill=GREEN if ok else RED, shape=sh, nm=nm)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = '✓' if ok else '✗'
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(15), True, 'Arial', WHITE
    return c


# ---------------------------------------------------------------- animation XML
P_NS = 'http://schemas.openxmlformats.org/presentationml/2006/main'


def add_timing(slide, clicks, gap=450, dur=400):
    """clicks: list of stages; a stage is a list of shapes that fade in together.
    The first stage of a click starts on the click, later stages follow one after another."""
    cid = [2]

    def nid():
        cid[0] += 1
        return cid[0]

    out = []
    for stages in clicks:
        inner = []
        for si, stage in enumerate(stages):
            effs = []
            for k, shp in enumerate(stage):
                kind = ('clickEffect' if si == 0 else 'afterEffect') if k == 0 else 'withEffect'
                sp = shp.shape_id
                effs.append(f'''<p:par><p:cTn id="{nid()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{kind}"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{nid()}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl></p:cBhvr></p:animEffect>
</p:childTnLst></p:cTn></p:par>''')
            delay = 0 if si == 0 else si * gap
            inner.append(f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{"".join(effs)}</p:childTnLst></p:cTn></p:par>')
        out.append(f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>{"".join(inner)}</p:childTnLst></p:cTn></p:par>')
    animated = [s for c in clicks for st in c for s in st]
    bld = ''.join(f'<p:bldP spid="{s.shape_id}" grpId="0" animBg="1"/>' for s in animated
                  if s._element.tag == qn('p:sp'))
    xml = f'''<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{"".join(out)}</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
</p:childTnLst></p:cTn></p:par></p:tnLst>{"<p:bldLst>" + bld + "</p:bldLst>" if bld else ""}</p:timing>'''
    el = etree.fromstring(xml)
    sld = slide._element
    ext = sld.find(qn('p:extLst'))
    if ext is not None:
        ext.addprevious(el)
    else:
        sld.append(el)


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


