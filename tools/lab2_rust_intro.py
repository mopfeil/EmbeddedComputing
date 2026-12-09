"""Rust introduction for lab task 2 (ET1 robot, H-bridge).

An introduction (about 45 minutes) to the Rust frame of lab task 2
(Lab/2-programming/rust): the toolchain and the commands; then one small
example program (EXAMPLE, a blinker on the lab's board.rs) taken apart line
by line, one slide per Rust concept with the example kept on the left; then a
tour of board.rs and main.rs, without giving away the solutions. Editable PPTX
built with python-pptx, with speaker notes. Every code line on the slides was
compiled with rustc 1.99 for thumbv6m-none-eabi inside the frame and the
example was run in Wokwi; serial output and compiler messages are the real
ones (shortened).
The helpers are the same as in lab2_micropython_intro.py.

    make lab2-intro    (= python tools/lab2_rust_intro.py [out.pptx])
"""
import re
import sys
import pathlib

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOGO = ROOT / "figures" / "lab2" / "rwu_logo.png"
OUT = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "pdf" / "EmbeddedComputing_Lab_2_Rust_Intro.pptx")

# ---- RWU colours (preamble.tex) ---------------------------------------------
VIOLET = RGBColor(0x66, 0x38, 0xB6)
VIOLET_DARK = RGBColor(0x3A, 0x1F, 0x6E)
VIOLET_LIGHT = RGBColor(0x9B, 0x7D, 0xD4)
VIOLET_TINT = RGBColor(0xF3, 0xEF, 0xFA)
CYAN = RGBColor(0x00, 0xA9, 0xCE)
CYAN_DARK = RGBColor(0x00, 0x7C, 0x99)
CYAN_TINT = RGBColor(0xE3, 0xF5, 0xFB)
TEXT = RGBColor(0x26, 0x24, 0x33)
GRAY = RGBColor(0x6E, 0x6B, 0x7B)
LIGHTGRAY = RGBColor(0xD9, 0xD6, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xC6, 0x28, 0x28)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
ORANGE = RGBColor(0xB5, 0x48, 0x0F)

FONT = "Calibri"
MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = 13.333, 7.5
LAYOUT_TITLE_ONLY = prs.slide_layouts[5]
LAYOUT_BLANK = prs.slide_layouts[6]
slide_no = 0


