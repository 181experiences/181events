#!/usr/bin/env python3
"""The building's logo, from the brand folder's Illustrator file to a web file.

The 181 Fremont Residences logo (the tower with "181 FREMONT RESIDENCES") is
kept by the building as Illustrator files. A browser and a printer want SVG.
This reads the drawing out of the file and writes the same shapes, point for
point: nothing is redrawn, resized or recolored beyond the one fill named
below, as the style guide asks (do not change element size or positioning,
letterforms, or proportions).

  python make_logo.py "<folder>/181_RESI_100K_V01.ai" img/logo-181.svg "#000000"
  python make_logo.py "<folder>/181_RESI_WO_REV_V01.ai" img/logo-181-white.svg "#ffffff"

The folder is the building's own: On-Site Documents - 181 Fremont, Letterhead
& Logo, Brand Assets & Guidelines, Logo, 181 F logo. Needs pypdf (an
Illustrator file is a PDF inside). Run once; the SVGs are kept in img/.
"""
import sys

from pypdf import PdfReader


def convert(src, dst, fill):
    page = PdfReader(src).pages[0]
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    ops = page.get_contents().get_data().decode("latin-1").split()
    ctm, stack = (1, 0, 0, 1, 0, 0), []
    args, cur, paths = [], [], []
    point = (0.0, 0.0)

    def at(x, y):
        a, b, c, d, e, f = ctm
        px, py = a * x + c * y + e, b * x + d * y + f
        return f"{px:.3f}".rstrip("0").rstrip("."), f"{h - py:.3f}".rstrip("0").rstrip(".")   # the page counts up, the screen counts down

    for tok in ops:
        try:
            args.append(float(tok))
            continue
        except ValueError:
            pass
        if tok == "q":
            stack.append(ctm)
        elif tok == "Q":
            ctm = stack.pop()
        elif tok == "cm":
            a, b, c, d, e, f = args[-6:]
            A, B, C, D, E, F = ctm
            ctm = (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + F)
        elif tok == "m":
            point = tuple(args[-2:]); cur.append("M%s %s" % at(*point))
        elif tok == "l":
            point = tuple(args[-2:]); cur.append("L%s %s" % at(*point))
        elif tok == "c":
            x1, y1, x2, y2, x3, y3 = args[-6:]
            cur.append("C%s %s %s %s %s %s" % (at(x1, y1) + at(x2, y2) + at(x3, y3))); point = (x3, y3)
        elif tok == "v":
            x2, y2, x3, y3 = args[-4:]
            cur.append("C%s %s %s %s %s %s" % (at(*point) + at(x2, y2) + at(x3, y3))); point = (x3, y3)
        elif tok == "y":
            x1, y1, x3, y3 = args[-4:]
            cur.append("C%s %s %s %s %s %s" % (at(x1, y1) + at(x3, y3) + at(x3, y3))); point = (x3, y3)
        elif tok == "h":
            cur.append("Z")
        elif tok == "re":
            x, y, rw, rh = args[-4:]
            cur.append("M%s %s" % at(x, y) + "L%s %s" % at(x + rw, y) + "L%s %s" % at(x + rw, y + rh) + "L%s %s" % at(x, y + rh) + "Z")
        elif tok in ("f", "F", "f*"):
            paths.append(("evenodd" if tok == "f*" else "nonzero", "".join(cur))); cur = []
        elif tok == "n":
            cur = []                                   # a clipping outline, not ink
        elif tok in ("S", "s", "B", "b", "B*", "b*"):
            raise SystemExit(f"this file strokes a line ({tok}); the logo files only fill, so look at it by eye first")
        args = []
    body = "".join(f'<path fill-rule="{rule}" d="{d}"/>' for rule, d in paths if d)
    with open(dst, "w", encoding="utf-8", newline="\n") as out:
        out.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" role="img" aria-label="181 Fremont Residences">'
                  f'<g fill="{fill}">{body}</g></svg>\n')
    print(dst, f"{w:g} x {h:g}", len(paths), "shapes")


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2], sys.argv[3])
