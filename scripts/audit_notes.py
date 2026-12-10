#!/usr/bin/env python3
"""Strict automated quality gate for Liuwuhuo.github.io HTML paper notes.

Enforces:
1. Zero inline <style> blocks (all styles shared via assets/note.css).
2. Anti-FOUC theme initialization script in <head> and shared note.js at bottom.
3. All <details class="fold"> closed by default (no 'open' attribute cluttering UI).
4. Valid TOC anchor targets and numbered <h2> headings starting at '1.' (or '0.' for deep tutorials).
5. Zero raw LaTeX ($...$, $$...$$) or raw brace sub/superscripts (_{...}, ^{...}).
6. Inside #sec-math:
   - Presence of .contract-box (pre-equation coordinate/state contract);
   - Strict 1:1 pairing: every .math-box is immediately followed by a .table-wrap;
   - Every variable table includes a dimension/value column;
   - 100% <mi> symbol coverage (no undeclared/dangling math identifiers).
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = ROOT / "notes"

STANDARD_OPERATORS = {
    "𝔼", "ℝ", "ℤ", "ℂ", "𝒩", "max", "min", "arg", "sup", "inf", "exp", "log", "ln", "sin", "cos", "tanh",
    "clip", "diag", "Top", "MoE", "entmax", "BCE", "KL", "MSE", "sigmoid", "symlog", "sign", "sg",
    "Tr", "Re", "Im", "mod", "gcd", "CNOT", "QFT", "EMA", "rank", "null", "ker", "vec", "cond", "s.t.",
    "Var", "Cov", "NIS", "NEES", "d", "T", "I",
    "shared", "valid", "dense", "cmd", "des", "res", "residual", "sim",
    "root", "torso", "MPC", "NMPC", "SQP", "WQP", "HQP", "OCP", "RNEA", "QP", "WM", "BPTT", "GN", "IPM", "ADMM",
}
DUMMY_LOOP_INDICES = {"t", "i", "j", "k", "b", "c", "e", "m", "n"}
BANNED_HYPE_PHRASES = ("从零读懂", "神来之笔", "拍案叫绝", "一文打通", "零基础", "小白", "硬核", "见证奇迹")
MATH_REQUIRED_ARCHETYPES = {"paper", "monograph"}
VALID_ARCHETYPES = {"paper", "monograph", "survey", "codebase", "fieldnote"}
# Explicitly deferred legacy monographs (queued for textbook-blog rewrite; never silently bypassed)
DEFERRED_STYLE_NOTES = {
    "notes/quantum/quantum-computing-guide.html",
    "notes/world-model/world-models-guide.html",
}


def audit_file(path: Path) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    txt = path.read_text(encoding="utf-8")
    errors: list[str] = []
    is_deferred = rel in DEFERRED_STYLE_NOTES

    if "<style>" in txt:
        errors.append(f"{rel}: contains inline <style>; move shared classes to assets/note.css")
    if "localStorage.getItem(\"theme\")" not in txt[:2200]:
        errors.append(f"{rel}: missing anti-FOUC theme snippet in <head>")
    elif not is_deferred and 'setAttribute("data-theme", "dark")' not in txt[:2200]:
        errors.append(f"{rel}: anti-FOUC theme snippet must set explicit dark fallback")
    if "../../assets/note.css" not in txt or "../../assets/note.js" not in txt:
        errors.append(f"{rel}: missing shared ../../assets/note.css or ../../assets/note.js")

    ext_cdns = re.findall(r'<(?:script|link)\b[^>]+(?:src|href)="(https?://[^"]+)"', txt, re.I)
    if ext_cdns:
        errors.append(f"{rel}: external CDN dependency forbidden: {ext_cdns[:3]}")

    for img_m in re.finditer(r"<img\b([^>]*)>", txt, re.I):
        attrs = img_m.group(1)
        src_m = re.search(r'src="([^"]+)"', attrs)
        if not src_m:
            errors.append(f"{rel}: <img> missing src attribute")
            continue
        src = src_m.group(1)
        if src.startswith(("/tmp/", "http://", "https://", "file://")):
            errors.append(f"{rel}: <img> must use relative site asset path, got {src}")
        elif not src.startswith("data:"):
            img_path = (path.parent / src).resolve()
            if not img_path.exists():
                errors.append(f"{rel}: missing local image asset {src}")
        if 'alt="' not in attrs:
            errors.append(f"{rel}: <img> missing alt attribute ({src})")

    open_folds = re.findall(r"<details[^>]*\bopen\b[^>]*>", txt)
    if open_folds:
        errors.append(f"{rel}: found default-open <details> ({len(open_folds)}); keep closed for clean UI")

    braces = re.findall(r"[_^]\{[^}<>]+\}", txt)
    if braces:
        errors.append(f"{rel}: raw LaTeX brace sub/superscript residue: {braces[:5]}")
    dollars = re.findall(r"\$\$?[^$<>\n]{1,120}\$\$?", txt)
    if dollars:
        errors.append(f"{rel}: raw $...$ LaTeX residue: {dollars[:3]}")
    prose_no_code = re.sub(r"<(pre|code|script|svg|math)\b[^>]*>.*?</\1>", "", txt, flags=re.S | re.I)
    md_bold = re.findall(r"\*\*[^*\n]{1,120}\*\*", prose_no_code)
    if md_bold:
        errors.append(f"{rel}: raw Markdown **bold** residue in HTML prose: {md_bold[:3]}")

    for idx_m, m_blk in enumerate(re.findall(r"<math\b.*?</math>", txt, re.S), 1):
        try:
            ET.fromstring(m_blk)
        except ET.ParseError as exc:
            errors.append(f"{rel}: malformed <math> block #{idx_m}: {exc}")

    toc_m = re.search(r"<aside class=\"toc\">(.*?)</aside>", txt, re.S)
    if not toc_m:
        errors.append(f"{rel}: missing <aside class=\"toc\">")
    else:
        hrefs = re.findall(r"href=\"#([^\"]+)\"", toc_m.group(1))
        ids = set(re.findall(r"\bid=\"([^\"]+)\"", txt))
        missing_ids = [h for h in hrefs if h not in ids]
        if missing_ids:
            errors.append(f"{rel}: broken TOC anchor IDs: {missing_ids}")

    h2s = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<h2[^>]*>(.*?)</h2>", txt, re.S)]
    if not h2s or not (h2s[0].startswith("1.") or h2s[0].startswith("0.")):
        errors.append(f"{rel}: first <h2> must start with '1.' or '0.', got: {h2s[:1]}")

    arch_m = re.search(r'<meta\s+name="archetype"\s+content="([^"]+)"', txt, re.I)
    if arch_m:
        archetype = arch_m.group(1).strip().lower()
        if archetype not in VALID_ARCHETYPES:
            errors.append(f"{rel}: invalid archetype '{archetype}', expected one of {sorted(VALID_ARCHETYPES)}")
    else:
        cat_m = re.search(r'<meta\s+name="category"\s+content="([^"]+)"', txt, re.I)
        cat_val = cat_m.group(1).strip().lower() if cat_m else ""
        archetype = "survey" if cat_val == "surveys" else ("fieldnote" if cat_val == "notes" else "paper")

    if not is_deferred:
        prose_only = re.sub(r"<(pre|code|script|svg)\b[^>]*>.*?</\1>", "", txt, flags=re.S | re.I)
        excl_cnt = prose_only.count("！")
        if excl_cnt > 0:
            errors.append(f"{rel}: prose forbids Chinese exclamation marks ('！'), found {excl_cnt}")
        for phrase in BANNED_HYPE_PHRASES:
            if phrase in prose_only:
                errors.append(f"{rel}: prose forbids pop-science/hype cliché '{phrase}'")
        if 'class="tech-doc"' in txt and 'class="kpi-grid"' in txt:
            errors.append(f"{rel}: tech-doc mode forbids poster .kpi-grid in hero")

    layout_m = re.search(r'<meta\s+name="math-layout"\s+content="([^"]+)"', txt, re.I)
    math_layout = layout_m.group(1).strip().lower() if layout_m else "paired"
    if math_layout not in {"paired", "progressive"}:
        errors.append(f"{rel}: unsupported math-layout='{math_layout}' (only 'paired' or 'progressive' allowed)")
        return errors
    if archetype == "monograph" and not is_deferred and math_layout != "progressive":
        errors.append(f"{rel}: monograph must declare math-layout='progressive', got '{math_layout}'")

    if math_layout == "progressive":
        box_spans = [m.span() for m in re.finditer(r'<div class="math-box">.*?</div>\s*(?:</div>)?', txt, re.S)]
        math_blocks = list(re.finditer(r'<div class="math-box">(.*?)(?=<p\b|<details\b|<h[23]\b|<div class="(?:plot-wrap|svg-wrap|table-wrap|trace-box|code-wrap|callout)"|</section>|</div>\s*</details>)', txt, re.S))
        if len(math_blocks) < 4:
            errors.append(f"{rel}: math-layout='progressive' requires >= 4 .math-box blocks, got {len(math_blocks)}")
            return errors
        declared_prog = set(STANDARD_OPERATORS)
        for idx, m in enumerate(math_blocks, 1):
            mb = m.group(1)
            mb_syms = {s.strip() for s in re.findall(r"<mi[^>]*>([^<]+)</mi>", mb)} - DUMMY_LOOP_INDICES
            ctx_before = txt[: m.start()]
            ctx_after = txt[m.end() : m.end() + 1600]
            ctx_codes = {
                re.sub(r"<[^>]+>", "", s).strip()
                for s in re.findall(r"<code>(.*?)</code>", ctx_before + ctx_after, re.S)
            }
            ctx_mis = {s.strip() for s in re.findall(r"<mi[^>]*>([^<]+)</mi>", ctx_before)}
            ctx_plain = re.sub(r"<[^>]+>", " ", ctx_before[-1600:] + " " + ctx_after)
            missing_prog = set()
            for sym in mb_syms:
                if sym in declared_prog or sym in ctx_mis:
                    continue
                if any(sym in c for c in ctx_codes):
                    continue
                if re.search(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])", ctx_plain):
                    continue
                missing_prog.add(sym)
            if missing_prog:
                errors.append(f"{rel}: progressive math-box #{idx} has undeclared <mi> symbols: {sorted(missing_prog)}")
            declared_prog |= mb_syms - missing_prog
        return errors

    sec_m = re.search(r"<section[^>]*id=\"sec-math\"[^>]*>(.*?)</section>", txt, re.S)
    if not sec_m:
        if archetype in MATH_REQUIRED_ARCHETYPES:
            errors.append(f"{rel}: missing <section id=\"sec-math\"> (required for archetype='{archetype}')")
        return errors

    sec = sec_m.group(1)
    if "class=\"contract-box\"" not in sec:
        errors.append(f"{rel}: #sec-math missing pre-equation .contract-box")

    seq = [m.group(1) for m in re.finditer(r"<div class=\"(math-box|table-wrap)\">", sec)]
    if not seq or len(seq) % 2 != 0 or seq != ["math-box", "table-wrap"] * (len(seq) // 2):
        errors.append(f"{rel}: #sec-math must strictly alternate math-box -> table-wrap (1:1), got {seq}")
        return errors

    pairs = re.findall(
        r"<div class=\"math-box\">(.*?)<div class=\"table-wrap\">(.*?)</table>\s*</div>",
        sec,
        re.S,
    )
    if len(pairs) != len(seq) // 2:
        errors.append(f"{rel}: failed to match all math-box/table-wrap pairs cleanly")
        return errors

    declared_so_far = set(STANDARD_OPERATORS)
    for idx, (mb, tb) in enumerate(pairs, 1):
        ths = "".join(re.findall(r"<th[^>]*>(.*?)</th>", tb, re.S))
        if "维度" not in ths and "取值" not in ths and "规格" not in ths:
            errors.append(f"{rel}: pair #{idx} variable table missing '维度 / 取值' column header")

        mb_syms = {s.strip() for s in re.findall(r"<mi[^>]*>([^<]+)</mi>", mb)} - DUMMY_LOOP_INDICES
        tb_syms = {s.strip() for s in re.findall(r"<mi[^>]*>([^<]+)</mi>", tb)}
        tb_codes = {s.strip() for s in re.findall(r"<code>([^<]+)</code>", tb)}
        tb_plain = re.sub(r"<[^>]+>", " ", tb)

        missing = set()
        for sym in mb_syms:
            if sym in tb_syms or sym in tb_codes or sym in declared_so_far:
                continue
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])", tb_plain):
                continue
            missing.add(sym)

        if missing:
            errors.append(f"{rel}: pair #{idx} has undeclared <mi> symbols: {sorted(missing)}")
        declared_so_far |= tb_syms | (mb_syms - missing)

    return errors


def main() -> int:
    files = sorted(p for p in NOTES_DIR.rglob("*.html") if not p.name.startswith("_"))
    if not files:
        print("No HTML notes found under notes/", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    for f in files:
        all_errors.extend(audit_file(f))

    if all_errors:
        print(f"AUDIT FAILED ({len(all_errors)} issues):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    deferred_cnt = sum(1 for f in files if f.relative_to(ROOT).as_posix() in DEFERRED_STYLE_NOTES)
    print(
        f"AUDIT PASSED: {len(files)} HTML notes verified "
        f"(0 dangling symbols, 0 banned hype/exclamation marks on active notes; "
        f"{deferred_cnt} legacy monographs explicitly deferred)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