# ---- basic helpers ------------------------------------------------------------
def rgb_fill(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color


def no_line(shape):
    shape.line.fill.background()


def text(slide, x, y, w, h, content, size=16, color=TEXT, bold=False, italic=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT, margin=0.0, space_after=0,
         name=None):
    """content: str (lines split at \\n) or list of paragraphs; a paragraph is a str
    or a list of runs (str or (str, dict))."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    m = Inches(margin)
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = m
    paras = content.split("\n") if isinstance(content, str) else content
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        runs = [para] if isinstance(para, (str, tuple)) else para
        for r in runs:
            s, opt = (r, {}) if isinstance(r, str) else r
            run = p.add_run()
            run.text = s
            f = run.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("size", size))
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", italic)
            f.color.rgb = opt.get("color", color)
    return tb


def bullets(slide, x, y, w, h, items, size=18, color=TEXT, space_after=8):
    """items: list of str or run lists; an item starting with '  ' is a sub-item."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        level = 0
        if isinstance(item, str) and item.startswith("  "):
            level, item = 1, item.strip()
        runs = [item] if isinstance(item, str) else item
        for r in runs:
            s, opt = (r, {}) if isinstance(r, str) else r
            run = p.add_run()
            run.text = s
            run.font.name = opt.get("font", FONT)
            run.font.size = Pt(opt.get("size", size - 2 * level))
            run.font.bold = opt.get("bold", False)
            run.font.color.rgb = opt.get("color", color)
        p.space_after = Pt(space_after)
        pPr = p._p.get_or_add_pPr()
        indent = 0.28 + 0.3 * level
        pPr.set("marL", str(Inches(indent)))
        pPr.set("indent", str(-Inches(0.24)))
        buClr = pPr.makeelement(qn("a:buClr"), {})
        clr = buClr.makeelement(qn("a:srgbClr"), {"val": "00A9CE" if level == 0 else "9B7DD4"})
        buClr.append(clr)
        pPr.append(buClr)
        buFont = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
        pPr.append(buFont)
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•" if level == 0 else "–"})
        pPr.append(bu)
    return tb


def box(slide, x, y, w, h, fill=VIOLET_TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        radius=0.08, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if fill is None:
        s.fill.background()
    else:
        rgb_fill(s, fill)
    if line is None:
        no_line(s)
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def shape_text(s, content, size=16, color=TEXT, bold=False, align=PP_ALIGN.CENTER,
               font=FONT, anchor=MSO_ANCHOR.MIDDLE):
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    oval = s.auto_shape_type == MSO_SHAPE.OVAL
    tf.margin_left = tf.margin_right = Inches(0 if oval else 0.08)
    tf.margin_top = tf.margin_bottom = Inches(0 if oval else 0.04)
    if oval:
        tf.word_wrap = False
        if len(content) >= 2 and content.isdigit():
            size = size * 0.8
    lines = content.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.bold = bold
        r.font.name = font


def line(slide, x1, y1, x2, y2, color=GRAY, width=1.5, arrow=False, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                   Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    if dash:
        d = ln.makeelement(qn("a:prstDash"), {"val": "dash"})
        ln.append(d)
    if arrow:
        tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
        ln.append(tail)
    return c


def polyline(slide, pts, color=VIOLET, width=2.25):
    """open polyline through pts (inches)"""
    emu = [(int(Inches(px)), int(Inches(py))) for px, py in pts]
    fb = slide.shapes.build_freeform(emu[0][0], emu[0][1], scale=1.0)
    fb.add_line_segments(emu[1:], close=False)
    s = fb.convert_to_shape()
    s.fill.background()
    s.line.color.rgb = color
    s.line.width = Pt(width)
    s.shadow.inherit = False
    return s


# ---- syntax-highlighted code ----------------------------------------------------
KEYWORDS = {"fn", "let", "mut", "return", "if", "else", "while", "for", "in", "loop", "match",
            "use", "mod", "struct", "enum", "impl", "pub", "const", "static", "as", "self", "Self",
            "true", "false", "break", "continue", "crate", "type", "where", "unsafe", "move", "ref"}
BUILTINS = {"u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64", "f32", "f64", "bool", "usize",
            "Result", "Option", "Some", "None", "Ok", "Err", "writeln", "println", "panic",
            "todo", "unwrap", "char", "str"}
TOKEN = re.compile(r'(?P<comment>//.*)|(?P<attr>#!?\[[^\]]*\])|(?P<string>"(?:[^"\\]|\\.)*")|'
                   r'(?P<number>\b\d[\d_]*(?:\.\d+)?(?:_?[ui](?:8|16|32|64)|_?f32)?\b)|'
                   r'(?P<name>[A-Za-z_]\w*!?)|(?P<other>.)')


def code_runs(src_line, lang="rs"):
    """returns [(text, color, bold, italic)]"""
    if lang == "c":
        body, _, comment = src_line.partition("//")
        runs = [(body, TEXT, False, False)]
        if comment:
            runs.append(("//" + comment, GRAY, False, True))
        return runs
    if lang == "out":                                # compiler / terminal output
        if src_line.startswith("!"):
            return [(src_line[1:], RED, True, False)]
        if src_line.startswith("?"):
            return [(src_line[1:], GREEN, False, False)]
        if src_line.startswith("$ "):
            return [("$ ", GRAY, False, False), (src_line[2:], TEXT, True, False)]
        return [(src_line, CYAN_DARK if src_line.lstrip().startswith(("|", "-->", "=", "^")) else TEXT, False, False)]
    if src_line.startswith("$ "):                    # shell command
        return [("$ ", GRAY, False, False), (src_line[2:], TEXT, True, False)]
    if src_line.startswith("→"):                     # REPL output / serial output line
        return [(src_line[1:].lstrip(), CYAN_DARK, False, False)]
    if src_line.startswith("!"):                     # error output
        return [(src_line[1:].lstrip(), RED, False, False)]
    runs = []
    rest = src_line
    if rest.startswith(">>> "):
        runs.append((">>> ", GRAY, False, False))
        rest = rest[4:]
    for m in TOKEN.finditer(rest):
        kind, s = m.lastgroup, m.group()
        if kind == "comment":
            runs.append((s, GRAY, False, True))
        elif kind == "attr":
            runs.append((s, CYAN_DARK, False, False))
        elif kind == "string":
            runs.append((s, GREEN, False, False))
        elif kind == "number":
            runs.append((s, ORANGE, False, False))
        elif kind == "name" and s in KEYWORDS:
            runs.append((s, VIOLET, True, False))
        elif kind == "name" and (s in BUILTINS or s.endswith("!")):
            runs.append((s, CYAN_DARK, False, False))
        else:
            runs.append((s, TEXT, False, False))
    merged = []
    for r in runs:                                   # merge equal-style neighbours
        if merged and merged[-1][1:] == r[1:]:
            merged[-1] = (merged[-1][0] + r[0],) + r[1:]
        else:
            merged.append(r)
    return merged


def code(slide, x, y, w, h, src, size=15, fill=VIOLET_TINT, highlight=None, title=None, lang="rs"):
    """highlight: set of 1-based line numbers drawn on a cyan tint. The font size shrinks
    until every line fits (checked with a 0.6 em wide monospace font, the widest common one)."""
    bg = box(slide, x, y, w, h, fill=fill, radius=0.04, name="code background")
    lines = src.strip("\n").split("\n")
    pad = 0.18
    avail_h = h - 2 * pad - (0.3 if title else 0)
    longest = max(len(l) for l in lines)
    while size > 11 and (longest * size * 0.6 / 72 > w - 2 * pad or len(lines) * size * 1.18 / 72 > avail_h):
        size -= 0.5
    if longest * size * 0.6 / 72 > w - 2 * pad or len(lines) * size * 1.18 / 72 > avail_h:
        print(f"WARNING slide {slide_no}: code does not fit: {lines[0][:30]}")
    top = y + pad
    if title:
        text(slide, x + pad, y + 0.1, w - 2 * pad, 0.3, title, size=11, color=GRAY, bold=True)
        top += 0.3
    lh = size * 1.18 / 72                         # line height in inches
    for n in (highlight or ()):
        hb = box(slide, x + 0.06, top + (n - 1) * lh - 0.01, w - 0.12, lh + 0.02, fill=CYAN_TINT,
                 shape=MSO_SHAPE.RECTANGLE, name="highlight")
    tb = slide.shapes.add_textbox(Inches(x + pad), Inches(top), Inches(w - 2 * pad),
                                  Inches(h - (top - y) - pad / 2))
    tb.name = "code"
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.0
        for s, color, bold, italic in code_runs(ln, lang) or [(" ", TEXT, False, False)]:
            r = p.add_run()
            r.text = s
            r.font.name = MONO
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.italic = italic
    # exact line height so that highlight bars line up
    for p in tf.paragraphs:
        pPr = p._p.get_or_add_pPr()
        lnSpc = pPr.makeelement(qn("a:lnSpc"), {})
        spcPts = lnSpc.makeelement(qn("a:spcPts"), {"val": str(int(size * 1.18 * 100))})
        lnSpc.append(spcPts)
        pPr.insert(0, lnSpc)
    return bg


# ---- slide frames --------------------------------------------------------------
def footer(slide, dark=False):
    c = VIOLET_LIGHT if dark else GRAY
    text(slide, 0.6, SH - 0.45, 8, 0.3, "Embedded Computing · Lab 2 · Rust step by step",
         size=10, color=c, name="footer")
    text(slide, SW - 1.6, SH - 0.45, 1.0, 0.3, str(slide_no), size=10, color=c,
         align=PP_ALIGN.RIGHT, name="slide number")


def content_slide(title, num=None, notes=""):
    """light slide; num = concept number shown in a cyan circle before the title"""
    global slide_no
    slide_no += 1
    s = prs.slides.add_slide(LAYOUT_TITLE_ONLY)
    tx = 0.6
    if num is not None:
        c = box(s, 0.6, 0.47, 0.62, 0.62, fill=CYAN, shape=MSO_SHAPE.OVAL, name="concept number")
        shape_text(c, str(num), size=20, color=WHITE, bold=True)
        tx = 1.4
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(tx), Inches(0.35), Inches(SW - tx - 0.6), Inches(0.85)
    tf = t.text_frame
    tf.margin_left = tf.margin_right = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = title
    r.font.size = Pt(34)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = VIOLET
    footer(s)
    if notes:
        s.notes_slide.notes_text_frame.text = notes.strip()
    return s


def dark_slide(notes=""):
    global slide_no
    slide_no += 1
    s = prs.slides.add_slide(LAYOUT_BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = VIOLET_DARK
    if notes:
        s.notes_slide.notes_text_frame.text = notes.strip()
    return s


def section(title, subtitle, items, notes=""):
    s = dark_slide(notes)
    text(s, 0.9, 2.2, 8, 1.0, title, size=44, bold=True, color=WHITE)
    text(s, 0.9, 3.25, 8, 0.6, subtitle, size=20, color=RGBColor(0x99, 0xDD, 0xFD))
    # concept list on the right
    step = min(0.72, 5.6 / len(items))         # ten items still fit above the footer
    y = max(0.75, 1.9 - (len(items) - 6) * 0.3)
    for num, label in items:
        c = box(s, 9.0, y, 0.46, 0.46, fill=CYAN, shape=MSO_SHAPE.OVAL)
        shape_text(c, str(num), size=14, color=WHITE, bold=True)
        text(s, 9.65, y - 0.02, 3.3, 0.5, label, size=17, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        y += step
    footer(s, dark=True)
    return s


def card(slide, x, y, w, h, head, body, fill=VIOLET_TINT, head_color=VIOLET, size=15,
         icon=None):
    box(slide, x, y, w, h, fill=fill, radius=0.06, name="card")
    tx = x + 0.25
    if icon:
        c = box(slide, x + 0.22, y + 0.22, 0.5, 0.5, fill=head_color, shape=MSO_SHAPE.OVAL)
        shape_text(c, icon, size=15, color=WHITE, bold=True)
        text(slide, x + 0.85, y + 0.22, w - 1.05, 0.5, head, size=18, bold=True,
             color=head_color, anchor=MSO_ANCHOR.MIDDLE)
    else:
        text(slide, tx, y + 0.2, w - 0.5, 0.45, head, size=18, bold=True, color=head_color)
    body_y = y + (0.9 if icon else 0.7)
    if isinstance(body, list):
        text(slide, tx, body_y, w - 0.5, h - (body_y - y) - 0.15, body, size=size, space_after=4)
    else:
        text(slide, tx, body_y, w - 0.5, h - (body_y - y) - 0.15, body, size=size)


def table(slide, x, y, w, rows, col_w, size=14, row_h=0.42, header_fill=VIOLET, mono_cols=()):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    tbl = gt.table
    # plain style: no banding from the default table style
    tblPr = tbl._tbl.tblPr
    tblPr.set("bandRow", "0")
    tblPr.set("firstRow", "0")
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.fore_color.rgb = VIOLET_TINT if i % 2 == 0 else WHITE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.size = Pt(size)
            r.font.name = MONO if (j in mono_cols and i > 0) else FONT
            r.font.bold = i == 0
            r.font.color.rgb = WHITE if i == 0 else TEXT
    return gt

# =================================================================================
# 1  Title
# =================================================================================
s = dark_slide(notes="""
Goal of this introduction (about 45 minutes): you can read main.rs of lab task 2, know the few commands
you need, and know which Rust concept each TODO needs. You have seen C; Rust is new. The core is one small
example program that we take apart line by line, one slide per concept.

The slides follow the frame in Lab/2-programming/rust. Every code line on the slides was compiled
for the Pico (thumbv6m-none-eabi) inside this frame, and the compiler messages are the real ones,
only shortened.
""")
box(s, 0.9, 0.8, 3.3, 1.05, fill=WHITE, radius=0.12)
s.shapes.add_picture(str(LOGO), Inches(1.1), Inches(0.98), height=Inches(0.7))
text(s, 0.9, 2.45, 9.5, 1.2, "Rust Step by Step", size=54, bold=True, color=WHITE)
text(s, 0.9, 3.55, 9.5, 0.8, "One example, sixteen concepts, and the ET1 robot frame",
     size=24, color=RGBColor(0x99, 0xDD, 0xFD))
text(s, 0.9, 4.6, 9, 0.5, "Embedded Computing · Master · Introduction to lab task 2",
     size=16, color=VIOLET_LIGHT)
box(s, 10.2, 2.3, 1.9, 2.4, fill=VIOLET, radius=0.18)
for wx in (9.85, 11.95):
    box(s, wx, 2.8, 0.5, 1.4, fill=CYAN, radius=0.3)
box(s, 11.05, 2.45, 0.2, 0.9, fill=WHITE, radius=0.4)
c = box(s, 10.55, 3.7, 1.2, 0.55, fill=VIOLET_DARK, radius=0.3)
shape_text(c, "ET1", size=16, color=WHITE, bold=True)
text(s, 9.2, 4.95, 4.0, 0.4, "self.motor(Side::Left, 50)", size=16, color=RGBColor(0x99, 0xDD, 0xFD),
     font=MONO, align=PP_ALIGN.CENTER)

# =================================================================================
# 2  Plan
# =================================================================================
s = content_slide("What you can do after this introduction", notes="""
Three outcomes. First: build the frame and run it in Wokwi, with the four or five cargo commands you
need. Second: read main.rs and know the Rust concepts behind each TODO. Third: understand what the
compiler tells you. In Rust most mistakes are found at compile time, not on the robot, so reading
compiler messages is the main skill.

Timing: about 5 minutes toolchain, 30 minutes for the example and its sixteen concepts, 7 minutes tour
through board.rs and main.rs, then the errors and the cheat sheet as a reference for the lab.
""")
card(s, 0.6, 1.6, 3.85, 2.9, "Build and run", "rustup, cargo build --release, Wokwi: Start Simulator. Know which file Wokwi loads.", icon="1")
card(s, 4.74, 1.6, 3.85, 2.9, "Read main.rs", "One example, line by line: sixteen concepts from let to borrowing and traits.", icon="2")
card(s, 8.88, 1.6, 3.85, 2.9, "Understand the compiler", "Most mistakes stop the build. The message says where, why and often how to fix it.", icon="3")
steps = [("Toolchain", "rustup, cargo,\nproject files", 5), ("Concepts", "one example, sixteen concepts,\none slide each", 30),
         ("Tour", "board.rs, main.rs,\nyour TODOs", 7), ("Ref.", "errors,\ncheat sheet", 3)]
x = 0.6
for i, (h, d, m) in enumerate(steps):
    w_ = 12.13 * m / 45
    b = box(s, x, 5.0, w_ - 0.08, 0.5, fill=VIOLET if i % 2 == 0 else CYAN, radius=0.2)
    shape_text(b, f"{h} · {m} min" if m >= 7 else f"{h}", size=14, color=WHITE, bold=True)
    text(s, x, 5.58, w_ - 0.1, 0.7, d, size=12, color=GRAY, align=PP_ALIGN.CENTER)
    x += w_

# =================================================================================
# 3  Toolchain and commands
# =================================================================================
s = content_slide("From main.rs to the simulated Pico", notes="""
Rust is compiled on your PC, like C. The compiler rustc is driven by cargo, the build tool and package
manager: cargo reads Cargo.toml, downloads the crates (libraries) from crates.io on the first build,
and compiles everything for the target given in .cargo/config.toml: thumbv6m-none-eabi = Cortex-M0+
(the RP2040 of the Pico), no operating system, embedded ABI.

The result is an ELF file in target/thumbv6m-none-eabi/release/et1. wokwi.toml points Wokwi to exactly
this file. Build task in VS Code = cargo build --release. Then F1 > Wokwi: Start Simulator.

Once: rustup target add thumbv6m-none-eabi, otherwise the build fails with "can't find crate for core".

cargo check is the fast way while writing: it only checks types and borrows, no machine code.
cargo clippy gives extra hints on style and typical mistakes. cargo doc --open builds the documentation
of all crates the project uses and opens it in the browser - offline, exactly the versions you use.
""")
flow = [("src/main.rs", "your code", VIOLET), ("cargo build\n--release", "Build Task\n(Ctrl+Shift+B)", CYAN_DARK),
        ("target/…/et1", "ELF file for the\nCortex-M0+", VIOLET), ("Wokwi", "F1 > Start\nSimulator", CYAN_DARK),
        ("Serial monitor", "writeln!() output,\nET1 messages", VIOLET)]
bw, gap = 2.05, 0.47
for i, (h, d, col) in enumerate(flow):
    x = 0.6 + i * (bw + gap)
    b = box(s, x, 1.55, bw, 1.1, fill=col, radius=0.12)
    shape_text(b, h, size=16, color=WHITE, bold=True)
    text(s, x, 2.72, bw, 0.7, d, size=13, color=GRAY, align=PP_ALIGN.CENTER)
    if i < len(flow) - 1:
        line(s, x + bw + 0.05, 2.1, x + bw + gap - 0.05, 2.1, color=GRAY, width=2, arrow=True)
table(s, 0.6, 3.65, 12.13, [["Command", "When", "What it does"],
                            ["rustup target add thumbv6m-none-eabi", "once", "installs the core library for the Cortex-M0+"],
                            ["cargo build --release", "after each change", "compiles and links the ELF that Wokwi loads"],
                            ["cargo check", "while writing", "only types and borrows: fast, no binary"],
                            ["cargo clippy", "before you hand in", "extra hints: style and typical mistakes"],
                            ["cargo doc --open", "when you look up an API", "documentation of all crates, offline, your versions"]],
      [4.6, 2.5, 5.03], size=14, row_h=0.46, mono_cols=(0,))

# =================================================================================
# 4  Project files and crates
# =================================================================================
s = content_slide("The project: files and crates", notes="""
Left: the files of the Rust folder. You only edit src/main.rs. board.rs holds the hardware set-up and is
given. Cargo.toml lists the dependencies, .cargo/config.toml selects the target, memory.x tells the
linker where flash and RAM are on the RP2040, and build.rs copies memory.x to where the linker finds it.

Right: the crates as layers. The PAC (peripheral access crate) is generated from the chip's register
description: every register as a struct, nothing more. The HAL (rp2040-hal) builds safe drivers on it:
pins, PWM, UART, timer. rp-pico is the board support package: the pin names of the Pico board and the
crystal frequency. embedded-hal is a crate of traits only - the common interface "a pin that can be set",
"a PWM with a duty cycle" - that all HALs implement, so drivers work on any chip.
cortex-m-rt provides the start-up code and the #[entry] attribute; panic-halt decides what a panic does.
""")
table(s, 0.6, 1.55, 6.2, [["File", "Content"],
                          ["src/main.rs", "your code: App, tasks, TODOs"],
                          ["src/board.rs", "given: hardware set-up"],
                          ["Cargo.toml", "name, edition, dependencies"],
                          [".cargo/config.toml", "target thumbv6m-none-eabi"],
                          ["memory.x + build.rs", "flash and RAM for the linker"],
                          ["wokwi.toml", "which ELF Wokwi loads"],
                          ["diagram.json", "the circuit (Pico, ET1, LED, button)"]],
      [2.6, 3.6], size=14, row_h=0.48, mono_cols=(0,))
code(s, 0.6, 5.55, 6.2, 1.3, """[dependencies]
cortex-m-rt = "0.7.5"     embedded-hal = "1.0.0"
panic-halt = "1.0.0"      rp-pico = "0.9.0"
""", size=13, title="Cargo.toml (shortened)")
layers = [("main.rs · board.rs", "your program", VIOLET, WHITE),
          ("rp-pico", "BSP: pin names of the board, crystal", CYAN_DARK, WHITE),
          ("rp2040-hal", "HAL: safe drivers for pins, PWM, UART, timer", CYAN, WHITE),
          ("rp2040-pac", "PAC: the registers as structs", VIOLET_LIGHT, WHITE),
          ("RP2040 hardware", "Cortex-M0+, 125 MHz, 264 KB RAM", LIGHTGRAY, TEXT)]
y = 1.55
for h, d, col, fc in layers:
    b = box(s, 7.2, y, 3.4, 0.82, fill=col, radius=0.1)
    shape_text(b, h, size=16, color=fc, bold=True, font=MONO if "." in h or "-" in h else FONT)
    text(s, 7.25, y + 0.84, 3.4, 0.3, d, size=11, color=GRAY, align=PP_ALIGN.CENTER)
    y += 1.13
side = box(s, 10.8, 1.55, 1.93, 3.08, fill=VIOLET_TINT, line=VIOLET, radius=0.08)
shape_text(side, "embedded-hal\n\ntraits:\nOutputPin\nInputPin\nSetDutyCycle", size=13, color=VIOLET, bold=False)
side2 = box(s, 10.8, 4.81, 1.93, 1.58, fill=CYAN_TINT, line=CYAN_DARK, radius=0.08)
shape_text(side2, "cortex-m-rt\n#[entry], start-up\npanic-halt", size=12, color=CYAN_DARK)

# =================================================================================
# Part 1: one example, line by line
# =================================================================================
# The running example. It was compiled inside the frame (src/main.rs replaced by
# this text, board.rs unchanged) and run in Wokwi; the serial output and every
# compiler message on the concept slides are real (shortened). The messages come
# from one-line changes of this file, so their line numbers match the slides.
EXAMPLE = r"""#![no_std]
#![no_main]
mod board;
use board::Board;
use core::fmt::Write;
use embedded_hal::digital::StatefulOutputPin;
use panic_halt as _;
use rp_pico::entry;
#[derive(Clone, Copy)]
enum Mode { Slow, Fast }
struct Blinker { b: Board, count: u32 }
impl Blinker {
    fn blink(&mut self, mode: Mode, times: u8) {
        let half: u32 = match mode {
            Mode::Slow => 500,
            Mode::Fast => 100,
        };
        for _ in 0..times {
            self.b.led.toggle().unwrap();
            self.b.delay_ms(half);
            self.count += 1;
        }
        let t = self.b.millis() as f32 / 1000.0;
        writeln!(self.b.uart, "{} toggles, {t:.1} s\r",
                 self.count).unwrap();
    }
}
#[entry]
fn main() -> ! {
    let mut app = Blinker { b: Board::init(), count: 0 };
    let mut mode = Mode::Slow;
    loop {
        app.blink(mode, 4);
        if app.b.button_down() { mode = Mode::Fast; }
    }
}"""
EX_LINES = EXAMPLE.split("\n")
assert len(EX_LINES) == 36
FOLD_LABEL = {(1, 8): "#![no_std]  #![no_main]  mod  use …", (14, 25): "body of blink()"}
SERIAL = """→4 toggles, 2.0 s
→8 toggles, 4.0 s
→12 toggles, 6.0 s
→16 toggles, 6.4 s
→20 toggles, 6.8 s"""
ERR_FILL = RGBColor(0xFB, 0xEE, 0xEE)
WARN_FILL = RGBColor(0xFF, 0xF6, 0xE5)


def blend(c, bg, a):
    """mix colour c with bg, a = share of bg"""
    return RGBColor(*(round(c[i] * (1 - a) + bg[i] * a) for i in range(3)))


def example_code(slide, hl=(), fold=((1, 8),), x=0.6, y=1.45, w=6.0, h=5.5, rows=None, title=None):
    """the running example with its line numbers. hl: highlighted lines, all others are
    dimmed (if hl is given); fold: ranges (first, last) shown as one grey line; rows: only
    this range of lines (for the two-column overview)."""
    first, last = rows or (1, len(EX_LINES))
    disp, n = [], first
    while n <= last:
        f = next((r for r in fold if r[0] == n), None)
        if f:
            disp.append((None, f))
            n = f[1] + 1
        else:
            disp.append((n, EX_LINES[n - 1]))
            n += 1
    box(slide, x, y, w, h, fill=VIOLET_TINT, radius=0.04, name="example background")
    pad = 0.16
    top = y + pad + (0.28 if title else 0)
    if title:
        text(slide, x + pad, y + 0.08, w - 2 * pad, 0.28, title, size=11, color=GRAY, bold=True)
    longest = max(len(t) for num, t in disp if num is not None) + 3
    size = min(13.0, (w - 2 * pad) * 72 / (longest * 0.6), (h - (top - y) - pad) * 72 / (len(disp) * 1.18))
    size = int(size * 2) / 2
    lh = size * 1.18 / 72
    for i, (num, t) in enumerate(disp):
        if num is not None and num in hl:
            box(slide, x + 0.05, top + i * lh - 0.01, w - 0.1, lh + 0.02, fill=CYAN_TINT,
                shape=MSO_SHAPE.RECTANGLE, name="highlight")
            box(slide, x + 0.05, top + i * lh - 0.01, 0.06, lh + 0.02, fill=CYAN,
                shape=MSO_SHAPE.RECTANGLE, name="highlight mark")
    tb = slide.shapes.add_textbox(Inches(x + pad), Inches(top), Inches(w - 2 * pad), Inches(len(disp) * lh + 0.05))
    tb.name = "example code"
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, (num, t) in enumerate(disp):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if num is None:
            a, b = t
            runs = [(f"{a:>2} ", GRAY, False, False),
                    (f"⋯ lines {a}–{b}: {FOLD_LABEL.get(t, '')}", GRAY, False, True)]
        else:
            dim = bool(hl) and num not in hl
            runs = [(f"{num:>2} ", GRAY if not dim else blend(GRAY, VIOLET_TINT, 0.5), False, False)]
            for s_, color, bold, italic in code_runs(t) or [(" ", TEXT, False, False)]:
                runs.append((s_, blend(color, VIOLET_TINT, 0.6) if dim else color, bold and not dim, italic))
        for s_, color, bold, italic in runs:
            r = p.add_run()
            r.text = s_
            r.font.name = MONO
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.italic = italic
        pPr = p._p.get_or_add_pPr()
        lnSpc = pPr.makeelement(qn("a:lnSpc"), {})
        lnSpc.append(lnSpc.makeelement(qn("a:spcPts"), {"val": str(int(size * 1.18 * 100))}))
        pPr.insert(0, lnSpc)


RX, RW = 6.85, 5.88          # right column of the concept slides


def rich(s, size=None):
    """`code` in backticks becomes a monospace run"""
    runs = []
    for i, part in enumerate(s.split("`")):
        if not part:
            continue
        if i % 2:
            opt = {"font": MONO, "color": VIOLET_DARK}
            if size:
                opt["size"] = size - 1
            runs.append((part, opt))
        else:
            runs.append((part, {"size": size} if size else {}))
    return runs


def concept(num, title, hl, notes, fold=((1, 8),)):
    s = content_slide(title, num, notes)
    example_code(s, hl, fold)
    return s


def lead(s, txt, y=1.45, h=0.75, size=17):
    text(s, RX, y, RW, h, [rich(txt)], size=size, bold=True, color=VIOLET)


def explain(s, y, h, items, size=14, space_after=5):
    tb = bullets(s, RX, y, RW, h, [], size=size, space_after=space_after)
    tf = tb.text_frame
    for i, item in enumerate(items):
        level = 1 if item.startswith("  ") else 0
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        for s_, opt in rich(item.strip()):
            r = p.add_run()
            r.text = s_
            r.font.name = opt.get("font", FONT)
            r.font.size = Pt(size - 2 * level - (1 if opt.get("font") == MONO else 0))
            r.font.color.rgb = opt.get("color", TEXT)
        p.space_after = Pt(space_after)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.24 + 0.3 * level)))
        pPr.set("indent", str(-Inches(0.22)))
        buClr = pPr.makeelement(qn("a:buClr"), {})
        buClr.append(buClr.makeelement(qn("a:srgbClr"), {"val": "00A9CE" if level == 0 else "9B7DD4"}))
        pPr.append(buClr)
        pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
        pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "•" if level == 0 else "–"}))
    return tb


