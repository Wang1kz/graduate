#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated IEEEtran LaTeX Syntax, Cross-Reference, Citation, Asset, and Double-Column Page-Budget Auditor
========================================================================================================
Performs:
  1. Pure-ASCII encoding, curly-brace, inline-math '$', and \begin{...}...\end{...} stack checks.
  2. Complete \label{...} vs. \ref{...} / \eqref{...} resolution audit (zero undefined/orphan refs).
  3. Complete \cite{...} vs. `references.bib` entry key resolution audit.
  4. \includegraphics{...} file existence check against `papers/point1_ieee/figures/*.pdf`.
  5. Calibrated rendered-character IEEEtran (`\documentclass[journal]{IEEEtran}`, 10pt double-column,
     ~5,900 rendered characters per full prose page) page-count estimation.
"""
from __future__ import annotations

import re
from pathlib import Path


def _approx_math_glyphs(m: re.Match) -> str:
    expr = re.sub(r"\\[a-zA-Z]+", "X", m.group(1))
    expr = re.sub(r"[{}_^~ ]", "", expr)
    return "m" * max(2, int(len(expr) * 0.72))


def audit_latex_project(tex_path: Path, bib_path: Path) -> dict:
    raw = tex_path.read_text(encoding="utf-8")
    bib_raw = bib_path.read_text(encoding="utf-8")

    lines_clean = [re.sub(r"(?<!\\)%.*", "", ln) for ln in raw.splitlines()]
    clean = "\n".join(lines_clean)

    errors: list[str] = []
    warnings: list[str] = []

    # 1. Pure-ASCII check
    for fname, content in (("main.tex", raw), ("references.bib", bib_raw)):
        bad_chars = [(i + 1, ch) for i, ln in enumerate(content.splitlines()) for ch in ln if ord(ch) > 127]
        if bad_chars:
            errors.append(f"{fname} contains non-ASCII characters at lines: {bad_chars[:5]}")

    # 2. Raw markdown backtick check (e.g. `B1` instead of \texttt{B1} or `...')
    md_backticks = re.findall(r"`[^`']+`", clean)
    if md_backticks:
        errors.append(f"Markdown-style backtick pairs detected in LaTeX: {md_backticks[:5]}")

    # 3. Curly brace balance
    scrub_braces = re.sub(r"\\[{}]", "", clean)
    depth = 0
    for idx, ch in enumerate(scrub_braces):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errors.append(f"Unmatched closing brace near char {idx}")
                break
    if depth != 0:
        errors.append(f"Unbalanced curly braces: net depth = {depth}")

    # 4. Inline $ balance
    scrub_dollar = re.sub(r"\\\$", "", clean)
    scrub_dollar = re.sub(r"\$\$", "", scrub_dollar)
    n_dollars = scrub_dollar.count("$")
    if n_dollars % 2 != 0:
        errors.append(f"Odd number of inline math '$' delimiters: {n_dollars}")

    # 5. Environment stack balance
    env_tokens = re.finditer(r"\\(begin|end)\{([a-zA-Z0-9_*]+)\}", clean)
    stack: list[str] = []
    env_counts: dict[str, int] = {}
    for m in env_tokens:
        kind, name = m.group(1), m.group(2)
        if kind == "begin":
            stack.append(name)
            env_counts[name] = env_counts.get(name, 0) + 1
        else:
            if not stack or stack[-1] != name:
                errors.append(f"Environment mismatch: \\end{{{name}}} vs stack top {stack[-1] if stack else 'EMPTY'}")
            else:
                stack.pop()
    if stack:
        errors.append(f"Unclosed environments remaining on stack: {stack}")

    # 6. Labels vs Refs/Eqrefs
    labels = set(re.findall(r"\\label\{([^}]+)\}", clean))
    refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", clean))
    missing_labels = sorted(refs - labels)
    unused_labels = sorted(labels - refs)
    if missing_labels:
        errors.append(f"Undefined \\ref/\\eqref targets: {missing_labels}")
    if unused_labels:
        warnings.append(f"Unused \\label definitions: {unused_labels}")

    # 7. Citations vs BibTeX keys
    bib_keys = set(re.findall(r"@\w+\{\s*([^,\s]+)\s*,", bib_raw))
    cited_keys: set[str] = set()
    for grp in re.findall(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}", clean):
        for k in grp.split(","):
            if k.strip():
                cited_keys.add(k.strip())
    missing_bib = sorted(cited_keys - bib_keys)
    uncited_bib = sorted(bib_keys - cited_keys)
    if missing_bib:
        errors.append(f"Undefined BibTeX citation keys: {missing_bib}")
    if uncited_bib:
        warnings.append(f"Uncited BibTeX entries in references.bib: {uncited_bib}")

    # 8. Graphics files check (supports \graphicspath{{./}{figures/}{papers/point1_ieee/figures/}})
    gfx_paths = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", clean)
    for gp in gfx_paths:
        candidates = [tex_path.parent / gp, tex_path.parent / "figures" / gp]
        if not any(c.exists() for c in candidates):
            errors.append(f"Missing included figure file: {gp}")

    # 8b. Abstract word-count check (IEEE Transactions portal limit <= 250 words)
    abs_m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", clean, flags=re.S)
    abs_words = 0
    if abs_m:
        abs_txt = re.sub(r"\$[^$]+\$", "MATH", abs_m.group(1))
        abs_txt = re.sub(r"\\[a-zA-Z]+\*?", " ", abs_txt)
        abs_words = len(abs_txt.split())
        if abs_words > 250:
            errors.append(f"Abstract exceeds 250-word IEEE portal limit: {abs_words} words")

    # 8c. Table physical width check (table <= 3.50 in, table* <= 7.16 in)
    for m_tab in re.finditer(r"\\begin\{(table\*?)\}(.*?)\\end\{\1\}", clean, flags=re.S):
        kind, blk = m_tab.group(1), m_tab.group(2)
        tsep_m = re.search(r"\\setlength\{\\tabcolsep\}\{([0-9.]+)pt\}", blk)
        tsep_pt = float(tsep_m.group(1)) if tsep_m else 6.0
        spec_m = re.search(r"\\begin\{tabular\}\{([^\n]+)\}", blk)
        if spec_m:
            spec = spec_m.group(1)
            p_widths = [float(x) for x in re.findall(r"p\{([0-9.]+)in\}", spec)]
            if not p_widths:
                warnings.append(f"{kind} uses unwrapped column spec '{spec}' without explicit p{{...in}} bounds")
            else:
                n_cols = len(p_widths)
                outer_trim = spec.count("@{}")
                n_seps = max(0, 2 * n_cols - outer_trim)
                total_in = sum(p_widths) + (n_seps * tsep_pt) / 72.27
                max_in = 7.16 if kind == "table*" else 3.50
                if total_in > max_in + 1e-3:
                    errors.append(f"{kind} width {total_in:.2f} in exceeds IEEE limit {max_in:.2f} in")

    # 9. Calibrated rendered-character IEEEtran 10pt double-column page-count estimator
    body = clean.split(r"\begin{document}", 1)[-1].split(r"\end{document}", 1)[0]
    body_no_floats = re.sub(r"\\begin\{(figure\*?|table\*?|algorithm)\}.*?\\end\{\1\}", " ", body, flags=re.S)
    disp_envs = re.findall(r"\\begin\{(equation|align)\}(.*?)\\end\{\1\}", body_no_floats, flags=re.S)
    n_eq_lines = sum(1 + blk.count(r"\\") for _, blk in disp_envs)

    body_prose = re.sub(r"\\begin\{(equation|align)\}.*?\\end\{\1\}", " ", body_no_floats, flags=re.S)
    body_prose = re.sub(r"\\\[.*?\\\]", " ", body_prose, flags=re.S)
    ren = re.sub(r"\$([^$]+)\$", _approx_math_glyphs, body_prose)
    ren = re.sub(r"\\(?:section|subsection|label)\*?\{[^}]*\}", " ", ren)
    ren = re.sub(r"\\(?:cite|ref|eqref)(?:\[[^\]]*\])?\{[^}]*\}", "[1]", ren)
    ren = re.sub(r"\\IEEEPARstart\{([^}]*)\}\{([^}]*)\}", r"\1\2", ren)
    ren = re.sub(r"\\[a-zA-Z]+\*?", "", ren)
    ren = re.sub(r"[{}~]", " ", ren)
    ren_text = " ".join(ren.split())
    n_rendered_chars = len(ren_text)
    n_space_words = len(ren_text.split())

    n_sec = len(re.findall(r"\\section\{", body))
    n_subsec = len(re.findall(r"\\subsection\{", body))
    n_items = len(re.findall(r"\\item\b", body_no_floats))
    n_theorems = len(re.findall(r"\\begin\{(lemma|proposition|remark|IEEEproof)\}", body_no_floats))

    # Calibrated against IEEEtran 10pt journal PDFs (~5,900 rendered prose chars per 2-col page)
    prose_pages = n_rendered_chars / 5900.0
    title_abs_overhead_pages = 0.24
    heading_list_pages = (n_sec * 3.2 + n_subsec * 2.1 + n_items * 0.4 + n_theorems * 1.4) / 112.0
    equation_pages = (n_eq_lines * 3.4) / 112.0
    n_fig_star = env_counts.get("figure*", 0)
    n_tab_star = env_counts.get("table*", 0)
    n_tab_1col = env_counts.get("table", 0)
    n_alg = env_counts.get("algorithm", 0)
    float_pages = (0.54 + max(0, n_fig_star - 1) * 0.305) + n_tab_star * 0.195 + n_tab_1col * 0.23 + n_alg * 0.24
    bib_pages = (len(cited_keys) * 2.45 + 3.5) / 112.0

    est_total_pages = (
        title_abs_overhead_pages
        + prose_pages
        + heading_list_pages
        + equation_pages
        + float_pages
        + bib_pages
    )

    return {
        "status": "FAIL" if errors else "PASS",
        "errors": errors,
        "warnings": warnings,
        "n_rendered_chars": n_rendered_chars,
        "n_prose_words": n_space_words,
        "n_eq_lines": n_eq_lines,
        "n_figures": n_fig_star,
        "n_tables": n_tab_star + n_tab_1col,
        "n_algorithms": n_alg,
        "n_labels": len(labels),
        "n_refs_resolved": len(refs),
        "n_citations_resolved": len(cited_keys),
        "n_bib_entries": len(bib_keys),
        "abstract_words": abs_words,
        "page_breakdown": {
            "title_header_overhead_p": round(title_abs_overhead_pages, 2),
            "prose_body_p": round(prose_pages, 2),
            "headings_lists_theorems_p": round(heading_list_pages, 2),
            "display_equations_p": round(equation_pages, 2),
            "figures_tables_alg_floats_p": round(float_pages, 2),
            "references_p": round(bib_pages, 2),
            "estimated_total_ieee_pages": round(est_total_pages, 2),
        },
    }


def main() -> int:
    base = Path(__file__).resolve().parent.parent
    report = audit_latex_project(base / "main.tex", base / "references.bib")
    print("=" * 78)
    print(f"IEEEtran LaTeX Audit Status : {report['status']}")
    print(f"Rendered Prose Characters   : {report['n_rendered_chars']} chars (~{report['n_prose_words']} words)")
    print(f"Display Equation Lines      : {report['n_eq_lines']}")
    print(f"Figures / Tables / Alg      : {report['n_figures']} / {report['n_tables']} / {report['n_algorithms']}")
    print(f"Labels / Resolved Refs      : {report['n_labels']} / {report['n_refs_resolved']}")
    print(f"Citations / BibTeX Entries  : {report['n_citations_resolved']} / {report['n_bib_entries']}")
    print(f"Abstract Word Count         : {report['abstract_words']} words (IEEE limit <= 250)")
    print("Page Budget Breakdown (IEEEtran 10pt double-column):")
    for k, v in report["page_breakdown"].items():
        print(f"  - {k:30s}: {v:.2f} pages")
    if report["warnings"]:
        for w in report["warnings"]:
            print(f"WARN : {w}")
    if report["errors"]:
        for e in report["errors"]:
            print(f"ERROR: {e}")
    print("=" * 78)
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
