# -*- coding: utf-8 -*-
"""Helper utilities for populating the official BUPT Master's Opening Report DOCX template
with native Word OMML equations, three-line academic tables, algorithm boxes, and high-DPI figures.
"""

import re
import unicodedata
import latex2mathml.converter
from lxml import etree
from docx.shared import Cm
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XSL_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"

_XSLT = etree.XSLT(etree.parse(XSL_PATH))


def sanitize_latex(tex: str) -> str:
    """Normalize LaTeX macros so latex2mathml converts 100% cleanly."""
    s = tex.strip()
    s = re.sub(r"\\tag\{[^}]*\}", "", s)
    s = s.replace(r"\tfrac", r"\frac")
    s = s.replace(r"\dfrac", r"\frac")
    s = re.sub(r"\\operatorname\*?\{([^}]*)\}", r"\\mathrm{\1}", s)
    s = re.sub(r"\\text\{([^}]*)\}", r"\\mathrm{\1}", s)
    s = s.replace(r"\succeq", r"\succcurlyeq")
    s = s.replace(r"\preceq", r"\preccurlyeq")
    for macro in [r"\Bigl", r"\Bigr", r"\bigl", r"\bigr", r"\Big", r"\big"]:
        s = s.replace(macro, "")
    s = s.replace(r"\!", "")
    return s.strip()


def _normalize_omml_plane1_runs(omml_root, font_half_pts: int):
    """Convert Plane-1 U+1D400..U+1D7FF math alphanumeric characters inside <m:r>
    into ASCII base characters + native OMML <m:scr>/<m:sty> tags, and set Cambria Math.
    """
    for mr in list(omml_root.findall(f".//{{{M_NS}}}r")):
        mt = mr.find(f"{{{M_NS}}}t")
        txt = mt.text if (mt is not None and mt.text) else ""
        scr_val = None
        sty_val = None
        if txt:
            new_chars = []
            for ch in txt:
                cp = ord(ch)
                if 0x1D400 <= cp <= 0x1D7FF:
                    uname = unicodedata.name(ch, "")
                    base = unicodedata.normalize("NFKD", ch)
                    new_chars.append(base)
                    if "SCRIPT" in uname:
                        scr_val = "script"
                        sty_val = "b" if "BOLD" in uname else "p"
                    elif "DOUBLE-STRUCK" in uname:
                        scr_val = "double-struck"
                        sty_val = "p"
                    elif "FRAKTUR" in uname:
                        scr_val = "fraktur"
                        sty_val = "p"
                    elif "BOLD" in uname and "ITALIC" in uname:
                        sty_val = "bi"
                    elif "BOLD" in uname:
                        sty_val = "b"
                else:
                    new_chars.append(ch)
            mt.text = "".join(new_chars)

        if scr_val or sty_val:
            mrPr = mr.find(f"{{{M_NS}}}rPr")
            if mrPr is None:
                mrPr = etree.Element(f"{{{M_NS}}}rPr")
                mr.insert(0, mrPr)
            if scr_val and mrPr.find(f"{{{M_NS}}}scr") is None:
                scr_el = etree.SubElement(mrPr, f"{{{M_NS}}}scr")
                scr_el.set(f"{{{M_NS}}}val", scr_val)
            if sty_val:
                old_sty = mrPr.find(f"{{{M_NS}}}sty")
                if old_sty is not None:
                    mrPr.remove(old_sty)
                sty_el = etree.SubElement(mrPr, f"{{{M_NS}}}sty")
                sty_el.set(f"{{{M_NS}}}val", sty_val)

        # Ensure w:rPr uses Cambria Math across all slots so math glyphs never fall back to SimSun
        wrPr = mr.find(f"{{{W_NS}}}rPr")
        if wrPr is None:
            wrPr = etree.Element(f"{{{W_NS}}}rPr")
            # Place w:rPr right after m:rPr if present, else at index 0
            idx_ins = 1 if mr.find(f"{{{M_NS}}}rPr") is not None else 0
            mr.insert(idx_ins, wrPr)
        rFonts = wrPr.find(f"{{{W_NS}}}rFonts")
        if rFonts is None:
            rFonts = etree.SubElement(wrPr, f"{{{W_NS}}}rFonts")
        for slot in ("ascii", "hAnsi", "eastAsia", "cs"):
            rFonts.set(f"{{{W_NS}}}{slot}", "Cambria Math")
        for sz_tag in ("sz", "szCs"):
            sz_el = wrPr.find(f"{{{W_NS}}}{sz_tag}")
            if sz_el is None:
                sz_el = etree.SubElement(wrPr, f"{{{W_NS}}}{sz_tag}")
            sz_el.set(f"{{{W_NS}}}val", str(font_half_pts))