def err(s, y, h, src, title="cargo build", warn=False, size=11, bottom=6.1):
    """compiler message, bottom-aligned above the lab strip; y and h are ignored, the height
    follows from the number of lines (keep them <= 58 characters)"""
    lines = src.strip("\n").split("\n")
    for l in lines:
        if len(l) > 58:
            print(f"WARNING slide {slide_no}: compiler line too long: {l}")
    h = 0.36 + (0.3 if title else 0) + len(lines) * size * 1.18 / 72 + 0.06
    code(s, RX, bottom - h, RW, h, src, size=size, lang="out", fill=WARN_FILL if warn else ERR_FILL, title=title)


def snippet(s, y, h, src, title=None, size=13, x=RX, w=RW):
    code(s, x, y, w, h, src, size=size, title=title)


def lab(s, txt, y=6.22, h=0.68):
    b = box(s, RX, y, RW, h, fill=CYAN_TINT, radius=0.08, name="in the lab")
    text(s, RX + 0.15, y + 0.06, RW - 0.3, h - 0.12, [[("In the lab: ", {"bold": True, "color": CYAN_DARK})] + rich(txt)],
         size=13, anchor=MSO_ANCHOR.MIDDLE)


GROUPS = [("A", "Program structure", (1, 2, 3)), ("B", "Variables and types", (4, 5)),
          ("C", "Own types: enum, struct", (6, 7, 8, 9)), ("D", "Ownership and borrowing", (10, 11)),
          ("E", "Library: traits, Result, macros", (12, 13, 14)), ("F", "Control flow and time", (15, 16))]
