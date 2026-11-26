"""Helpers for editing the HUST/Quicksand slide decks without breaking their design.

Every function works on python-pptx objects and keeps the formatting of the shape it edits:
text is rebuilt from the shape's own paragraphs/runs, never from new defaults.

    from pptx_helpers import *
    prs = Presentation("deck.pptx")
    fill(shape_by_id(slide, 16), [("h", "Mô hình số đo:"), ("b", "y[n] = x[n] + v[n]")])
"""
import copy
import re
from pathlib import Path

from lxml import etree
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.oxml.ns import qn

# ---- design tokens (EMU: 914400 per inch; slide is 12192000 x 6858000) ----
FONT = "Quicksand"
RED, NAVY, ORANGE = "C00000", "031739", "ED7D31"
MARGIN_LEFT = 411480          # 0.45 in, left edge of text blocks
COLUMN_GAP = 274320           # 0.30 in between two columns
CONTENT_TOP = 868680          # first text block, below the red header band
CONTENT_BOTTOM = 6200000      # keep clear of the footer line at ~6.49 M
ICON_SIZE = 914400            # 1 in square
ICON_GAP = 137160             # 0.15 in between an icon and the box under it
SUB, SUP = "-25000", "30000"  # baseline values for subscript / superscript runs
SVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"


def shape_by_id(slide, shape_id):
    for sh in slide.shapes:
        if sh.shape_id == shape_id:
            return sh
    raise KeyError(shape_id)


# ---- text -------------------------------------------------------------
def _add_runs(p, rpr_tpl, markup):
    """Append runs for `markup`; _{x} is subscript, ^{x} is superscript."""
    end = p.find(qn("a:endParaRPr"))
    for tok in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", markup):
        if not tok:
            continue
        base = None
        if tok.startswith("_{"):
            tok, base = tok[2:-1], SUB
        elif tok.startswith("^{"):
            tok, base = tok[2:-1], SUP
        r = etree.SubElement(p, qn("a:r"))
        rpr = copy.deepcopy(rpr_tpl)
        rpr.attrib.pop("baseline", None)
        if base:
            rpr.set("baseline", base)
        r.append(rpr)
        etree.SubElement(r, qn("a:t")).text = tok
        if end is not None:
            end.addprevious(r)


def _first_rpr(p):
    return copy.deepcopy(p.find(qn("a:r")).find(qn("a:rPr")))


def _clear_runs(p):
    for child in list(p):
        if child.tag in (qn("a:r"), qn("a:br"), qn("a:fld")):
            p.remove(child)


def set_text(txbody, markup):
    """Replace the text of a one-paragraph body (title, caption, label, table cell)."""
    ps = txbody.findall(qn("a:p"))
    rpr = _first_rpr(ps[0])
    for extra in ps[1:]:
        txbody.remove(extra)
    _clear_runs(ps[0])
    _add_runs(ps[0], rpr, markup)


def text(shape, markup):
    set_text(shape.text_frame._txBody, markup)


def fill(shape, items):
    """Rebuild a text block. items = [("h"|"b", markup)]: "h" is a red bold header line,
    "b" a dash bullet. Each new paragraph is a copy of the shape's own header/bullet paragraph."""
    tb = shape.text_frame._txBody
    ps = tb.findall(qn("a:p"))
    tpl = {}
    for p in ps:
        ppr = p.find(qn("a:pPr"))
        kind = "b" if ppr is not None and ppr.find(qn("a:buChar")) is not None else "h"
        tpl.setdefault(kind, (copy.deepcopy(p), _first_rpr(p)))
    for p in ps:
        tb.remove(p)
    for kind, markup in items:
        p_tpl, rpr = tpl[kind]
        p = copy.deepcopy(p_tpl)
        _clear_runs(p)
        _add_runs(p, rpr, markup)
        tb.append(p)


# ---- tables -----------------------------------------------------------
def set_table(shape, rows, widths=None):
    """rows[0] is the header. Rows are cloned or dropped to match; widths (EMU) must sum to the old total."""
    tbl = shape._element.find(".//" + qn("a:tbl"))
    trs = tbl.findall(qn("a:tr"))
    while len(trs) < len(rows):
        trs[-1].addnext(copy.deepcopy(trs[-1]))
        trs = tbl.findall(qn("a:tr"))
    for extra in trs[len(rows):]:
        tbl.remove(extra)
    for tr, row in zip(tbl.findall(qn("a:tr")), rows):
        for tc, markup in zip(tr.findall(qn("a:tc")), row):
            set_text(tc.find(qn("a:txBody")), markup)
    if widths:
        for gc, w in zip(tbl.iter(qn("a:gridCol")), widths):
            gc.set("w", str(w))


# ---- slides -----------------------------------------------------------
def clone_slide(prs, src):
    """Copy a slide (shapes, pictures and their relationships) to the end of the deck."""
    dst = prs.slides.add_slide(src.slide_layout)
    for sh in list(dst.shapes):
        sh._element.getparent().remove(sh._element)
    for el in src.shapes._spTree:
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        el = copy.deepcopy(el)
        for node in el.iter():
            for attr in (qn("r:embed"), qn("r:link")):
                rid = node.get(attr)
                if rid:
                    rel = src.part.rels[rid]
                    node.set(attr, dst.part.relate_to(rel.target_part, rel.reltype))
        dst.shapes._spTree.append(el)
    return dst


def move_slide(prs, slide, index):
    lst = prs.slides._sldIdLst
    sld = next(i for i in lst if prs.part.related_part(i.rId) is slide.part)
    lst.remove(sld)
    lst.insert(index, sld)


def delete_slide(prs, slide):
    lst = prs.slides._sldIdLst
    sld = next(i for i in lst if prs.part.related_part(i.rId) is slide.part)
    lst.remove(sld)
    prs.part.drop_rel(sld.rId)


# ---- icons ------------------------------------------------------------
def add_icon(slide, png_path, svg_path, left, top, size=ICON_SIZE):
    """Insert an icon the way PowerPoint stores SVG icons: a PNG picture plus an svgBlip extension,
    so it stays sharp when scaled. Alt text is the icon name (e.g. 'chip.png')."""
    pic = slide.shapes.add_picture(str(png_path), left, top, size, size)
    pic._element.find(".//" + qn("p:cNvPr")).set("descr", Path(png_path).name)
    pkg = slide.part.package
    part = Part(pkg.next_partname("/ppt/media/image%d.svg"), "image/svg+xml", pkg, Path(svg_path).read_bytes())
    rid = slide.part.relate_to(part, RT.IMAGE)
    blip = pic._element.find(".//" + qn("a:blip"))
    ext = etree.SubElement(etree.SubElement(blip, qn("a:extLst")), qn("a:ext"))
    ext.set("uri", "{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
    svg = etree.SubElement(ext, "{%s}svgBlip" % SVG_NS, nsmap={"asvg": SVG_NS})
    svg.set(qn("r:embed"), rid)
    return pic
