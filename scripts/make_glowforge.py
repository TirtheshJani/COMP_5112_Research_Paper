"""Files for a wooden, laser-cut copy of the 35-piece puzzle.

Usage: python scripts/make_glowforge.py [picture.png] [out_dir]

Writes into out_dir (default print/glowforge/):
  cut_picture_side_up.svg  blue = cut out the blank, red = the inner edges; cut with the picture side up
  sample_2x2.svg           four middle pieces, to test the settings and the fit on scrap first
  print_sheets.pdf         page 1 the picture without cut lines, page 2 the back grid, trim marks on both;
                           print each page single-sided at 100 %
How to make the puzzle: docs/jigsaw/GLOWFORGE_EDITION.md
"""
import sys
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from jigsaw import geometry as geo
from jigsaw import laser
from jigsaw import printing as pr
from jigsaw import types as T
from jigsaw.patch import back_grid

MARK = 3.0      # trim mark length, mm


def trim_marks(c, left, top, gap):
    """Corner marks on the lines x = left, left + W and y = top, top + H, starting gap mm outside the print."""
    c.setStrokeGray(0)
    c.setLineWidth(0.4)
    for x in (left, left + geo.W):
        for y, s in ((top, -1), (top + geo.H, 1)):
            c.line(x * mm, pr.Y(y + s * gap), x * mm, pr.Y(y + s * (gap + MARK)))
    for y in (top, top + geo.H):
        for x, s in ((left, -1), (left + geo.W, 1)):
            c.line((x + s * gap) * mm, pr.Y(y), (x + s * (gap + MARK)) * mm, pr.Y(y))


def label(c, text):
    c.setFillGray(0)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString((pr.X0 + 8) * mm, pr.Y(6.2), text)


def print_sheets(picture_path, out_path):
    picture = Image.open(picture_path).convert("RGB")
    c = canvas.Canvas(str(out_path), pagesize=letter, invariant=1)
    c.setTitle("Reachy de Bruijn jigsaw: print sheets for the wooden copy")
    b = pr.BLEED
    c.drawImage(ImageReader(picture), (pr.X0 - b) * mm, pr.Y(pr.Y0 - b, geo.H + 2 * b),
                (geo.W + 2 * b) * mm, (geo.H + 2 * b) * mm)
    trim_marks(c, pr.X0, pr.Y0, b + 1)
    label(c, "FRONT, picture side. Trim on the marks so the picture is exactly 180 x 252 mm.")
    pr.ruler(c, pr.X0 + 20, pr.PH - 4.8, label="50 mm: check the print scale")
    c.showPage()
    edge = T.MARGIN_CELLS * T.CELL_MM
    pr.draw_grid(c, back_grid(), pr.XB - edge, pr.Y0 - edge, T.CELL_MM)
    trim_marks(c, pr.XB, pr.Y0, edge + 1)
    label(c, "BACK, grid side. Trim on the marks, one cell in from the edge of the grid: exactly 180 x 252 mm.")
    pr.ruler(c, pr.XB + 20, pr.PH - 4.8, label="50 mm: check the print scale (one cell = 3.6 mm)")
    c.showPage()
    c.save()


def main(picture_path, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "cut_picture_side_up.svg").write_text(laser.cut_svg(), encoding="utf-8")
    (out_dir / "sample_2x2.svg").write_text(laser.sample_svg(), encoding="utf-8")
    print_sheets(picture_path, out_dir / "print_sheets.pdf")
    print("wrote", *sorted(p.name for p in out_dir.iterdir()))


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else root / "print" / "picture_portrait.png",
         Path(sys.argv[2]) if len(sys.argv) > 2 else root / "print" / "glowforge")