CONCEPTS = [(1, "Attributes", "1, 2, 9, 28"), (2, "mod and use", "3 – 8"), (3, "main() -> ! and loop", "28 – 36"),
            (4, "let and mut", "14, 23, 30, 31, 34"), (5, "Types and as", "11, 13, 14, 23"),
            (6, "enum", "9, 10, 15, 16, 31, 34"), (7, "match", "14 – 17"), (8, "struct", "11, 30"),
            (9, "impl, methods, self", "12, 13, 19 – 21, 33"), (10, "Ownership and move", "9, 30, 33"),
            (11, "Borrowing: & and &mut", "13, 19, 20, 33, 34"), (12, "Traits", "5, 6, 19, 24"),
            (13, "Result and unwrap()", "7, 19, 25"), (14, "Macros: writeln!", "24, 25"),
            (15, "for, ranges, if", "18, 34"), (16, "Time and blocking", "20, 23, 33, 34")]

section("Part 1: Concepts", "One example, line by line", [(g, name) for g, name, _ in GROUPS],
        notes="""
Part 1 follows one small program from top to bottom. It is not one of the lab tasks, but it uses the same
board.rs, the same Wokwi circuit and every Rust concept the TODOs need. Each concept gets its own slide;
the program stays on the left, the lines that matter are highlighted, the explanation is on the right.

Sixteen concepts in six groups: how a program is put together, variables and types, own types,
ownership and borrowing (the part of Rust that has no equivalent in C), the library side (traits, Result,
macros), and control flow with time. This takes longer than the rest, but after it main.rs of the frame
contains nothing new.
""")

# ---------------------------------------------------------------------------------
# the example as a whole
# ---------------------------------------------------------------------------------
s = content_slide("The example: a blinker with two speeds", notes="""
The whole program, 36 lines. It uses the board.rs of the lab frame unchanged: replace src/main.rs by this
text and it builds and runs in the same Wokwi circuit. Read it once from top to bottom before we take it apart.

What it does: blink() toggles the LED four times. In the slow mode each half period is 500 ms, so one call
takes 2 s; after each call it prints the number of toggles so far and the time since start. main() calls
blink() over and over. If the button is down when a call ends, the mode switches to fast: 100 ms per
toggle, 0.4 s per call.

The output on the right is the real serial monitor of a Wokwi run in which the button was pressed after the
second line: three slow rounds of 2 s, then fast rounds of 0.4 s. Notice that the switch comes one round
late - why, is concept 16.

Do not worry about any detail yet: every line comes back on the next slides.
""")
example_code(s, rows=(1, 18), fold=(), x=0.6, y=1.45, w=6.0, h=4.05, title="src/main.rs, lines 1–18")
example_code(s, rows=(19, 36), fold=(), x=6.73, y=1.45, w=6.0, h=4.05, title="lines 19–36")
text(s, 0.6, 5.7, 6.0, 1.25, [[("What it does: ", {"bold": True, "color": VIOLET}),
                               ("blink() toggles the LED 4 times and prints a status line. Slow = 500 ms per toggle. "
                                "Button down when a round ends → fast = 100 ms.", {})]], size=15)
code(s, 6.73, 5.62, 6.0, 1.35, SERIAL.replace("\n→20 toggles, 6.8 s", ""), size=12,
     title="serial monitor (Wokwi), button pressed after line 2")

# ---------------------------------------------------------------------------------
# concept map
# ---------------------------------------------------------------------------------
s = content_slide("Sixteen concepts and where they are in the example", notes="""
The map of Part 1: each concept with the line numbers of the example where it occurs. The colours group them
as on the section slide. Concepts 1 to 9 exist in some form in C as well - Rust only writes them differently.
Concepts 10 and 11, ownership and borrowing, are new; take your time there. 12 to 14 are about the library
(embedded-hal, core): they explain the many unwrap() and use lines. 15 and 16 lead directly into the tasks.
""")
gcol = {}
for gi, (g, name, nums) in enumerate(GROUPS):
    for n_ in nums:
        gcol[n_] = (VIOLET_TINT, VIOLET) if gi % 2 == 0 else (CYAN_TINT, CYAN_DARK)
for i, (n_, name, lines_) in enumerate(CONCEPTS):
    r_, c_ = divmod(i, 4)
    x, y = 0.6 + c_ * 3.08, 1.5 + r_ * 1.33
    fill, col = gcol[n_]
    box(s, x, y, 2.9, 1.18, fill=fill, radius=0.1)
    c = box(s, x + 0.15, y + 0.17, 0.5, 0.5, fill=col, shape=MSO_SHAPE.OVAL)
    shape_text(c, str(n_), size=15, color=WHITE, bold=True)
    text(s, x + 0.78, y + 0.12, 2.05, 0.6, name, size=15, bold=True, color=col, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.78, y + 0.72, 2.05, 0.35, "lines " + lines_, size=12, color=GRAY)

# ---------------------------------------------------------------------------------
# 1  Attributes
# ---------------------------------------------------------------------------------
s = concept(1, "Attributes: instructions to the compiler", {1, 2, 9, 28}, fold=((14, 25),), notes="""
An attribute is not code that runs: it tells the compiler how to treat the code. Two forms:
#![...] with an exclamation mark applies to the whole crate (the whole program) and stands at the very top;
#[...] without it applies to the one item that follows.

Line 1, #![no_std]: no standard library. The standard library std needs an operating system: files,
threads, heap memory, the terminal for println!. On the Pico there is none. What remains is core: integer
and float types, Option, Result, iterators, text formatting - everything that needs no OS. The error on the
right is what you get if you use println! anyway.

Line 2, #![no_main]: there is no normal main() that an operating system calls with argc/argv. The start-up
code comes from the crate cortex-m-rt; it calls the function marked with #[entry] (line 28, concept 3).

Line 9, #[derive(Clone, Copy)]: the compiler writes code for the enum on the next line, here the code to
copy a Mode. Why that matters: concept 10.

You will also meet #![allow(...)] in the frame: it switches off warnings, here those of the empty functions.
""")
lead(s, "Attributes control the compiler. They do not run.")
explain(s, 2.15, 2.55, [
    "`#![…]` applies to the whole crate, `#[…]` to the next item",
    "`#![no_std]` (1): no standard library – there is no OS for files, threads, heap or `println!`. Only `core` remains: numbers, `Option`, `Result`, formatting",
    "`#![no_main]` (2): no `main()` called by an OS; the start-up code of cortex-m-rt calls the `#[entry]` function (28)",
    "`#[derive(Clone, Copy)]` (9): the compiler generates code for the next item (concept 10)",
])
err(s, 4.85, 1.2, """!error: cannot find macro `println` in this scope
24 |         println!("{} toggles", self.count);
   |         ^^^^^^^""", title="cargo build: println! without std")
lab(s, "main.rs starts with the same two lines, plus `#![allow(…)]` that silences the warnings of the empty frame.")

# ---------------------------------------------------------------------------------
# 2  mod and use
# ---------------------------------------------------------------------------------
s = concept(2, "mod and use: modules, crates and paths", {3, 4, 5, 6, 7, 8}, fold=((14, 25),), notes="""
Line 3, mod board; - compile the file src/board.rs as the module board. A module is a namespace; what is
inside is private unless marked pub. board.rs declares pub struct Board, pub fn init() and pub fields, so
main.rs can use them; the timer field is not pub, so main.rs can only use it through millis() and delay_ms().

Paths: :: separates the parts of a path, like / in a file path: crate or module, then the item.
board::Board is the struct Board in the module board. core::fmt::Write is the trait Write in the module fmt
of the crate core. Crates are the libraries from Cargo.toml; a hyphen in the crate name becomes an underscore
in the code: rp-pico is rp_pico.

use only creates a short name. After line 4 you can write Board instead of board::Board. Lines 5 and 6
import traits - that is not only a short name, it makes their methods usable (concept 12).

Line 7, use panic_halt as _; - as renames an import; _ means "no name at all". We need the crate only for its
side effect: it defines what happens on a panic (stop in an endless loop). Without any panic handler a
no_std program does not link.

The error on the right: line 4 commented out. The compiler even names the missing use line.
""")
lead(s, "`mod` includes a file as a module, `use` gives an item a short name.")
explain(s, 2.15, 2.2, [
    "`mod board;` (3): src/board.rs becomes module `board`; only `pub` items are visible outside",
    "`::` separates path parts: crate → module → item, e.g. `core::fmt::Write`",
    "`use board::Board;` (4): from now on `Board` is enough",
    "`use panic_halt as _;` (7): linked only for its effect, the panic handler",
    "Crates come from Cargo.toml: `rp-pico` is `rp_pico` in code",
], size=13.5)
err(s, 4.9, 1.2, """!error[E0433]: cannot find type `Board` in this scope
30 | let mut app = Blinker { b: Board::init(), count: 0 };
   |                            ^^^^^ undeclared type
?help: consider importing this struct
?    use crate::board::Board;""", title="cargo build: line 4 missing", size=11)
lab(s, "the frame has all `use` lines you need. `cargo doc --open` shows what each crate offers.")