def latex_to_omml(tex: str, font_half_pts: int = 24):
    """Convert LaTeX math string to a python-docx OxmlElement <m:oMath>."""
    clean = sanitize_latex(tex)
    mml_str = latex2mathml.converter.convert(clean)
    mml_el = etree.fromstring(mml_str.encode("utf-8"))
    omml_tree = _XSLT(mml_el)
    omml_root = omml_tree.getroot()
    _normalize_omml_plane1_runs(omml_root, font_half_pts=font_half_pts)
    return parse_xml(etree.tostring(omml_root))


def set_run_style(
    run,
    font_half_pts=24,
    bold=False,
    italic=False,
    east_asia="宋体",
    ascii_font="Times New Roman",
    underline=False,
):
    """Apply strict BUPT Chinese + English font pairing and point size to a python-docx Run."""
    r = run._r
    rPr = r.get_or_add_rPr()
    rFonts = parse_xml(
        f'<w:rFonts {nsdecls("w")} w:ascii="{ascii_font}" w:hAnsi="{ascii_font}" '
        f'w:eastAsia="{east_asia}" w:cs="{ascii_font}" w:hint="eastAsia"/>'
    )
    old_rf = rPr.find(qn("w:rFonts"))
    if old_rf is not None:
        rPr.remove(old_rf)
    rPr.insert(0, rFonts)

    for tag in ("w:sz", "w:szCs"):
        old = rPr.find(qn(tag))
        if old is not None:
            rPr.remove(old)
        el = OxmlElement(tag)
        el.set(qn("w:val"), str(font_half_pts))
        rPr.append(el)

    for btag in ("w:b", "w:bCs"):
        old = rPr.find(qn(btag))
        if old is not None:
            rPr.remove(old)
        if bold:
            rPr.append(OxmlElement(btag))

    for itag in ("w:i", "w:iCs"):
        old = rPr.find(qn(itag))
        if old is not None:
            rPr.remove(old)
        if italic:
            rPr.append(OxmlElement(itag))

    old_u = rPr.find(qn("w:u"))
    if old_u is not None:
        rPr.remove(old_u)
    if underline:
        u_el = OxmlElement("w:u")
        u_el.set(qn("w:val"), "single")
        rPr.append(u_el)

    col = rPr.find(qn("w:color"))
    if col is not None:
        rPr.remove(col)
    col_el = OxmlElement("w:color")
    col_el.set(qn("w:val"), "000000")
    rPr.append(col_el)


def set_para_format(
    p,
    align="both",
    first_line_dxa=480,
    left_dxa=0,
    hanging_dxa=0,
    before_dxa=0,
    after_dxa=40,
    line_val=340,
    line_rule="auto",
    keep_next=False,
    keep_lines=False,
):
    """Configure exact OpenXML paragraph geometry."""
    pPr = p._p.get_or_add_pPr()
    for tag in ("w:snapToGrid", "w:jc", "w:spacing", "w:ind", "w:keepNext", "w:keepLines"):
        old = pPr.find(qn(tag))
        if old is not None:
            pPr.remove(old)

    snap = OxmlElement("w:snapToGrid")
    snap.set(qn("w:val"), "0")
    pPr.append(snap)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), align)
    pPr.append(jc)

    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(before_dxa))
    sp.set(qn("w:after"), str(after_dxa))
    sp.set(qn("w:line"), str(line_val))
    sp.set(qn("w:lineRule"), line_rule)
    pPr.append(sp)

    ind = OxmlElement("w:ind")
    if left_dxa:
        ind.set(qn("w:left"), str(left_dxa))
    if hanging_dxa:
        ind.set(qn("w:hanging"), str(hanging_dxa))
    elif first_line_dxa:
        ind.set(qn("w:firstLine"), str(first_line_dxa))
    else:
        ind.set(qn("w:firstLine"), "0")
        ind.set(qn("w:firstLineChars"), "0")
    pPr.append(ind)

    if keep_next:
        pPr.append(OxmlElement("w:keepNext"))
    if keep_lines:
        pPr.append(OxmlElement("w:keepLines"))


