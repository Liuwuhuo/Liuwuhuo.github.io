#!/usr/bin/env python3
"""Primary-source acquisition, TeX unpacker, PDF figure cropper, and standalone packer.

Zero third-party dependencies beyond system `pdftoppm`/`git` and `Pillow` (with PNG fallback).

Subcommands:
  1) fetch:
     Download arXiv metadata + TeX source (.tar.gz -> merged_source.tex) + PDF,
     extract homepage text, and optionally shallow-clone discovered/explicit GitHub repo.
  2) render-pages:
     Render selected PDF pages to PNG via `pdftoppm` for visual bbox inspection.
  3) crop-pdf:
     Crop normalized bbox `x0,y0,x1,y1` (0..1) from a PDF page at high DPI and
     compress to lightweight `.webp` (or `.png`) for `Liuwuhuo.github.io/assets/figs/<slug>/`.
  4) pack-standalone:
     Bundle a `Liuwuhuo.github.io/notes/.../*.html` note (shared CSS/JS + local WebP figs)
     into a 100% single-file offline `.html` with Base64 data URIs when offline sharing is needed.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import io
import json
import mimetypes
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image

UA = "Mozilla/5.0 (X11; Linux x86_64) RoboLibrary-PaperDeepDive/2.0"
ARXIV_ID_RE = re.compile(r"(?:arxiv\.org/(?:abs|pdf|html|e-print|src)/|arXiv:|^)(\d{4}\.\d{4,5})(?:v\d+)?", re.I)
GITHUB_URL_RE = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)")
TEX_INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")


def _http_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _extract_arxiv_id(raw: str) -> str | None:
    m = ARXIV_ID_RE.search(raw.strip())
    return m.group(1) if m else None


def _fetch_arxiv_meta(arxiv_id: str) -> dict[str, Any]:
    url = f"http://export.arxiv.org/api/query?id_list={arxiv_id}"
    xml_bytes = _http_bytes(url, timeout=20)
    root = ET.fromstring(xml_bytes)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entry = root.find("a:entry", ns)
    if entry is None:
        return {"arxiv_id": arxiv_id}
    title = re.sub(r"\s+", " ", (entry.findtext("a:title", "", ns) or "")).strip()
    summary = re.sub(r"\s+", " ", (entry.findtext("a:summary", "", ns) or "")).strip()
    authors = [
        (a.findtext("a:name", "", ns) or "").strip()
        for a in entry.findall("a:author", ns)
    ]
    published = (entry.findtext("a:published", "", ns) or "")[:10]
    updated = (entry.findtext("a:updated", "", ns) or "")[:10]
    return {
        "arxiv_id": arxiv_id,
        "title": title,
        "authors": [a for a in authors if a],
        "published": published,
        "updated": updated,
        "abstract": summary,
    }


def _unpack_tex_bundle(bundle: bytes, tex_dir: Path) -> Path | None:
    tex_dir.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(fileobj=io.BytesIO(bundle), mode="r:*") as tf:
            for member in tf.getmembers():
                target = (tex_dir / member.name).resolve()
                if not str(target).startswith(str(tex_dir.resolve())):
                    continue
                tf.extract(member, tex_dir)
    except tarfile.ReadError:
        try:
            raw_tex = gzip.decompress(bundle)
            (tex_dir / "main.tex").write_bytes(raw_tex)
        except OSError:
            return None

    tex_files = sorted(tex_dir.rglob("*.tex"))
    if not tex_files:
        return None
    candidates = [
        p for p in tex_files
        if "\\documentclass" in p.read_text(encoding="utf-8", errors="ignore")
    ]
    if not candidates:
        return max(tex_files, key=lambda p: p.stat().st_size)
    for c in candidates:
        if c.name.lower() in {"main.tex", "paper.tex", "ms.tex", "root.tex"}:
            return c
    return max(candidates, key=lambda p: p.stat().st_size)


def _merge_tex(entry_tex: Path, root_dir: Path, visited: set[Path] | None = None) -> str:
    if visited is None:
        visited = set()
    resolved = entry_tex.resolve()
    if resolved in visited or not resolved.exists():
        return ""
    visited.add(resolved)
    content = resolved.read_text(encoding="utf-8", errors="ignore")

    def _repl(match: re.Match[str]) -> str:
        rel = match.group(1).strip()
        cand = (resolved.parent / rel)
        if not cand.suffix:
            cand = cand.with_suffix(".tex")
        if not cand.exists():
            cand = root_dir / (rel if rel.endswith(".tex") else f"{rel}.tex")
        if cand.exists():
            sub = _merge_tex(cand, root_dir, visited)
            return f"\n% === BEGIN INPUT: {rel} ===\n{sub}\n% === END INPUT: {rel} ===\n"
        return match.group(0)

    return TEX_INPUT_RE.sub(_repl, content)


def _discover_github_repos(*texts: str) -> list[str]:
    repos: list[str] = []
    skip_owners = {"topics", "orgs", "settings", "features", "about", "goodfeli", "latex3", "pgf-tikz"}
    for t in texts:
        cleaned = re.sub(r"(?m)^\s*%.*$", "", t or "")
        for m in GITHUB_URL_RE.finditer(cleaned):
            slug = m.group(1).rstrip(".,;)}]'\"")
            if slug.endswith(".git"):
                slug = slug[:-4]
            owner = slug.split("/")[0].lower()
            if owner in skip_owners:
                continue
            url = f"https://github.com/{slug}"
            if url not in repos:
                repos.append(url)
    return repos


def cmd_fetch(args: argparse.Namespace) -> int:
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    inp = args.input.strip()
    manifest: dict[str, Any] = {"input": inp, "out_dir": str(out_dir)}

    local_path = Path(inp).expanduser()
    arxiv_id = _extract_arxiv_id(inp)

    if local_path.exists() and local_path.suffix.lower() == ".pdf":
        pdf_dest = out_dir / "paper.pdf"
        if local_path.resolve() != pdf_dest:
            shutil.copy2(local_path, pdf_dest)
        manifest["pdf"] = str(pdf_dest)
        arxiv_id = arxiv_id or _extract_arxiv_id(local_path.name)
    elif inp.startswith("http") and not arxiv_id:
        html = _http_bytes(inp, timeout=25).decode("utf-8", errors="ignore")
        (out_dir / "homepage.html").write_text(html, encoding="utf-8")
        clean_txt = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
        clean_txt = re.sub(r"<[^>]+>", " ", clean_txt)
        clean_txt = re.sub(r"\s+", " ", clean_txt).strip()
        (out_dir / "homepage.txt").write_text(clean_txt, encoding="utf-8")
        manifest["homepage_text"] = str(out_dir / "homepage.txt")
        arxiv_id = _extract_arxiv_id(html)
        manifest["discovered_repos"] = _discover_github_repos(html)

    merged_tex_str = ""
    if arxiv_id:
        meta = _fetch_arxiv_meta(arxiv_id)
        manifest["meta"] = meta
        pdf_dest = out_dir / "paper.pdf"
        if not pdf_dest.exists():
            pdf_bytes = _http_bytes(f"https://arxiv.org/pdf/{arxiv_id}.pdf", timeout=60)
            pdf_dest.write_bytes(pdf_bytes)
        manifest["pdf"] = str(pdf_dest)

        try:
            tex_bundle = _http_bytes(f"https://arxiv.org/e-print/{arxiv_id}", timeout=60)
            tex_dir = out_dir / "tex"
            main_tex = _unpack_tex_bundle(tex_bundle, tex_dir)
            if main_tex is not None:
                manifest["main_tex"] = str(main_tex)
                merged_tex_str = _merge_tex(main_tex, tex_dir)
                merged_path = out_dir / "merged_source.tex"
                merged_path.write_text(merged_tex_str, encoding="utf-8")
                manifest["merged_tex"] = str(merged_path)
                figs = [
                    str(p.relative_to(tex_dir))
                    for p in sorted(tex_dir.rglob("*"))
                    if p.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".eps"}
                ]
                manifest["tex_figures"] = figs
        except Exception as exc:
            manifest["tex_warning"] = str(exc)

    repos = _discover_github_repos(
        args.repo or "",
        (manifest.get("meta") or {}).get("abstract", ""),
        merged_tex_str,
    )
    if manifest.get("discovered_repos"):
        for r in manifest["discovered_repos"]:
            if r not in repos:
                repos.append(r)
    manifest["discovered_repos"] = repos

    repo_to_clone = args.repo or (repos[0] if (args.clone_repo and repos) else None)
    if repo_to_clone and args.clone_repo:
        repo_dir = out_dir / "repo"
        if not repo_dir.exists():
            subprocess.run(
                ["git", "clone", "--depth", "1", repo_to_clone, str(repo_dir)],
                check=False,
            )
        if (repo_dir / ".git").exists():
            sha = subprocess.check_output(
                ["git", "-C", str(repo_dir), "rev-parse", "--short=8", "HEAD"],
                text=True,
            ).strip()
            manifest["cloned_repo"] = {"url": repo_to_clone, "path": str(repo_dir), "commit": sha}

    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


def _parse_pages(spec: str) -> list[int]:
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    return sorted(set(pages))


def _render_single_page_png(pdf_path: Path, page: int, dpi: int, dest_png: Path) -> Path:
    dest_png.parent.mkdir(parents=True, exist_ok=True)
    prefix = dest_png.with_suffix("")
    subprocess.run(
        [
            "pdftoppm",
            "-png",
            "-r",
            str(dpi),
            "-f",
            str(page),
            "-l",
            str(page),
            "-singlefile",
            str(pdf_path),
            str(prefix),
        ],
        check=True,
    )
    return prefix.with_suffix(".png")


def cmd_render_pages(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered = []
    for p in _parse_pages(args.pages):
        out_png = out_dir / f"page_{p:02d}.png"
        _render_single_page_png(pdf_path, p, args.dpi, out_png)
        rendered.append(str(out_png))
    print(json.dumps({"rendered": rendered}, indent=2))
    return 0


def cmd_crop_pdf(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf).resolve()
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    coords = [float(x.strip()) for x in args.bbox.split(",")]
    if len(coords) != 4:
        raise ValueError("--bbox must be 4 normalized floats: x0,y0,x1,y1 in [0, 1]")
    x0, y0, x1, y1 = coords
    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError(f"Invalid normalized bbox: {coords}")

    with tempfile.TemporaryDirectory() as tmp:
        page_png = _render_single_page_png(pdf_path, args.page, args.dpi, Path(tmp) / "page.png")
        with Image.open(page_png) as im:
            w, h = im.size
            box = (round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h))
            cropped = im.crop(box)
            if args.pad > 0:
                bg = Image.new("RGB", (cropped.width + 2 * args.pad, cropped.height + 2 * args.pad), (255, 255, 255))
                bg.paste(cropped.convert("RGB"), (args.pad, args.pad))
                cropped = bg
            if cropped.width > args.max_width:
                new_h = round(cropped.height * (args.max_width / cropped.width))
                cropped = cropped.resize((args.max_width, new_h), Image.Resampling.LANCZOS)

            if out_path.suffix.lower() == ".webp":
                cropped.save(out_path, "WEBP", quality=args.quality, method=6)
            else:
                cropped.save(out_path, optimize=True)

    size_kb = out_path.stat().st_size / 1024.0
    with Image.open(out_path) as out_im:
        ow, oh = out_im.size
    print(json.dumps({"out": str(out_path), "width": ow, "height": oh, "size_kb": round(size_kb, 1)}))
    return 0


def cmd_convert_fig(args: argparse.Namespace) -> int:
    src_path = Path(args.src).resolve()
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        if src_path.suffix.lower() == ".pdf":
            img_path = _render_single_page_png(src_path, 1, args.dpi, Path(tmp) / "fig.png")
        else:
            img_path = src_path
        with Image.open(img_path) as im:
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                rgba = im.convert("RGBA")
                bg.paste(rgba, mask=rgba.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
            from PIL import ImageChops
            bg_white = Image.new("RGB", im.size, (255, 255, 255))
            diff = ImageChops.difference(im, bg_white).convert("L").point(lambda x: 255 if x > 8 else 0)
            bbox = diff.getbbox()
            if bbox:
                pad = 16
                im = im.crop((
                    max(0, bbox[0] - pad),
                    max(0, bbox[1] - pad),
                    min(im.width, bbox[2] + pad),
                    min(im.height, bbox[3] + pad),
                ))
            if im.width > args.max_width:
                im = im.resize((args.max_width, round(im.height * args.max_width / im.width)), Image.Resampling.LANCZOS)
            if out_path.suffix.lower() == ".webp":
                im.save(out_path, "WEBP", quality=args.quality, method=6)
            else:
                im.save(out_path, optimize=True)
            ow, oh = im.size
    print(json.dumps({"out": str(out_path), "width": ow, "height": oh, "size_kb": round(out_path.stat().st_size / 1024.0, 1)}))
    return 0


def cmd_pack_standalone(args: argparse.Namespace) -> int:
    html_path = Path(args.html).resolve()
    out_path = Path(args.out).resolve()
    base_dir = html_path.parent
    html = html_path.read_text(encoding="utf-8")

    def _inline_css(m: re.Match[str]) -> str:
        href = m.group(1)
        if href.startswith(("http://", "https://")):
            return m.group(0)
        css_file = (base_dir / href).resolve()
        if css_file.exists():
            return f"<style>\n{css_file.read_text(encoding='utf-8')}\n</style>"
        return m.group(0)

    def _inline_js(m: re.Match[str]) -> str:
        src = m.group(1)
        if src.startswith(("http://", "https://")):
            return m.group(0)
        js_file = (base_dir / src).resolve()
        if js_file.exists():
            return f"<script>\n{js_file.read_text(encoding='utf-8')}\n</script>"
        return m.group(0)

    def _inline_img(m: re.Match[str]) -> str:
        prefix, src, suffix = m.group(1), m.group(2), m.group(3)
        if src.startswith(("data:", "http://", "https://")):
            return m.group(0)
        img_file = (base_dir / src).resolve()
        if img_file.exists():
            mime = mimetypes.guess_type(img_file.name)[0] or "image/webp"
            b64 = base64.b64encode(img_file.read_bytes()).decode("ascii")
            return f"{prefix}data:{mime};base64,{b64}{suffix}"
        return m.group(0)

    html = re.sub(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"[^>]*/?>', _inline_css, html)
    html = re.sub(r'<script[^>]+src="([^"]+)"[^>]*></script>', _inline_js, html)
    html = re.sub(r'(<img[^>]+src=")([^"]+)(")', _inline_img, html)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(json.dumps({"standalone_html": str(out_path), "size_kb": round(out_path.stat().st_size / 1024.0, 1)}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Paper Deep Dive source & figure toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="Fetch arXiv TeX + PDF + metadata + optional GitHub repo")
    f.add_argument("--input", required=True, help="arXiv ID/URL, project homepage URL, or local PDF path")
    f.add_argument("--out", required=True, help="Scratch output directory, e.g. /tmp/paper-read/<slug>")
    f.add_argument("--repo", default="", help="Explicit GitHub repo URL override")
    f.add_argument("--clone-repo", action="store_true", help="Shallow-clone discovered or explicit GitHub repo")
    f.set_defaults(func=cmd_fetch)

    rp = sub.add_parser("render-pages", help="Render PDF pages to PNG to visually inspect figure coordinates")
    rp.add_argument("--pdf", required=True)
    rp.add_argument("--pages", required=True, help="Comma/range page numbers (1-indexed), e.g. '1,2,6-8'")
    rp.add_argument("--dpi", type=int, default=150)
    rp.add_argument("--out", required=True)
    rp.set_defaults(func=cmd_render_pages)

    cp = sub.add_parser("crop-pdf", help="Crop normalized bbox from PDF page into crisp WebP/PNG")
    cp.add_argument("--pdf", required=True)
    cp.add_argument("--page", type=int, required=True, help="1-indexed PDF page number")
    cp.add_argument("--bbox", required=True, help="Normalized x0,y0,x1,y1 in [0,1]")
    cp.add_argument("--dpi", type=int, default=240)
    cp.add_argument("--pad", type=int, default=8, help="White border padding in pixels")
    cp.add_argument("--max-width", type=int, default=1280)
    cp.add_argument("--quality", type=int, default=84)
    cp.add_argument("--out", required=True, help="Output .webp or .png path")
    cp.set_defaults(func=cmd_crop_pdf)

    cf = sub.add_parser("convert-fig", help="Convert extracted TeX vector PDF/PNG figure into lightweight WebP")
    cf.add_argument("--src", required=True, help="Input .pdf/.png/.jpg figure from unpacked TeX dir")
    cf.add_argument("--dpi", type=int, default=240)
    cf.add_argument("--max-width", type=int, default=1280)
    cf.add_argument("--quality", type=int, default=84)
    cf.add_argument("--out", required=True, help="Output .webp path")
    cf.set_defaults(func=cmd_convert_fig)

    ps = sub.add_parser("pack-standalone", help="Bundle note HTML + CSS/JS + WebP figs into single offline HTML")
    ps.add_argument("--html", required=True)
    ps.add_argument("--out", required=True)
    ps.set_defaults(func=cmd_pack_standalone)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