# ---------------------------------------------------------------------------------
# 3  main() -> ! and loop
# ---------------------------------------------------------------------------------
s = concept(3, "fn main() -> ! and loop: a program that never ends", {28, 29, 32, 35}, notes="""
fn defines a function: name, parameters in parentheses with their types, then -> and the return type.
Without -> the function returns (), the empty value, comparable to void in C.

The return type of main is !, spoken "never": the function never returns. Where should a firmware return to?
There is no operating system that could take over. The compiler checks the promise: if main could reach its
end, the build fails - the error on the right is what you get without the loop.

loop { ... } is the endless loop, like while (1) in C. It can be left with break; here it never is.

#[entry] (line 28) marks the function that runs after reset. The sequence: reset, the start-up code of
cortex-m-rt copies the initial values of static variables to RAM and zeroes the rest, then calls main.
main sets up the hardware once (line 30, Board::init) and then stays in the loop forever. Everything the Pico
does happens inside this loop.
""")
lead(s, "A firmware never returns: `main` has the return type `!` (never) and ends in `loop`.")
explain(s, 2.2, 1.75, [
    "`fn name(param: Type) -> Type { … }`; no `->` means it returns `()` (like `void`)",
    "`!` = never returns. The compiler checks it: without the loop the build fails",
    "`loop { … }` = endless loop, like `while (1)`; `break` would leave it",
    "`#[entry]` (28): the function the start-up code calls after reset",
])
flowc = [("Reset", LIGHTGRAY, TEXT), ("RAM init", CYAN_TINT, CYAN_DARK), ("main()", VIOLET, WHITE),
         ("Board::init()", VIOLET_TINT, VIOLET), ("loop {…}", VIOLET, WHITE)]
fx = RX
for i, (h_, f, fc) in enumerate(flowc):
    bw_ = 1.0 if i != 3 else 1.32
    b = box(s, fx, 3.85, bw_, 0.45, fill=f, radius=0.12)
    shape_text(b, h_, size=11, color=fc, bold=True)
    if i < len(flowc) - 1:
        line(s, fx + bw_ + 0.02, 4.075, fx + bw_ + 0.12, 4.075, color=GRAY, width=1.5, arrow=True)
    fx += bw_ + 0.14
err(s, 4.75, 1.3, """!error[E0308]: mismatched types
28 | #[entry] -------- implicitly returns `()` as its body
   |          has no tail or `return` expression
29 | fn main() -> ! {
   |              ^ expected `!`, found `()`""", title="cargo build: loop removed", size=11)
lab(s, "the frame's `main()` sets up `App` and calls your task about every millisecond from its loop.")

# ---------------------------------------------------------------------------------
# 4  let and mut
# ---------------------------------------------------------------------------------
s = concept(4, "let and mut: variables are immutable by default", {14, 23, 30, 31, 34}, notes="""
let creates a variable and gives it its first value. By default the variable can never change. If you want
to change it later, you say so with mut. That is the opposite of C, where everything can change unless you
write const.

In the example: t in line 23 is computed once and only read: plain let. mode in line 31 gets a new value in
line 34, so it needs mut. app in line 30 is mut as well, although we never assign a new Blinker to it: blink()
changes the field count inside it, and changing any part of a value needs mut, too.

The error on the right: mut removed in line 31. Read it from top to bottom: the code E0384, the sentence,
the first assignment marked with ----, the second with ^^^, and the help with the exact fix. Most Rust
compiler messages look like this.

Type inference: you rarely have to write types. t is f32 because the right-hand side is f32; mode is a Mode.
Where the compiler cannot know or you want to be explicit, write it after a colon: let half: u32 (line 14).

Shadowing: a new let with the same name creates a new variable that hides the old one. let speed =
speed.clamp(-100, 100); - after this line only the limited value exists, you cannot use the raw one by mistake.
""")
lead(s, "`let` creates a variable. It can only change if you write `let mut`.")
explain(s, 2.2, 2.3, [
    "`let t = …` (23): computed once, only read",
    "`let mut mode` (31): line 34 assigns a new value. `app` (30) is `mut` because `blink()` changes its field `count`",
    "Opposite of C: there everything changes unless `const`; here nothing changes unless `mut`",
    "Type inference: `t` is `f32`, `mode` is `Mode`. Explicit: `let half: u32` (14)",
    "Shadowing: `let x = x.min(100);` – a new `x` hides the old one",
])
err(s, 4.62, 1.5, """!error[E0384]: cannot assign twice to immutable variable
31 |     let mode = Mode::Slow;
   |         ---- first assignment to `mode`
34 | if app.b.button_down() { mode = Mode::Fast; }
   |                          ^^^^^^^^^^^^^^^^^
?help: consider making this binding mutable:  let mut mode""", title="cargo build: mut removed in line 31", size=11)
lab(s, "TODO 1a: shadow the parameter: `let speed = speed.clamp(…);`. `App` is `let mut app`.")

# ---------------------------------------------------------------------------------
# 5  Types and as
# ---------------------------------------------------------------------------------
s = concept(5, "Types and as: exact sizes, no hidden conversions", {11, 13, 14, 20, 23}, notes="""
Every value has an exact type, and the integer types say their size and sign in the name: u8 is an unsigned
8-bit number (0 to 255), i32 a signed 32-bit number, u64 an unsigned 64-bit number, f32 a 32-bit float.
In the example: times is u8 (a few toggles), count and half are u32, millis() returns u64, t is f32.

Rust never converts between number types by itself - not even from u8 to u32, which could never lose
anything. Two real errors: line 23 without as f32 - "cannot divide u64 by {float}"; and delay_ms(times),
which wants a u32 but gets a u8. Both times the compiler tells you the fix.

as converts explicitly: self.b.millis() as f32 turns the u64 milliseconds into a float, then / 1000.0 is a
float division and t gets one decimal place. Careful: as never fails, it cuts off: 300 as u8 is 44,
-1 as u8 is 255, 2.7 as u8 is 2. So limit a value to the target range first (clamp, min, max), then convert.
.into() converts only where nothing can be lost, e.g. u8 into u32.

Overflow: self.count += 1 beyond the largest u32 panics in a debug build and wraps around in a release build.
Here that would take 4 billion toggles, but with u8 it would happen after 255.
""")
table(s, RX, 1.45, RW, [["Type", "Range", "In the example"],
                        ["u8", "0 … 255", "times (13)"],
                        ["u32", "0 … 4.3 · 10⁹", "count (11), half (14)"],
                        ["u64", "0 … 1.8 · 10¹⁹", "millis() (23)"],
                        ["f32", "float, 32 bit", "t (23)"],
                        ["i32 / bool", "±2.1 · 10⁹ / true, false", "button_down()"]],
      [1.25, 2.45, 2.18], size=12, row_h=0.32, mono_cols=(0,))
explain(s, 3.5, 1.0, [
    "`as` converts explicitly: `millis() as f32` (23). It cuts off silently: `300 as u8` = 44",
    "Never implicit, not even u8 → u32. Lossless: `.into()`",
], size=14, space_after=3)
err(s, 4.82, 1.3, """!error[E0277]: cannot divide `u64` by `{float}`
23 |   let t = self.b.millis() / 1000.0;    // no `as f32`
!error[E0308]: mismatched types
20 | self.b.delay_ms(times); // expected `u32`, found `u8`
?help: you can convert a `u8` to a `u32`:  times.into()""", title="cargo build: two variants", size=11)
lab(s, "speed is `i32` (sign!), `set_duty_cycle_percent` wants `u8`: clamp first, then `as u8`.")

# ---------------------------------------------------------------------------------
# 6  enum
# ---------------------------------------------------------------------------------
s = concept(6, "enum: a type with a fixed list of values", {9, 10, 15, 16, 31, 34}, notes="""
enum Mode { Slow, Fast } (line 10) defines a new type. A value of type Mode is either Mode::Slow or Mode::Fast,
never anything else. You write the variant with the type name and :: in front (lines 15, 16, 31, 34).

Why not just a number, 0 for slow and 1 for fast? Readability - blink(Mode::Fast, 4) says what it means - and
safety: the compiler refuses blink(1, 4), as the real error on the right shows. In C an enum is only a named
int; you can pass any int, do arithmetic with it and get invalid values. A Rust enum is its own type.

Variants can carry data. Two enums from the library are everywhere: Option<T> with Some(value) or None - Rust
has no null pointer - and Result<T, E> with Ok(value) or Err(error), concept 13.

#[derive(Clone, Copy)] (line 9) lets a Mode be copied like a number; without it the example does not compile,
concept 10 shows why. The frame's Side also derives PartialEq, which allows comparing with ==.
""")
lead(s, "An `enum` is a new type whose value is exactly one of its variants.")
explain(s, 2.2, 2.4, [
    "`enum Mode { Slow, Fast }` (10): a `Mode` is `Mode::Slow` or `Mode::Fast` – nothing else",
    "Written with the type: `Mode::Slow` (31); used in `match` (15, 16, concept 7)",
    "Unlike C: not an `int` – no arithmetic, no invalid values, no plain number in its place",
    "Variants can carry data: `Option<T>` = `Some(v)` | `None` (no null!), `Result<T, E>` = `Ok(v)` | `Err(e)`",
])
err(s, 4.7, 1.35, """!error[E0308]: mismatched types
33 |         app.blink(1, 4);
   |             ----- ^ expected `Mode`, found integer
   |             |
   |             arguments to this method are incorrect""", title="cargo build: a number instead of Mode", size=11)
lab(s, "`enum Side { Left, Right }` – `motor(Side::Left, 50)` instead of `motor(0, 50)`.")

# ---------------------------------------------------------------------------------
# 7  match
# ---------------------------------------------------------------------------------
s = concept(7, "match: one arm per case, every case covered", {14, 15, 16, 17}, notes="""
match compares a value with patterns, from top to bottom, and runs the first arm that fits. An arm is
pattern => expression, the arms are separated by commas. Unlike switch in C there is no break and no
fall-through: exactly one arm runs.

match must be exhaustive: every possible value must be covered. If you forget Mode::Fast, the build fails
with E0004 and names the missing case - shown on the right. For an enum with two variants you list both.
For numbers you cannot list all values; there the pattern _ catches everything else: match TASK { 2 => ...,
3 => ..., _ => {} } in the frame. Patterns can also be ranges (1..=9) or several values (1 | 2).

match is an expression: it has a value. In line 14 its value - 500 or 100 - is stored in half. That is why the
arms end with a value and not with a statement, and why there is a semicolon after the closing brace in line 17:
it ends the let statement.

This is a general rule in Rust: a block { } has the value of its last expression without semicolon. if works
the same way: let x = if a { 1 } else { 2 };. A semicolon turns an expression into a statement with no value.
""")
lead(s, "`match` runs the first arm whose pattern fits – and the compiler checks that every case is covered.")
explain(s, 2.2, 2.35, [
    "`pattern => value,` one arm per case. No `break`, no fall-through",
    "Exhaustive: a missing `Mode::Fast` is a compile error. `_ => …` catches all other values (needed for numbers)",
    "An expression: its value (500 or 100) goes into `half` (14); the `;` in line 17 ends the `let`",
    "Blocks have a value: `let x = if a { 1 } else { 2 };`",
])
err(s, 4.65, 1.45, """!error[E0004]: non-exhaustive patterns: `Mode::Fast`
!              not covered
14 |   let half: u32 = match mode {
   |                         ^^^^ `Mode::Fast` not covered
?help: ... adding a match arm ... as shown
?16 ~             Mode::Fast => todo!(),""", title="cargo build: line 16 commented out", size=11)
lab(s, "TODO 1b: `match side { Side::Left => …, Side::Right => … }` picks in1/in2 or in3/in4.")