def clear_cell_keep_header(cell):
    """Keep P0 (official BUPT prompt header) intact and remove all trailing placeholder paragraphs."""
    tc = cell._tc
    ps = tc.findall(qn("w:p"))
    for p in ps[1:]:
        tc.remove(p)


def _append_inline_segment(p, seg_txt: str, font_half_pts: int, bold: bool, east_asia: str):
    """Emit inline $math$, *italic*, `code`, and normal text runs cleanly."""
    # Split on $...$ first inside a bold/non-bold span
    for mtok in re.split(r"(\$[^$]+\$)", seg_txt):
        if not mtok:
            continue
        if mtok.startswith("$") and mtok.endswith("$") and len(mtok) >= 3:
            p._p.append(latex_to_omml(mtok[1:-1], font_half_pts=font_half_pts))
        else:
            # Strip backticks `...` -> clean text, and handle single *italic*
            cleaned = mtok.replace("`", "")
            for itok in re.split(r"(\*[^*]+\*)", cleaned):
                if not itok:
                    continue
                if itok.startswith("*") and itok.endswith("*") and len(itok) >= 3:
                    r = p.add_run(itok[1:-1])
                    set_run_style(r, font_half_pts=font_half_pts, bold=bold, italic=True, east_asia=east_asia)
                else:
                    r = p.add_run(itok)
                    set_run_style(r, font_half_pts=font_half_pts, bold=bold, italic=False, east_asia=east_asia)


def populate_rich_runs(p, text: str, font_half_pts=24, default_bold=False, east_asia="宋体"):
    """Parse outer **bold** spans (which may wrap $math$), inline $math$, *italic*, and `code`."""
    for btok in re.split(r"(\*\*.*?\*\*)", text):
        if not btok:
            continue
        if btok.startswith("**") and btok.endswith("**") and len(btok) >= 5:
            _append_inline_segment(p, btok[2:-2], font_half_pts=font_half_pts, bold=True, east_asia=east_asia)
        else:
            _append_inline_segment(p, btok, font_half_pts=font_half_pts, bold=default_bold, east_asia=east_asia)


def add_sub_heading(cell, text: str, level: int = 1):
    """Add an in-box sub-heading (level 1: 1.1 ..., level 2: 2.3.1 ... or （1）...)."""
    p = cell.add_paragraph()
    if level == 1:
        set_para_format(
            p, align="left", first_line_dxa=0, before_dxa=130, after_dxa=55,
            line_val=340, line_rule="auto", keep_next=True
        )
        populate_rich_runs(p, text, font_half_pts=24, default_bold=True, east_asia="黑体")
    else:
        set_para_format(
            p, align="left", first_line_dxa=0, before_dxa=85, after_dxa=35,
            line_val=340, line_rule="auto", keep_next=True
        )
        populate_rich_runs(p, text, font_half_pts=24, default_bold=True, east_asia="宋体")
    return p


def add_body_para(cell, text: str, indent=True, font_half_pts=24, after_dxa=40, line_val=340):
    """Add a justified body paragraph with 2-character first-line indent and inline OMML math."""
    p = cell.add_paragraph()
    set_para_format(
        p,
        align="both",
        first_line_dxa=(20 * font_half_pts if indent else 0),
        before_dxa=0,
        after_dxa=after_dxa,
        line_val=line_val,
        line_rule="auto",
    )
    populate_rich_runs(p, text, font_half_pts=font_half_pts, default_bold=False, east_asia="宋体")
    return p


def add_ref_para(cell, text: str):
    """Add a GB/T 7714 bibliography item with hanging indent in 10.5pt (五号)."""
    p = cell.add_paragraph()
    set_para_format(
        p,
        align="both",
        first_line_dxa=0,
        left_dxa=420,
        hanging_dxa=420,
        before_dxa=0,
        after_dxa=20,
        line_val=300,
        line_rule="auto",
    )
    populate_rich_runs(p, text, font_half_pts=21, default_bold=False, east_asia="宋体")
    return p


def _set_cell_borders(tc, top=None, bottom=None, left="none", right="none"):
    tcPr = tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcBorders"))
    if old is not None:
        tcPr.remove(old)

    def b_xml(side, spec):
        if not spec or spec == "none":
            return f'<w:{side} w:val="none"/>'
        sz, col = spec
        return f'<w:{side} w:val="single" w:sz="{sz}" w:space="0" w:color="{col}"/>'

    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'{b_xml("top", top)}'
        f'{b_xml("left", left)}'
        f'{b_xml("bottom", bottom)}'
        f'{b_xml("right", right)}'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)


