"""Rust introduction for lab task 2 (ET1 robot, H-bridge).

A 15-20 minute introduction to the Rust frame of lab task 2
(Lab/2-programming/rust): the toolchain and the commands, the Rust concepts
the TODOs need, and a tour of main.rs and board.rs, without giving away the
solutions. Editable PPTX built with python-pptx, with speaker notes. Every
code line on the slides was compiled with rustc 1.99 for thumbv6m-none-eabi
inside the frame; the compiler messages shown are the real ones (shortened).
The helpers are the same as in lab2_micropython_intro.py.

    make lab2-rust-intro    (= python tools/lab2_rust_intro.py [out.pptx])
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
    text(slide, 0.6, SH - 0.45, 8, 0.3, "Embedded Computing · Lab 2 · Rust in 20 minutes",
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
Goal of these 15-20 minutes: you can read main.rs of lab task 2, know the few commands you need,
and know which Rust concept each TODO needs. You have seen C; Rust is new.

The slides follow the frame in Lab/2-programming/rust. Every code line on the slides was compiled
for the Pico (thumbv6m-none-eabi) inside this frame, and the compiler messages are the real ones,
only shortened.
""")
box(s, 0.9, 0.8, 3.3, 1.05, fill=WHITE, radius=0.12)
s.shapes.add_picture(str(LOGO), Inches(1.1), Inches(0.98), height=Inches(0.7))
text(s, 0.9, 2.45, 9.5, 1.2, "Rust in 20 Minutes", size=54, bold=True, color=WHITE)
text(s, 0.9, 3.55, 9.5, 0.8, "Commands, concepts and code of the ET1 robot frame",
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

Timing: about 4 minutes toolchain, 10 minutes concepts, 4 minutes tour through board.rs and main.rs,
then the errors and the cheat sheet as a reference for the lab.
""")
card(s, 0.6, 1.6, 3.85, 2.9, "Build and run", "rustup, cargo build --release, Wokwi: Start Simulator. Know which file Wokwi loads.", icon="1")
card(s, 4.74, 1.6, 3.85, 2.9, "Read main.rs", "struct App, enum Side, match, traits, Result: the ten concepts behind the TODOs.", icon="2")
card(s, 8.88, 1.6, 3.85, 2.9, "Understand the compiler", "Most mistakes stop the build. The message says where, why and often how to fix it.", icon="3")
steps = [("Toolchain", "rustup, cargo,\nproject files", 4), ("Concepts", "ten Rust concepts\nwith ET1 code", 10),
         ("Tour", "board.rs, main.rs,\nyour TODOs", 4), ("Reference", "errors,\ncheat sheet", 2)]
x = 0.6
for i, (h, d, m) in enumerate(steps):
    w_ = 12.13 * m / 20
    b = box(s, x, 5.0, w_ - 0.08, 0.5, fill=VIOLET if i % 2 == 0 else CYAN, radius=0.2)
    shape_text(b, f"{h} · {m} min" if m > 2 else f"{h}", size=14, color=WHITE, bold=True)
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
# Section: concepts
# =================================================================================
section("Part 1: Concepts", "Ten things the TODOs need", [(1, "no_std, #[entry], loop"), (2, "let and mut"),
        (3, "Types and as"), (4, "struct, impl, &mut self"), (5, "Borrowing"), (6, "enum and match"),
        (7, "Traits and use"), (8, "Result and unwrap"), (9, "if, while, for, ranges"), (10, "writeln! and time")],
        notes="Ten concepts, each with a piece of the ET1 frame. The circled numbers come back on the tour slide: which task needs which concept.")

# =================================================================================
# 5  no_std / entry
# =================================================================================
s = content_slide("A program without an operating system", 1, notes="""
The first lines of main.rs. #![no_std]: no standard library, because std needs an operating system
for files, threads, heap and println!. What remains is core: numbers, Option, Result, iterators,
formatting. #![no_main]: there is no normal main that an OS calls.

Instead cortex-m-rt provides the reset handler. After reset it initialises RAM (copies .data, zeroes .bss)
and jumps into the function marked #[entry].

The return type ! ("never") means: this function never returns. The compiler checks that: without the
endless loop at the end the build fails. Where would a microcontroller program return to?

Attributes: #![...] with ! applies to the whole crate, #[...] to the next item.
""")
code(s, 0.6, 1.55, 7.4, 5.0, """#![no_std]       // no standard library: only core
#![no_main]      // no normal main(): cortex-m-rt starts us

use panic_halt as _;   // a panic stops the Pico
use rp_pico::entry;    // the #[entry] attribute

#[entry]
fn main() -> ! {       // ! = never returns
    let mut app = App { b: Board::init() };
    app.stop();
    loop {             // endless loop: the whole firmware
        match TASK { 2 => app.task2(), _ => {} }
        app.b.delay_ms(1);
    }
}""", size=15, highlight={7, 8, 11}, title="main.rs (shortened)")
flowc = [("Reset", LIGHTGRAY, TEXT), ("cortex-m-rt:\nRAM init", CYAN_TINT, CYAN_DARK), ("#[entry] main()", VIOLET, WHITE),
         ("Board::init()", VIOLET_TINT, VIOLET), ("loop { … }", VIOLET, WHITE)]
y = 1.55
for h, f, fc in flowc:
    b = box(s, 8.5, y, 4.23, 0.72, fill=f, radius=0.12)
    shape_text(b, h, size=15, color=fc, bold=True)
    if y > 1.6:
        pass
    y += 0.97
    if h != "loop { … }":
        line(s, 10.615, y - 0.25, 10.615, y - 0.02, color=GRAY, width=2, arrow=True)
text(s, 8.5, 6.4, 4.23, 0.5, "#![…] applies to the crate, #[…] to the next item", size=12, color=GRAY)

# =================================================================================
# 6  let and mut
# =================================================================================
s = content_slide("Variables: immutable unless you say mut", 2, notes="""
let creates a variable. By default it cannot be changed. That is the opposite of C, where you add const;
in Rust you add mut when a variable must change. The compiler error on the right is the real one:
it shows the first assignment, the second one and the fix.

Shadowing: a new let with the same name creates a NEW variable that hides the old one. Useful when a
value is cleaned up step by step - for example a parameter that you limit to a range; after that line the
old, unlimited value cannot be used by mistake any more. TODO 1a asks for exactly this.

const is a constant known at compile time, with a type and in capitals: TASK in main.rs.
""")
code(s, 0.6, 1.55, 6.2, 3.3, """const TASK: u8 = 2;      // compile time, type required

let start = self.b.millis(); // immutable
let mut count = 0;           // may change
count += 1;

let raw = 150;
let raw = raw.min(100);      // shadowing: new raw""", size=15, highlight={3, 4, 8})
code(s, 7.1, 1.55, 5.63, 3.3, """!error[E0384]: cannot assign twice to
!   immutable variable `speed`
118 |  let speed = 50;
    |      ----- first assignment
119 |  speed = 60;
    |  ^^^^^^^^^^ cannot assign twice
?help: consider making this binding mutable
?118 |  let mut speed = 50;""", size=13, lang="out", fill=RGBColor(0xFB, 0xEE, 0xEE), title="cargo build")
card(s, 0.6, 5.1, 3.9, 1.65, "let", "immutable: the compiler guarantees it never changes", size=14)
card(s, 4.72, 5.1, 3.9, 1.65, "let mut", "may change: counters, states, the App itself", size=14)
card(s, 8.83, 5.1, 3.9, 1.65, "shadowing", "let x = f(x); hides the old x: no mistakes with it later", size=14)

# =================================================================================
# 7  Types and conversion
# =================================================================================
s = content_slide("Types: exact sizes, no hidden conversions", 3, notes="""
Integer types say their size and sign in the name: u8 is unsigned 8 bit, i32 signed 32 bit. In the frame
each type has a reason: the speed is i32 because it can be negative, set_duty_cycle_percent wants a u8,
millis() returns u64 because a 64-bit microsecond counter never overflows, delay times are u32.

Rust never converts implicitly - not even u32 to u64, which would be safe. The error on the right is what
you get in TODO 5a if you compare millis() with ms. The compiler even proposes the fix.

as converts explicitly. Careful: as truncates and wraps silently: 300 as u8 is 44, -1 as u8 is 255. So limit
the value first, then convert. Numbers have methods: clamp, abs, unsigned_abs, min, max.
Literals can carry a type: 10_u8, 1.0_f32. The underscore is only a separator, 115_200 = 115200.
""")
table(s, 0.6, 1.55, 6.4, [["Type", "Range", "In the frame"],
                          ["u8", "0 … 255", "duty cycle in %, TASK"],
                          ["i32", "±2.1 · 10⁹", "speed −100 … +100"],
                          ["u32", "0 … 4.3 · 10⁹", "ms for delay_ms()"],
                          ["u64", "0 … 1.8 · 10¹⁹", "self.b.millis()"],
                          ["f32", "float, 32 bit", "trim factor"],
                          ["bool", "true / false", "button_down()"]],
      [1.2, 2.2, 3.0], size=14, row_h=0.45, mono_cols=(0,))
code(s, 7.3, 1.55, 5.43, 2.5, """!error[E0308]: mismatched types
120 | while self.b.millis() - start < ms {}
    |       ----------------------   ^^
    |  expected because this is `u64`
    |              expected `u64`, found `u32`
?help: ... ms.into()""", size=12, lang="out", fill=RGBColor(0xFB, 0xEE, 0xEE), title="cargo build")
code(s, 7.3, 4.25, 5.43, 2.55, """let x: i32 = -150;
let p = x.clamp(-100, 100);   // -100
let u = p.unsigned_abs();     // 100_u32
let d = u as u8;              // explicit
let t = (60 as f32 * 1.1) as i32; // 66
// careful: 300 as u8 == 44""", size=14, title="conversions")
text(s, 0.6, 5.0, 6.4, 1.6, [[("as ", {"font": MONO, "bold": True, "color": VIOLET}),
                              ("converts explicitly - and cuts off silently. ", {}),
                              ("Limit first, then convert.", {"bold": True})],
                             [("u64 – u32 ", {"font": MONO}), ("does not compile: convert one side with ", {}),
                              ("as u64", {"font": MONO, "bold": True}), (" or ", {}), (".into()", {"font": MONO, "bold": True})]],
     size=16, space_after=8)

# =================================================================================
# 8  struct and impl
# =================================================================================
s = content_slide("struct App: the state instead of global variables", 4, notes="""
In C you keep the state of button_clicked in a static or global variable. Rust has no unprotected global
mutable variables (a static mut needs unsafe), because an interrupt or a second core could change it at
the same time. So the frame puts all state into one struct App.

struct declares the fields with their types. impl App { ... } holds the functions that belong to App:
the methods. Their first parameter is self: &self to read, &mut self to change. Inside, you reach the
fields with self.: self.b is the Board, self.b.led the LED pin.

TODO 2a: add fields to App for the previous button state and the time of the last change, and give them
initial values where App is created in main(). Every field must get a value there - the compiler refuses
a struct with a missing field (E0063).
""")
code(s, 0.6, 1.55, 6.6, 4.9, """struct App {
    b: Board,          // the hardware from board.rs
    // TODO 2a: your fields, e.g.  name: bool,
}

impl App {
    fn motor(&mut self, side: Side, speed: i32) {
        // ... self.b.in1, self.b.pwm ...
    }
    fn stop(&mut self) {
        self.motor(Side::Left, 0);   // method call
        self.motor(Side::Right, 0);
    }
}""", size=15, highlight={1, 6, 7})
code(s, 7.5, 1.55, 5.23, 1.75, """let mut app = App {
    b: Board::init(),
    // TODO 2a: initial values
};""", size=15, title="in main(): every field needs a value")
table(s, 7.5, 3.55, 5.23, [["Parameter", "Meaning"],
                           ["&self", "method may read the fields"],
                           ["&mut self", "method may change them"],
                           ["self.b.led", "field b, its field led"]],
      [1.9, 3.33], size=14, row_h=0.46, mono_cols=(0,))
text(s, 7.5, 5.55, 5.23, 1.0, "All TODO methods take &mut self: they switch pins, so they change the App.", size=15, color=GRAY)

# =================================================================================
# 9  Borrowing
# =================================================================================
s = content_slide("Borrowing: one writer at a time", 5, notes="""
The core rule of Rust: a value has one owner. Others may borrow it: either any number of readers (&)
OR exactly one writer (&mut) at the same time - never both. The compiler checks this before the program
runs, so there are no dangling pointers and no data races. This is the E0502 example from the lecture
chapter Programming.

In the lab you meet it like this: you keep a &mut reference to a field (here the LED) and then call a
method with &mut self while the reference is still used. self.stop() could change the LED as well, so the
compiler refuses. The fix is almost always: use the field directly where you need it, e.g.
self.b.led.toggle() after self.stop(), instead of keeping a reference across another call.

Moving: Board::init() can be called only once - Peripherals::take() hands out the registers only once.
The Board then belongs to App, and you reach it only through self.b.
""")
code(s, 0.6, 1.55, 6.7, 2.25, """let led = &mut self.b.led;  // borrow 1: &mut
self.stop();                // borrow 2: &mut self
led.toggle().unwrap();      // borrow 1 used again""", size=15, title="does not compile", fill=RGBColor(0xFB, 0xEE, 0xEE))
code(s, 0.6, 4.0, 6.7, 2.7, """!error[E0499]: cannot borrow `*self` as mutable
!   more than once at a time
118 | let led = &mut self.b.led;
    |           --------------- first mutable borrow
119 | self.stop();
    | ^^^^ second mutable borrow occurs here
120 | led.toggle().unwrap();
    | --- first borrow later used here""", size=13, lang="out", fill=RGBColor(0xFB, 0xEE, 0xEE), title="cargo build")
card(s, 7.6, 1.55, 5.13, 2.45, "The rule", ["many readers  &T", "or one writer  &mut T", "never both at the same time"], size=16, icon="!")
code(s, 7.6, 4.2, 5.13, 1.35, """self.stop();
self.b.led.toggle().unwrap(); // fine""", size=14, title="fix: use the field where you need it")
text(s, 7.6, 5.75, 5.13, 1.0, "Checked at compile time: no dangling pointers, no data races, no run-time cost.", size=14, color=GRAY)

# =================================================================================
# 10  enum and match
# =================================================================================
s = content_slide("enum Side and match: every case handled", 6, notes="""
An enum is a type with a fixed set of values. Side has exactly two: Side::Left and Side::Right.
motor(Side::Left, 50) is easier to read than motor(0, 50), and the compiler refuses a plain number.

match compares a value with patterns, one arm per case, written pattern => expression. match must be
exhaustive: if you forget Side::Right, the build fails with E0004 and names the missing case. In motor()
you use a match on side to select in1/in2 or in3/in4 and channel_a or channel_b (TODO 1b, 1c).

match on numbers, like on TASK in main(), needs the catch-all _ because a u8 has 256 values.
match is an expression: it has a value, so you can write let x = match ... { ... };

derive(Clone, Copy, PartialEq) lets the compiler generate: copying a Side like a number, and ==.
""")
code(s, 0.6, 1.55, 6.2, 2.4, """#[derive(Clone, Copy, PartialEq)]
enum Side {
    Left,
    Right,
}""", size=15)
code(s, 0.6, 4.15, 6.2, 2.6, """match side {
    Side::Left => { /* in1, in2, channel_a */ }
    Side::Right => { /* in3, in4, channel_b */ }
}
match TASK { 2 => app.task2(), 3 => app.task3(),
             _ => {} }      // _ = every other value""", size=14, highlight={1, 2, 3})
code(s, 7.1, 1.55, 5.63, 2.6, """!error[E0004]: non-exhaustive patterns:
!   `Side::Right` not covered
119 | match side { Side::Left => {} }
    |       ^^^^ pattern `Side::Right`
    |            not covered
?help: ... Side::Right => todo!()""", size=13, lang="out", fill=RGBColor(0xFB, 0xEE, 0xEE), title="cargo build")
card(s, 7.1, 4.4, 5.63, 2.35, "match vs. switch in C", ["no break, no fall-through", "must cover every case", "is an expression: let x = match …"], size=15)

# =================================================================================
# 11  Traits and use
# =================================================================================
s = content_slide("Traits: methods you must bring into scope", 7, notes="""
A trait is an interface: a set of methods that a type promises to have. embedded-hal defines the traits
OutputPin (set_high, set_low, set_state), StatefulOutputPin (toggle, is_set_high), InputPin (is_low) and
SetDutyCycle (set_duty_cycle_percent). The rp2040 HAL implements them for its pins and PWM channels.

Trait methods can only be called if the trait is imported with use. That is why main.rs has the use lines
at the top. If one is missing, you get E0599 "no method named set_high" - and the compiler names the trait
you need to import. The frame already imports all you need.

writeln! works on the UART because the UART implements core::fmt::Write - also a trait.
""")
table(s, 0.6, 1.55, 7.0, [["Trait (use …)", "Methods", "On"],
                          ["digital::OutputPin", "set_high() set_low() set_state()", "led, in1 … in4"],
                          ["digital::StatefulOutputPin", "toggle() is_set_high()", "led"],
                          ["digital::InputPin", "is_low() is_high()", "button (board.rs)"],
                          ["pwm::SetDutyCycle", "set_duty_cycle_percent(u8)", "pwm.channel_a / _b"],
                          ["core::fmt::Write", "used by writeln!()", "uart"]],
      [2.75, 2.75, 1.5], size=11, row_h=0.5, mono_cols=(0, 1))
code(s, 0.6, 4.75, 7.0, 2.0, """use embedded_hal::digital::{OutputPin, StatefulOutputPin};
use embedded_hal::pwm::SetDutyCycle;
use core::fmt::Write;""", size=14, title="main.rs: already there")
code(s, 7.9, 1.55, 4.83, 3.6, """!error[E0599]: no method named
!  `set_high` found for struct `Pin`
!  in the current scope
118 | self.b.led.set_high();
    |            ^^^^^^^^
= help: items from traits can only be
  used if the trait is in scope
?+ use embedded_hal::digital::OutputPin;""", size=12, lang="out", fill=RGBColor(0xFB, 0xEE, 0xEE), title="without the use line")
text(s, 7.9, 5.4, 4.83, 1.3, "A trait is an interface. embedded-hal's traits are the same on every chip: your motor() would run on an STM32 as well.", size=14, color=GRAY)

# =================================================================================
# 12  Result and unwrap
# =================================================================================
s = content_slide("Result: errors are values", 8, notes="""
Rust has no exceptions and no error codes that you can ignore by accident. A function that can fail
returns Result<T, E>: either Ok(value) or Err(error). The pin methods and writeln! return a Result.

unwrap() takes the value out of Ok - and panics on Err. With panic-halt a panic stops the Pico in an
endless loop: the robot freezes, no message. On the RP2040 setting a pin cannot fail (the error type is
Infallible), so unwrap() is fine there. let _ = ... says "I ignore this result on purpose".

If you neither use nor ignore a Result, the compiler warns: unused Result that must be used. A warning
does not stop the build, but take it seriously.

Option<T> is the sibling: Some(value) or None - Rust has no null. In the frame it appears once:
UartConfig::new(..., None, ...) means "no parity".
""")
code(s, 0.6, 1.55, 6.4, 2.65, """writeln!(self.b.uart, "LED on\\r").unwrap();
self.b.in1.set_high().unwrap();
let _ = self.b.in2.set_low();    // ignore on purpose

// Result<T, E> = Ok(value) or Err(error)
// Option<T>    = Some(value) or None""", size=15, highlight={1, 3})
code(s, 7.3, 1.55, 5.43, 2.65, """!warning: unused `Result` that must be used
118 | writeln!(self.b.uart, "LED on\\r");
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
?help: use `let _ = ...` to ignore the
?resulting value""", size=12, lang="out", fill=RGBColor(0xFF, 0xF6, 0xE5), title="cargo build: warning")
flow = [("call", "set_high()", VIOLET_TINT, VIOLET), ("Ok(())", "go on", CYAN_TINT, CYAN_DARK),
        ("Err(e)", "unwrap() panics", RGBColor(0xFB, 0xEE, 0xEE), RED), ("panic-halt", "Pico stops,\nno message", LIGHTGRAY, TEXT)]
pos = [(0.6, 4.65), (4.0, 4.45), (4.0, 5.7), (7.4, 5.7)]
for (h, d, f, col), (x, y) in zip(flow, pos):
    b = box(s, x, y, 2.9, 1.0, fill=f, radius=0.12)
    shape_text(b, h + "\n" + d, size=14, color=col, bold=False)
line(s, 3.5, 5.15, 4.0, 4.95, color=GRAY, width=2, arrow=True)
line(s, 3.5, 5.15, 4.0, 6.2, color=GRAY, width=2, arrow=True)
line(s, 6.9, 6.2, 7.4, 6.2, color=GRAY, width=2, arrow=True)
text(s, 10.5, 4.6, 2.23, 2.2, "On the RP2040 pins cannot fail: unwrap() is fine. Elsewhere: handle Err.", size=13, color=GRAY)

# =================================================================================
# 13  Control flow and ranges
# =================================================================================
s = content_slide("if, while, loop, for: and ranges", 9, notes="""
if needs no parentheses but always braces, and the condition must be a bool: if speed { } with an
integer does not compile (no "non-zero is true" as in C). if is an expression, so
let x = if a { 1 } else { 2 }; works.

while as in C, loop is the endless loop, break leaves it. for runs over an iterator, most often a range:
0..5 is 0 to 4 (end excluded), 0..=5 includes the 5. Ranges have methods: step_by(10) takes every tenth,
rev() runs backwards. The values on the right are what rustc produces for these ranges; they are the ranges
the hint for TODO 4a gives you.

&& and || evaluate the right side only if needed. With a function that returns bool you can chain steps
that stop at the first false (TODO 5b). return leaves a function early, also from inside a loop.
""")
code(s, 0.6, 1.55, 6.4, 5.2, """if self.b.button_down() {       // no ( ), bool only
    // ...
} else if speed < 0 {
    // ...
}

while self.b.millis() - start < 500 { /* poll */ }

for p in (10..=80).step_by(10) { /* 10 20 … 80 */ }
for p in (0..=70).rev().step_by(10) { /* 70 … 0 */ }

if !self.step_a() { return; }    // stop early
let ok = self.step_a() && self.step_b(); // b only if a""", size=14, highlight={9, 10})
table(s, 7.3, 1.55, 5.43, [["Range", "Values"],
                           ["0..5", "0 1 2 3 4"],
                           ["0..=5", "0 1 2 3 4 5"],
                           ["(10..=80).step_by(10)", "10 20 30 … 80"],
                           ["(0..=70).rev().step_by(10)", "70 60 50 … 0"]],
      [3.55, 1.88], size=13, row_h=0.5, mono_cols=(0, 1))
card(s, 7.3, 4.3, 5.43, 2.45, "Different from C", ["if x { } needs a bool: no if (count)", "for only over ranges/iterators", "a && b: b runs only if a is true"], size=15)

# =================================================================================
# 14  Output and time
# =================================================================================
s = content_slide("Output and time: writeln!, millis(), delay_ms()", 10, notes="""
Output: there is no println! without std. writeln! writes formatted text into anything that implements
core::fmt::Write, here the UART. {} inserts a value, {name} a variable of the same name directly,
{:5} pads to 5 characters. The Wokwi serial monitor wants \\r\\n at the end of a line: writeln! adds the \\n,
so end your text with \\r.

Time: self.b.millis() gives the milliseconds since start as u64. For a duration save the start and
subtract. delay_ms blocks: nothing else happens, the button is not read. That is fine for tasks 3 and 4,
and exactly the problem task 5 solves: a wait that polls the button every millisecond.

The main loop calls the task function about every millisecond. While a task only waits for a click it
must return at once, so that the loop keeps polling.
""")
code(s, 0.6, 1.55, 6.6, 2.9, """let start = self.b.millis();       // u64, ms
self.b.delay_ms(500);              // blocks 0.5 s
let dt = self.b.millis() - start;
writeln!(self.b.uart, "took {} ms\\r", dt).unwrap();
writeln!(self.b.uart, "ET1 ready, task {TASK}\\r").unwrap();
→took 500 ms
→ET1 ready, task 2""", size=14, highlight={4})
table(s, 0.6, 4.7, 6.6, [["Format", "Output"], ["{}", "value"], ["{TASK}", "variable directly"], ["{:5}", "padded to 5 characters"]],
      [2.0, 4.6], size=14, row_h=0.45, mono_cols=(0,))
# timeline: blocking vs polling
text(s, 7.6, 1.55, 5.1, 0.4, "Waiting 10 s while ET1 drives", size=17, bold=True, color=VIOLET)
text(s, 7.6, 2.1, 5.1, 0.35, "delay_ms(10_000): blind", size=14, color=GRAY)
b = box(s, 7.6, 2.5, 5.1, 0.55, fill=LIGHTGRAY, radius=0.1)
shape_text(b, "delay … button not read …", size=13, color=TEXT)
text(s, 7.6, 3.35, 5.1, 0.35, "poll every ms: sees the click", size=14, color=GRAY)
for i in range(17):
    box(s, 7.6 + i * 0.3, 3.75, 0.24, 0.55, fill=CYAN if i != 11 else RED, radius=0.15)
text(s, 7.6 + 11 * 0.3 - 0.6, 4.35, 1.5, 0.35, "click!", size=13, bold=True, color=RED, align=PP_ALIGN.CENTER)
card(s, 7.6, 4.95, 5.1, 1.8, "Task 5", "wait_ms(ms) keeps the robot responsive: loop until ms have passed, ask button_clicked() each time.", size=14)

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

Right: which concept numbers each task needs.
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
table(s, 9.45, 1.5, 3.28, [["Task", "Concepts"], ["1", "3, 5, 6, 7, 8"], ["2", "2, 4, 7, 10"], ["3", "9, 10"],
                           ["4", "3, 9"], ["5", "3, 9, 10"]],
      [0.9, 2.38], size=15, row_h=0.5)
text(s, 9.45, 4.65, 3.28, 2.0, "Set const TASK to the task you work on. Remove #![allow(…)] when you are done.", size=14, color=GRAY)

# =================================================================================
# 17  Compiler messages
# =================================================================================
s = content_slide("Reading compiler messages", notes="""
The messages you will most likely see in this lab, all from the slides before. Read a message from the
top: the code (E0308 ...), the sentence, then the arrow --> with file:line:column, then the underlined
code, then help. The help line is often the exact fix.

rustc --explain E0499 prints a long explanation with examples. In VS Code, rust-analyzer shows the same
messages as red underlines while you type - hover over them.

Start at the FIRST error: later ones are often consequences of it.
""")
table(s, 0.6, 1.5, 12.13, [["Message", "Typical cause in the lab", "Fix"],
                           ["E0384 cannot assign twice to immutable", "let without mut", "let mut …"],
                           ["E0308 mismatched types", "u64 compared with u32, i32 passed as u8", "as u64, as u8 (after clamp)"],
                           ["E0599 no method named …", "trait not imported", "the use line the help names"],
                           ["E0499 / E0502 cannot borrow …", "reference kept across a self.… call", "use the field directly"],
                           ["E0004 non-exhaustive patterns", "match without all cases", "add the arm or _ => …"],
                           ["E0063 missing field in initializer", "new App field without initial value", "add it in App { … }"],
                           ["warning: unused Result", "writeln!/set_high without unwrap", ".unwrap() or let _ ="]],
      [4.4, 4.4, 3.33], size=14, row_h=0.5, mono_cols=())
code(s, 0.6, 5.75, 6.0, 1.0, """$ rustc --explain E0499""", size=15, title="long explanation with examples")
text(s, 6.9, 5.75, 5.83, 1.0, "Start with the first error. rust-analyzer shows the same messages in VS Code while you type.", size=15, color=GRAY)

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
                           ["loop", "for (i = 10; i <= 80; i += 10)", "for i in (10..=80).step_by(10)"],
                           ["output", 'printf("%d ms\\n", t);', 'writeln!(self.b.uart, "{} ms\\r", t).unwrap();'],
                           ["GPIO", "digitalWrite(7, HIGH);", "self.b.led.set_high().unwrap();"],
                           ["PWM", "analogWrite(18, 128);", "self.b.pwm.channel_a.set_duty_cycle_percent(50)"],
                           ["time", "millis()  delay(500);", "self.b.millis()  self.b.delay_ms(500);"]],
      [2.0, 4.3, 5.83], size=14, row_h=0.46, mono_cols=(1, 2))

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