# ---------------------------------------------------------------------------------
# 8  struct
# ---------------------------------------------------------------------------------
s = concept(8, "struct: the state of the program in one place", {11, 30, 33, 34}, notes="""
A struct groups named fields into a new type: struct Blinker { b: Board, count: u32 } (line 11) - field name,
colon, type, separated by commas. Blinker holds the hardware (b) and the number of toggles (count).

You create a value with a struct literal (line 30): the type name and a value for every field. Every field,
without exception: the real error on the right comes from leaving out count. There is no uninitialised
memory in Rust, unlike a local struct in C.

You reach the fields with a dot: app.count, and app.b.button_down() (line 34) - the field b, and a method of it.
Board::init() calls a function that belongs to the type Board but needs no Board value - comparable to a
constructor or a static method; :: again, because it is a path to the function, not a field access.

Why a struct instead of global variables? In C you would write static uint32_t count;. Rust has no
unprotected global mutable variables: a static mut can only be used inside unsafe, because an interrupt or the
second core could change it at the same moment. So the state of the program lives in one struct, and the
functions that work on it are its methods (concept 9).
""")
lead(s, "A `struct` groups named fields into a new type. Every field gets a value when it is created.")
explain(s, 2.2, 2.4, [
    "`struct Blinker { b: Board, count: u32 }` (11): name: type, separated by commas",
    "Struct literal (30): `Blinker { b: Board::init(), count: 0 }` – no field may be left out",
    "Field access with `.`: `app.count`, `app.b.button_down()` (34)",
    "No global mutable variables (`static mut` needs `unsafe`): the state lives in a struct",
])
err(s, 4.75, 1.2, """!error[E0063]: missing field `count` in initializer
!              of `Blinker`
30 |     let mut app = Blinker { b: Board::init() };
   |                   ^^^^^^^ missing `count`""", title="cargo build: count left out", size=11)
lab(s, "TODO 2a: add fields to `struct App` and give them initial values in `main()`.")

# ---------------------------------------------------------------------------------
# 9  impl, methods, self
# ---------------------------------------------------------------------------------
s = concept(9, "impl and methods: functions that belong to a type", {12, 13, 19, 20, 21, 33}, notes="""
impl Blinker { ... } (line 12) holds the functions that belong to Blinker. A function whose first parameter is
self is a method: it is called on a value, app.blink(mode, 4) in line 33.

self is the value the method was called on. How the method gets it is written in the first parameter:
&self - the method may only read the value; &mut self - it may change it; self - it takes the value over (rare).
blink() switches the LED, waits with the timer and increments count, so it needs &mut self. With &self the
compiler stops at every line that changes something - the real errors on the right.

Inside the method the fields are reached through self, always written out: self.count, self.b.led. There is no
implicit this as in C++ or Java.

The call app.blink(mode, 4) is short for Blinker::blink(&mut app, mode, 4): Rust takes the reference for you.
What exactly &mut means - borrowing - is concept 11.

A function in impl without self, like Board::init(), is an associated function, called with :: on the type.
""")
lead(s, "`impl` attaches functions to a type. A method gets its value as `self`.")
table(s, RX, 2.15, RW, [["First parameter", "The method may …"],
                        ["&self", "read the fields"],
                        ["&mut self", "read and change them (blink, line 13)"],
                        ["(no self)", "Board::init(): called on the type"]],
      [2.0, 3.88], size=13, row_h=0.34, mono_cols=(0,))
explain(s, 3.65, 0.8, [
    "Fields through `self`, always written out: `self.count += 1` (21)",
    "`app.blink(mode, 4)` (33) passes `&mut app` as `self`",
], size=14, space_after=3)
err(s, 4.75, 1.25, """!error[E0594]: cannot assign to `self.count`,
!               which is behind a `&` reference
21 |             self.count += 1;
   |             ^^^^^^^^^^^^^^^ `self` is a `&` reference
?help: consider changing this to be a mutable reference
?13 |     fn blink(&mut self, mode: Mode, times: u8) {""", title="cargo build: fn blink(&self, …)", size=11)
lab(s, "every TODO is a method of `App` with `&mut self`: it switches pins, so it changes the `App`.")

# ---------------------------------------------------------------------------------
# 10  Ownership and move
# ---------------------------------------------------------------------------------
s = concept(10, "Ownership: every value has exactly one owner", {9, 30, 33}, notes="""
This and the next concept are what makes Rust different from C. The rule: every value has exactly one owner,
the variable or field it is stored in. When the owner goes out of scope, the value is dropped - its memory is
freed, its resources released. There is no free() and no garbage collector.

Assigning a value or passing it to a function by value moves it: the ownership goes to the new place, and the
old name can no longer be used. Line 30: the Board that init() returns moves into the field b of app. From now
on app owns the hardware; the code reaches it only through app.b, inside the methods through self.b.
let b2 = app.b; let b3 = app.b; would not compile: after the first line app.b is gone (E0382, use of moved value).

Line 33 passes mode by value to blink(). If Mode were moved, the first round of the loop would give it away and
the second round would have nothing left - the real error on the right, from commenting out line 9. The
compiler even notices that the reassignment in line 34 might be skipped.

The fix is #[derive(Clone, Copy)]: Copy types are copied instead of moved, bit by bit, like an int in C. All number
types, bool and char are Copy, and small enums like Mode can be. Board is not Copy, and should not be: there is
only one LED and one UART. Peripherals::take() in board.rs hands out the registers only once - the hardware
has exactly one owner, and the compiler enforces it.
""")
lead(s, "Every value has one owner. Assigning or passing it moves it – unless the type is `Copy`.")
explain(s, 2.2, 2.35, [
    "Line 30: the `Board` moves into `app.b`; `app` owns the hardware",
    "Moved = old name unusable: `let b2 = app.b; let b3 = app.b;` → E0382",
    "Line 33 passes `mode` by value; `Copy` (9) copies it instead of moving",
    "Owner leaves its scope → value dropped: no `free()`, no GC",
])
err(s, 4.6, 1.55, """!error[E0382]: use of moved value: `mode`
31 | let mut mode = Mode::Slow;
   |     -------- move occurs because `mode` has type
   |     `Mode`, which does not implement the `Copy` trait
32 | loop {   ---- inside of this loop
33 |     app.blink(mode, 4);
   |               ^^^^ value moved here, in previous
   |                    iteration of loop""", title="cargo build: line 9 commented out", size=11)
lab(s, "`Side` is `Copy`. `Board::init()` works only once: the hardware has exactly one owner.")

# ---------------------------------------------------------------------------------
# 11  Borrowing
# ---------------------------------------------------------------------------------
s = concept(11, "Borrowing: many readers or one writer", {13, 19, 20, 33, 34}, notes="""
Moving a value every time a function needs it would be impractical. So a function can borrow a value
through a reference instead: &x is a shared reference - read only; &mut x is a mutable reference - read and
write. The owner keeps the value; the borrow ends when the reference is no longer used.

The rule the compiler checks: at any time, either any number of shared references OR exactly one mutable
reference to a value - never both. Many readers or one writer.

In the example: line 33, app.blink(...), borrows app mutably for the duration of the call (&mut self in line 13).
When blink returns, the borrow ends, and line 34 can use app again. Inside blink, self.b.led.toggle() and
self.b.delay_ms() borrow parts of self mutably, one after the other - fine. Different fields can even be
borrowed at the same time, because the compiler knows they do not overlap.

The error on the right is a deliberate violation: a mutable reference first to app, then a call that needs a
second mutable borrow, then the first one is used again. The compiler marks all three places.

Why this is worth it: this rule makes dangling pointers, use-after-free and data races impossible - checked
before the program runs, with no cost at run time. In C a pointer is just an address; nothing stops two parts
of the program, or an interrupt, from writing through it at the same time. That is the example of the
lecture chapter Programming (E0502).
""")
lead(s, "A reference borrows a value without taking it. Many readers `&T` or one writer `&mut T` – never both.")
explain(s, 2.2, 2.4, [
    "`&x` shared: read only, many at once. `&mut x` exclusive: write, only one",
    "Line 33 borrows `app` as `&mut` for the call; line 34 can use it again",
    "Lines 19, 20 borrow fields of `self` one after the other: fine",
    "Checked at compile time: no dangling pointers, no data races",
])
err(s, 4.65, 1.5, """!error[E0499]: cannot borrow `app` as mutable more
!              than once at a time
33 | let first = &mut app;
   |             -------- first mutable borrow occurs here
34 | app.blink(mode, 4);
   | ^^^ second mutable borrow occurs here
35 | first.count = 0;
   | --------------- first borrow later used here""", title="cargo build: deliberately two writers", size=11)
lab(s, "do not keep `let led = &mut self.b.led;` across a `self.…()` call; use the field directly.")

# ---------------------------------------------------------------------------------
# 12  Traits
# ---------------------------------------------------------------------------------
s = concept(12, "Traits: interfaces, and why the use lines matter", {5, 6, 19, 24}, notes="""
A trait is an interface: a list of methods that a type promises to provide. The crate embedded-hal defines
traits for the typical things of a microcontroller: OutputPin (set_high, set_low), StatefulOutputPin (toggle,
is_set_high), InputPin (is_low, is_high), SetDutyCycle for PWM, DelayNs for delays. The HAL of each chip
implements them - rp2040-hal for our Pico, stm32 or esp HALs for other chips. A driver written against
the traits runs on all of them.

The catch: a trait method can only be called if the trait is in scope. That is what lines 5 and 6 do. Without
line 6, toggle() in line 19 does not exist for the compiler - the real error on the right. The help line names
the use line you need; copy it.

Line 5 imports core::fmt::Write. The UART implements it, and writeln! in line 24 calls its write_str method.
So the use line is needed although Write never appears in the code.

derive in line 9 also implements traits, Clone and Copy, with code the compiler writes.

In C you would build this with a struct of function pointers; in Rust it is checked at compile time and the
calls are direct, without an indirection.
""")
lead(s, "A trait is an interface: methods a type promises. You can call them only after `use`.")
explain(s, 2.2, 2.3, [
    "embedded-hal defines the traits, each chip's HAL implements them: portable drivers",
    "`use …StatefulOutputPin` (6) makes `toggle()` (19) available",
    "`use core::fmt::Write` (5): the UART implements it, `writeln!` (24) needs it",
])
err(s, 4.6, 1.55, """!error[E0599]: no method named `toggle` found for
!              struct `Pin<I, F, P>` in the current scope
19 |         self.b.led.toggle().unwrap();
   |                    ^^^^^^ method not found
   = help: items from traits can only be used if the
           trait is in scope
?help: ... perhaps you want to import one of them
? 3 + use embedded_hal::digital::StatefulOutputPin;""", title="cargo build: line 6 commented out", size=11)
lab(s, "`set_high()`, `set_state()`, `set_duty_cycle_percent()`: all trait methods, imported in main.rs.")