def _set_cell_margins_and_width(tc, width_dxa: int, top=50, bottom=50, left=60, right=60):
    tcPr = tc.get_or_add_tcPr()
    for tag in ("w:tcW", "w:tcMar", "w:vAlign"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(width_dxa))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)
    vA = OxmlElement("w:vAlign")
    vA.set(qn("w:val"), "center")
    tcPr.append(vA)


def _set_tbl_grid(tbl, col_widths_dxa: list):
    """Synchronize <w:tblGrid> column widths with <w:tcW> so fixed-layout tables never clip."""
    old_grid = tbl._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    grid_cols = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths_dxa)
    new_grid = parse_xml(f'<w:tblGrid {nsdecls("w")}>{grid_cols}</w:tblGrid>')
    # Insert right after tblPr
    tbl._tbl.insert(1, new_grid)


def add_numbered_eq(cell, latex_lines, eq_num: str, font_half_pts=21):
    """Insert a borderless 2-column equation row [8120 dxa centered OMML | 860 dxa right-aligned (3-1)]
    so equations never overflow the outer table or collide with equation numbers.
    """
    if isinstance(latex_lines, str):
        lines = [latex_lines]
    else:
        lines = list(latex_lines)

    col_w = [8120, 860]
    tbl = cell.add_table(rows=1, cols=2)
    _set_tbl_grid(tbl, col_w)
    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblJc", "w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblJc {nsdecls("w")} w:val="center"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{sum(col_w)}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
            f'  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
    )

    tr = tbl.rows[0]._tr
    tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    c_eq = tbl.rows[0].cells[0]
    _set_cell_margins_and_width(c_eq._tc, col_w[0], top=25, bottom=25, left=15, right=15)
    _set_cell_borders(c_eq._tc)
    for idx, l_tex in enumerate(lines):
        p_eq = c_eq.paragraphs[0] if idx == 0 else c_eq.add_paragraph()
        set_para_format(
            p_eq, align="center", first_line_dxa=0,
            before_dxa=10, after_dxa=10, line_val=250, line_rule="auto"
        )
        p_eq._p.append(latex_to_omml(l_tex, font_half_pts=font_half_pts))

    c_num = tbl.rows[0].cells[1]
    _set_cell_margins_and_width(c_num._tc, col_w[1], top=25, bottom=25, left=10, right=15)
    _set_cell_borders(c_num._tc)
    p_num = c_num.paragraphs[0]
    set_para_format(p_num, align="right", first_line_dxa=0, before_dxa=0, after_dxa=0, line_val=240, line_rule="auto")
    r_num = p_num.add_run(eq_num)
    set_run_style(r_num, font_half_pts=21)

    p_sp = cell.add_paragraph()
    set_para_format(p_sp, align="left", first_line_dxa=0, before_dxa=0, after_dxa=20, line_val=60, line_rule="exact")


def add_figure(cell, img_path: str, caption_text: str, width_cm: float = 15.0):
    """Embed a high-DPI figure centered in the cell with BUPT standard bottom caption (五号, ending in 。)."""
    p_img = cell.add_paragraph()
    set_para_format(
        p_img, align="center", first_line_dxa=0, before_dxa=90, after_dxa=30,
        line_val=240, line_rule="auto", keep_next=True
    )
    r_img = p_img.add_run()
    r_img.add_picture(img_path, width=Cm(width_cm))

    cap = caption_text.strip()
    if not cap.endswith("。"):
        cap += "。"
    p_cap = cell.add_paragraph()
    set_para_format(
        p_cap, align="center", first_line_dxa=0, before_dxa=20, after_dxa=100,
        line_val=300, line_rule="auto"
    )
    populate_rich_runs(p_cap, cap, font_half_pts=21, default_bold=False, east_asia="宋体")


def add_three_line_table(
    cell,
    title_text: str,
    headers: list,
    rows: list,
    col_widths_dxa: list,
    col_aligns: list = None,
    font_half_pts: int = 19,
):
    """Insert a BUPT standard three-line table (表题在上方无句号，顶底线 1.5pt、栏目线 0.75pt)."""
    clean_title = title_text.strip().rstrip("。")
    p_title = cell.add_paragraph()
    set_para_format(
        p_title, align="center", first_line_dxa=0, before_dxa=100, after_dxa=40,
        line_val=300, line_rule="auto", keep_next=True
    )
    populate_rich_runs(p_title, clean_title, font_half_pts=21, default_bold=True, east_asia="宋体")

    n_cols = len(headers)
    if col_aligns is None:
        col_aligns = ["center"] + ["left"] * (n_cols - 1)

    tbl = cell.add_table(rows=1 + len(rows), cols=n_cols)
    _set_tbl_grid(tbl, col_widths_dxa)
    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblJc", "w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblJc {nsdecls("w")} w:val="center"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{sum(col_widths_dxa)}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
            f'  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
    )

    hdr_tr = tbl.rows[0]._tr
    hdr_trPr = hdr_tr.get_or_add_trPr()
    hdr_trPr.append(OxmlElement("w:cantSplit"))
    hdr_trPr.append(OxmlElement("w:tblHeader"))
    for c_i, h_text in enumerate(headers):
        c = tbl.rows[0].cells[c_i]
        _set_cell_margins_and_width(c._tc, col_widths_dxa[c_i], top=65, bottom=65, left=70, right=70)
        _set_cell_borders(c._tc, top=(12, "000000"), bottom=(6, "000000"))
        p = c.paragraphs[0]
        set_para_format(p, align="center", first_line_dxa=0, before_dxa=0, after_dxa=0, line_val=260, line_rule="auto")
        populate_rich_runs(p, h_text, font_half_pts=font_half_pts, default_bold=True, east_asia="宋体")

    n_data = len(rows)
    for r_i, row_data in enumerate(rows):
        tr = tbl.rows[r_i + 1]._tr
        trPr = tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        is_last = (r_i == n_data - 1)
        for c_i, val_text in enumerate(row_data):
            c = tbl.rows[r_i + 1].cells[c_i]
            _set_cell_margins_and_width(c._tc, col_widths_dxa[c_i], top=50, bottom=50, left=70, right=70)
            _set_cell_borders(c._tc, top=None, bottom=((12, "000000") if is_last else None))
            p = c.paragraphs[0]
            set_para_format(
                p, align=col_aligns[c_i], first_line_dxa=0,
                before_dxa=0, after_dxa=0, line_val=265, line_rule="auto"
            )
            populate_rich_runs(p, val_text, font_half_pts=font_half_pts, default_bold=False, east_asia="宋体")

    p_sp = cell.add_paragraph()
    set_para_format(p_sp, align="left", first_line_dxa=0, before_dxa=0, after_dxa=40, line_val=120, line_rule="exact")


def add_algorithm_box(cell, alg_title: str, step_lines: list, width_dxa: int = 8960):
    """Insert a three-line academic Algorithm box (算法 3-1) with OMML variables."""
    tbl = cell.add_table(rows=2, cols=1)
    _set_tbl_grid(tbl, [width_dxa])
    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblJc", "w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblJc {nsdecls("w")} w:val="center"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{width_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    tr0 = tbl.rows[0]._tr
    tr0.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    c0 = tbl.rows[0].cells[0]
    _set_cell_margins_and_width(c0._tc, width_dxa, top=60, bottom=60, left=100, right=100)
    _set_cell_borders(c0._tc, top=(12, "000000"), bottom=(6, "000000"))
    p0 = c0.paragraphs[0]
    set_para_format(p0, align="left", first_line_dxa=0, before_dxa=0, after_dxa=0, line_val=280, line_rule="auto", keep_next=True)
    populate_rich_runs(p0, alg_title, font_half_pts=20, default_bold=True, east_asia="宋体")

    tr1 = tbl.rows[1]._tr
    tr1.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    c1 = tbl.rows[1].cells[0]
    _set_cell_margins_and_width(c1._tc, width_dxa, top=60, bottom=70, left=100, right=100)
    _set_cell_borders(c1._tc, top=None, bottom=(12, "000000"))
    for idx, line_txt in enumerate(step_lines):
        p = c1.paragraphs[0] if idx == 0 else c1.add_paragraph()
        set_para_format(p, align="left", first_line_dxa=0, before_dxa=0, after_dxa=18, line_val=275, line_rule="auto")
        populate_rich_runs(p, line_txt, font_half_pts=19, default_bold=False, east_asia="宋体")

    p_sp = cell.add_paragraph()
    set_para_format(p_sp, align="left", first_line_dxa=0, before_dxa=0, after_dxa=40, line_val=120, line_rule="exact")