# ---------------------------------------------------------------------------------
# 13  Result and unwrap
# ---------------------------------------------------------------------------------
s = concept(13, "Result and unwrap(): errors are values", {7, 19, 25}, notes="""
Rust has no exceptions, and no error codes you can forget to check. A function that can fail returns a
Result<T, E>: an enum with the two variants Ok(value) and Err(error). toggle() in line 19 returns
Result<(), Infallible> - nothing as value, an error type that can never occur. writeln! returns
Result<(), fmt::Error>.

You must decide what to do with a Result:
- .unwrap() takes the value out of Ok; on Err it panics. With panic-halt (line 7) a panic stops the Pico in an
  endless loop: everything freezes, no message.
- let _ = ...; ignores the result on purpose.
- match r { Ok(v) => ..., Err(e) => ... } handles both cases.
- ? passes the error to the caller, in functions that return a Result themselves.
If you do nothing, the compiler warns: unused Result that must be used - shown on the right, from removing
.unwrap() in line 25. A warning does not stop the build, but it points to an error you would not see.

Option<T> is the sibling: Some(value) or None. It replaces the null pointer: you cannot use the value without
checking that it is there. Peripherals::take() in board.rs returns an Option - None on the second call.

On the RP2040 the pin functions cannot fail, so unwrap() is fine there. In code that talks to a sensor over
I2C, a missing acknowledge is a real Err and needs handling.
""")
lead(s, "A function that can fail returns `Result`: `Ok(value)` or `Err(error)`. You decide what happens.")
explain(s, 2.2, 2.4, [
    "`toggle()` (19) and `writeln!` (24) return a `Result`",
    "`.unwrap()`: value from `Ok`, panic on `Err` → panic-halt (7): the Pico stops, silently",
    "`let _ = …;` ignore on purpose · `match` both cases · `?` pass the error up",
    "`Option<T>` = `Some(v)` | `None`: Rust's replacement for null",
])
err(s, 4.65, 1.5, """!warning: unused `Result` that must be used
24 | /  writeln!(self.b.uart, "{} toggles, {t:.1} s\\r",
25 | |           self.count);
   | |______________________^
   = note: this `Result` may be an `Err` variant, which
           should be handled
?help: use `let _ = ...` to ignore the resulting value""", title="cargo build: .unwrap() removed in line 25", warn=True, size=11)
lab(s, "pin functions cannot fail on the RP2040 (`Infallible`): `.unwrap()` is fine there.")

# ---------------------------------------------------------------------------------
# 14  Macros and writeln!
# ---------------------------------------------------------------------------------
s = concept(14, "Macros: writeln! and format strings", {24, 25}, notes="""
A name with an exclamation mark is a macro: at compile time it is expanded into ordinary Rust code. Why
not a function? A function has a fixed number of parameters with fixed types; writeln! takes any number of
values. And the format string is checked at compile time: a {} without a value, or a value without {}, is a
compile error, not a crash or garbage output as with printf in C.

writeln!(target, "format", values) writes the formatted text into the target - anything that implements the
trait core::fmt::Write, here the UART. It adds \\n at the end. The Wokwi serial monitor wants \\r\\n, so the
string ends with \\r.

Format: {} inserts the next value (self.count). {t} inserts the variable t directly by its name, and after the
colon comes the format: {t:.1} = one decimal place. {:5} pads to 5 characters, {:x} writes hex, {:?} the debug
form that derive(Debug) provides.

The output on the right is the real one from the Wokwi run.

Other macros you will see: println! (only with std), panic!, todo! (marks unfinished code, panics if reached),
assert!, matches!. And vec! - only with a heap, not in our no_std program.
""")
lead(s, "A name with `!` is a macro: expanded at compile time, any number of arguments, format checked.")
explain(s, 2.2, 1.7, [
    "`writeln!(target, \"format\", values)`: target implements `fmt::Write` – the UART",
    "Adds `\\n`; Wokwi wants `\\r\\n` → string ends with `\\r`",
    "Wrong number of `{}` = compile error, not garbage output as with `printf`",
])
table(s, RX, 3.95, RW, [["Format", "Output"], ["{}", "next value: self.count → 12"],
                        ["{t:.1}", "variable t, 1 decimal → 6.0"], ["{:5}  {:x}", "width 5 · hexadecimal"]],
      [1.6, 4.28], size=13, row_h=0.36, mono_cols=(0,))
code(s, RX, 5.5, RW, 0.62, "→12 toggles, 6.0 s", size=13, title=None)
lab(s, "`writeln!(self.b.uart, \"…\\r\").unwrap();` is your debugger: print what you are unsure about.")

# ---------------------------------------------------------------------------------
# 15  for, ranges, if
# ---------------------------------------------------------------------------------
s = concept(15, "for, ranges and if", {18, 34}, notes="""
for runs over an iterator - most often a range. for _ in 0..times (line 18) runs times rounds: 0..times are the
numbers 0, 1, ..., times-1, the end excluded. _ means: I do not need the number. With for i in 0..times you
would get it as i. 0..=5 includes the end. Ranges have methods: (10..=80).step_by(10) gives 10, 20, ..., 80;
(0..=70).rev().step_by(10) gives 70, 60, ..., 0. There is no C-style for (i = 0; i < n; i++).

if (line 34): no parentheses around the condition, but the braces are always required, even for one statement.
The condition must be a bool. In C, if (count) means "if count is not zero"; in Rust that is a type error -
the real error on the right. Write if count != 0.

while condition { } works as in C; loop { } is the endless loop with break. if is an expression too:
let x = if a { 1 } else { 2 };. && and || evaluate the right side only if needed: a && b calls b only if a is true -
useful to chain steps that stop at the first failure.
""")
lead(s, "`for` runs over a range or iterator. `if` needs a `bool` – no number in its place.")
explain(s, 2.2, 1.55, [
    "`for _ in 0..times` (18): `times` rounds; `_` = number not needed, `for i in …` would name it",
    "`if` (34): no `( )`, braces always, condition must be `bool`",
    "`while cond { }` as in C · `a && b`: `b` only runs if `a` is true",
])
table(s, RX, 3.8, RW, [["Range", "Values"], ["0..5", "0 1 2 3 4"], ["0..=5", "0 1 2 3 4 5"],
                       ["(10..=80).step_by(10)", "10 20 30 … 80"], ["(0..=70).rev().step_by(10)", "70 60 … 0"]],
      [3.4, 2.48], size=12, row_h=0.33, mono_cols=(0, 1))
err(s, 5.53, 0.62, """!E0308: if app.count {…} → expected `bool`, found `u32`""", title=None, size=11)
lab(s, "TODO 4a: a ramp with `step_by`, up and down with `rev()`. Task 5: `while` and `&&`.")

# ---------------------------------------------------------------------------------
# 16  Time and blocking
# ---------------------------------------------------------------------------------
s = concept(16, "Time: millis(), delay_ms() and why the click comes late", {20, 23, 33, 34}, notes="""
self.b.millis() (line 23) returns the milliseconds since reset as a u64. For a duration, store the start and
subtract later: let start = self.b.millis(); ... self.b.millis() - start.

self.b.delay_ms(half) (line 20) waits - and blocks: while it waits, the Pico does nothing else. One call of
blink() in the slow mode takes 4 x 500 ms = 2 s, and the button is read only in line 34, between two calls.
A short click during the 2 s is simply missed; a long one is noticed at the end of the round. That is the delay
you saw in the serial output: the button was pressed after "8 toggles", the round to 12 was still slow, the
switch came after it.

The fix is to never wait long in one piece: wait 1 ms, check the button, repeat until the time is over. Then a
click is noticed within a millisecond. This is exactly task 5 of the lab: wait_ms(ms), which polls the button
while it waits, so that the robot can be stopped at any time.

Debouncing (task 2) works with the same clock: a change of the button only counts if the last change is longer
than 30 ms ago.
""")
lead(s, "`delay_ms()` blocks: while it waits, the button is not read. `millis()` measures time.")
explain(s, 2.2, 1.45, [
    "`millis()` (23): ms since reset, `u64`; duration = now − start",
    "`delay_ms(half)` (20): one slow round = 4 × 500 ms = 2 s without looking at the button",
    "The button is read only in line 34, between two rounds",
])
text(s, RX, 3.75, RW, 0.3, "delay_ms(500) × 4: blind for 2 s", size=12, color=GRAY)
b = box(s, RX, 4.05, RW, 0.42, fill=LIGHTGRAY, radius=0.1)
shape_text(b, "delay … button not read …", size=12, color=TEXT)
text(s, RX, 4.55, RW, 0.3, "poll every ms: the click is seen at once", size=12, color=GRAY)
for i in range(19):
    box(s, RX + i * 0.31, 4.85, 0.25, 0.42, fill=CYAN if i != 12 else RED, radius=0.15)
text(s, RX + 12 * 0.31 - 0.6, 5.3, 1.5, 0.3, "click!", size=12, bold=True, color=RED, align=PP_ALIGN.CENTER)
code(s, RX, 5.62, RW, 0.55, "8 toggles ← button · 12 toggles, 6.0 s · 16 toggles, 6.4 s", size=11, lang="out")
lab(s, "task 5: `wait_ms(ms)` waits in 1-ms steps and checks the button each time.")

# =================================================================================
# Section: the code
# =================================================================================
section("Part 2: The Frame", "board.rs, main.rs and your TODOs", [(1, "board.rs: given"), (2, "main.rs: yours"),
        (3, "Compiler messages"), (4, "Cheat sheet C → Rust")],
        notes="Now the tour through the two source files: what you get, what you write, and how to read the compiler.")

# =================================================================================
# 15  board.rs
# =================================================================================
s = content_slide("board.rs: the hardware, ready to use", notes="""
board.rs is given; you do not need to change it, but it is worth one look. Board::init() runs once at
the start of main(). Peripherals::take() hands out all registers exactly once - a second call would
return None, unwrap would panic. So no two parts of the program can configure the same peripheral.

Then: clocks to 125 MHz, the microsecond timer, the pins, UART0 with 115200 baud on GP0/GP1, and PWM
slice 1 at 1 kHz: GP18 is its channel A (ENA, left motor), GP19 channel B (ENB, right motor).

Type state: in rp2040-hal each pin has its own type, and its mode is part of the type: into_push_pull_output()
returns a pin of type "output". Calling is_low() on an output, or set_high() on an input, does not compile.
into_dyn_pin() turns the pin number into a run-time value, so that in1 ... in4 all have the same type
OutPin and fit into the same match.

The table: the fields of Board you use in main.rs, with the H-bridge logic.
""")
steps_ = [("Peripherals::\ntake()", "registers, once"), ("init_clocks_\nand_plls()", "125 MHz"), ("Timer::new", "µs counter"),
          ("Pins::new", "GP0 … GP28"), ("UartPeripheral", "115 200 Bd, GP0/1"), ("pwm1", "1 kHz, GP18/19")]
for i, (h, d) in enumerate(steps_):
    x = 0.6 + i * 2.05
    b = box(s, x, 1.55, 1.88, 0.8, fill=VIOLET if i % 2 == 0 else CYAN_DARK, radius=0.1)
    shape_text(b, h, size=10.5, color=WHITE, bold=True, font=MONO)
    text(s, x, 2.4, 1.88, 0.35, d, size=12, color=GRAY, align=PP_ALIGN.CENTER)
    if i < len(steps_) - 1:
        line(s, x + 1.89, 1.95, x + 2.04, 1.95, color=GRAY, width=1.5, arrow=True)
table(s, 0.6, 3.0, 7.3, [["Field", "Pin", "Use"],
                         ["self.b.led", "GP7", "LED, high = on"],
                         ["self.b.button_down()", "GP5", "true = pressed (raw, bouncing)"],
                         ["self.b.in1 / in2", "GP17 / 16", "left: 1 0 fwd, 0 1 back, 0 0 brake"],
                         ["self.b.in3 / in4", "GP20 / 21", "right: same"],
                         ["self.b.pwm.channel_a", "GP18 ENA", "left speed: duty 0 … 100 %"],
                         ["self.b.pwm.channel_b", "GP19 ENB", "right speed"],
                         ["self.b.uart", "GP0 / 1", "writeln!(self.b.uart, …)"],
                         ["self.b.millis()", "timer", "ms since start; delay_ms() waits"]],
      [3.0, 1.35, 2.95], size=12, row_h=0.41, mono_cols=(0,))
code(s, 8.2, 3.0, 4.53, 2.3, """let led = pins.gpio7
    .into_push_pull_output()  // type: output
    .into_dyn_pin();          // type: OutPin
led.is_low();    // does not compile""", size=12, title="type state: the mode is in the type")
card(s, 8.2, 5.5, 4.53, 1.25, "Below 12 % duty", "the motor does not turn (friction)", size=14)

# =================================================================================
# 16  Tour of main.rs
# =================================================================================
s = content_slide("Tour of main.rs: what is given, what is yours", notes="""
main.rs from top to bottom. Given: the attributes, the use lines, TASK, enum Side, struct App (with a
TODO for your fields), stop(), and main() with the loop. Your part: the methods with numbered TODO
comments. Each TODO comment names the methods you need - read them, they are part of the task.

Order of work: start with task 2 (button and LED) to get used to build and run, then task 1 (motor),
which you test in tasks 3 and 4, and finally task 5, which changes 3 and 4.

The line #![allow(unused_variables, ...)] silences the warnings of the empty frame. Remove it at the end:
then the compiler shows you fields or variables you forgot to use.

Right: which concepts of Part 1 each task needs (the numbers of the concept slides).
""")
blocks = [("#![no_std] #![no_main] · use … · const TASK", "given", LIGHTGRAY, TEXT, 0.45),
          ("enum Side · struct App { b: Board, … }", "TODO 2a", LIGHTGRAY, TEXT, 0.45),
          ("Task 1  motor(side, speed)", "TODO 1a-c", VIOLET, WHITE, 0.5),
          ("stop()", "given", LIGHTGRAY, TEXT, 0.4),
          ("Task 2  button_clicked(), task2()", "TODO 2a-c", VIOLET, WHITE, 0.5),
          ("Task 5  wait_ms(ms)", "TODO 5a-b", VIOLET, WHITE, 0.5),
          ("Task 3  task3()", "TODO 3", VIOLET, WHITE, 0.5),
          ("Task 4  ramp(dir), task4()", "TODO 4a-c", VIOLET, WHITE, 0.5),
          ("#[entry] fn main() -> ! { … loop { match TASK … } }", "given", LIGHTGRAY, TEXT, 0.45)]
y = 1.5
for lab, tag, fill, fc, h in blocks:
    b = box(s, 0.6, y, 7.3, h, fill=fill, radius=0.12)
    shape_text(b, lab, size=12 if fill != VIOLET else 15, color=fc, bold=fill == VIOLET, align=PP_ALIGN.LEFT,
               font=MONO if fill != VIOLET else FONT)
    text(s, 8.0, y, 1.3, h, tag, size=13, color=GRAY if tag == "given" else VIOLET, bold=tag != "given",
         anchor=MSO_ANCHOR.MIDDLE)
    y += h + 0.08
table(s, 9.45, 1.5, 3.28, [["Task", "Concepts"], ["1", "4, 5, 6, 7, 9, 12, 13"], ["2", "4, 8, 9, 15, 16"],
                           ["3", "9, 14, 16"], ["4", "5, 15, 16"], ["5", "5, 15, 16"]],
      [0.9, 2.38], size=15, row_h=0.5)
text(s, 9.45, 4.65, 3.28, 2.0, "Set const TASK to the task you work on. Remove #![allow(…)] when you are done.", size=14, color=GRAY)

# =================================================================================
# 17  Compiler messages
# =================================================================================
s = content_slide("Reading compiler messages", notes="""
The messages you will most likely see in this lab, all from the concept slides before. Read a message from the
top: the code (E0308 ...), the sentence, then the arrow --> with file:line:column, then the underlined
code, then help. The help line is often the exact fix.

rustc --explain E0499 prints a long explanation with examples. In VS Code, rust-analyzer shows the same
messages as red underlines while you type - hover over them.

Start at the FIRST error: later ones are often consequences of it.
""")
table(s, 0.6, 1.5, 12.13, [["Message", "Typical cause in the lab", "Fix"],
                           ["E0384 cannot assign twice to immutable", "let without mut", "let mut …"],
                           ["E0308 mismatched types", "u64 compared with u32, i32 passed as u8", "as u64, as u8 (after clamp)"],
                           ["E0277 cannot divide u64 by {float}", "arithmetic with mixed types", "x as f32"],
                           ["E0599 no method named …", "trait not imported", "the use line the help names"],
                           ["E0594 / E0596 … behind a & reference", "method with &self changes a field", "&mut self"],
                           ["E0382 use of moved value", "non-Copy value passed twice", "derive Copy, or borrow &"],
                           ["E0499 / E0502 cannot borrow …", "reference kept across a self.… call", "use the field directly"],
                           ["E0004 non-exhaustive patterns", "match without all cases", "add the arm or _ => …"],
                           ["E0063 missing field in initializer", "new App field without initial value", "add it in App { … }"],
                           ["warning: unused Result", "writeln!/set_high without unwrap", ".unwrap() or let _ ="]],
      [4.4, 4.4, 3.33], size=12.5, row_h=0.37, mono_cols=())
code(s, 0.6, 6.05, 6.0, 0.85, """$ rustc --explain E0499""", size=15, title="long explanation with examples")
text(s, 6.9, 6.05, 5.83, 0.85, "Start with the first error. rust-analyzer shows the same messages in VS Code while you type.", size=15, color=GRAY)

# =================================================================================
# 18  Cheat sheet
# =================================================================================
s = content_slide("Cheat sheet: C → Rust", notes="""
One table to keep open during the lab. Everything on it appeared on the slides before.
""")
table(s, 0.6, 1.5, 12.13, [["", "C (Arduino)", "Rust (this frame)"],
                           ["variable", "int speed = 50;", "let mut speed: i32 = 50;"],
                           ["constant", "const int TASK = 2;", "const TASK: u8 = 2;"],
                           ["cast", "(uint8_t) x", "x as u8"],
                           ["global state", "static bool last;", "field in struct App, self.last"],
                           ["switch", "switch (s) { case LEFT: … break; }", "match s { Side::Left => … }"],
                           ["pointer param.", "void f(struct App *a)", "fn f(&mut self)  /  &x, &mut x"],
                           ["loop", "for (i = 10; i <= 80; i += 10)", "for i in (10..=80).step_by(10)"],
                           ["output", 'printf("%d ms\\n", t);', 'writeln!(self.b.uart, "{} ms\\r", t).unwrap();'],
                           ["GPIO", "digitalWrite(7, HIGH);", "self.b.led.set_high().unwrap();"],
                           ["PWM", "analogWrite(18, 128);", "self.b.pwm.channel_a.set_duty_cycle_percent(50)"],
                           ["time", "millis()  delay(500);", "self.b.millis()  self.b.delay_ms(500);"]],
      [2.0, 4.3, 5.83], size=14, row_h=0.43, mono_cols=(1, 2))

# =================================================================================
# 19  Your turn
# =================================================================================
s = dark_slide(notes="""
Start with task 2: it needs only the button and the LED and gets you used to build, start, read
the serial monitor. Then the motor driver: test it with a one-line task, e.g. self.motor(Side::Left, 50)
in task3, and watch L on the ET1 display before you write the sequences.

How to check each task is in the task sheet ("Done when" boxes) and in README.md.
""")
text(s, 0.9, 0.8, 11, 1.0, "Your turn", size=48, bold=True, color=WHITE)
text(s, 0.9, 1.75, 11, 0.6, "Lab/2-programming/rust/src/main.rs · task sheet: Lab_2_Programming.pdf", size=18,
     color=RGBColor(0x99, 0xDD, 0xFD), font=MONO)
steps = [("2", "Button + LED", "edge detection,\n30 ms debounce"), ("1", "motor()", "clamp, match,\nPWM duty"),
         ("3", "Turning", "two circles,\n20 s"), ("4", "Ramp + trim", "D ends at 0.00"), ("5", "Emergency stop", "a click stops ET1")]
for i, (n, h, d) in enumerate(steps):
    x = 0.9 + i * 2.38
    c = box(s, x, 2.9, 0.75, 0.75, fill=CYAN, shape=MSO_SHAPE.OVAL)
    shape_text(c, n, size=22, color=WHITE, bold=True)
    text(s, x, 3.85, 2.2, 0.45, h, size=19, bold=True, color=WHITE)
    text(s, x, 4.3, 2.2, 0.9, d, size=15, color=VIOLET_LIGHT)
    if i < len(steps) - 1:
        line(s, x + 0.85, 3.275, x + 2.3, 3.275, color=VIOLET_LIGHT, width=1.5, arrow=True)
tips = [("cargo check", " while you write: fast feedback."), ("Read the first error", " - the help line is often the fix."),
        ("writeln!() everything", " you are not sure about.")]
text(s, 0.9, 5.55, 11.5, 1.0, [[(a, {"bold": True, "color": WHITE}), (b, {"color": RGBColor(0x99, 0xDD, 0xFD)})] for a, b in tips],
     size=16, space_after=2)
footer(s, dark=True)

prs.save(OUT)
print("wrote", OUT, "slides:", slide_no)
