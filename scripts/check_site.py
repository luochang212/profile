#!/usr/bin/env python3
"""Post-build technical checks for the Hugo site in public/.

Verifies:
- local href/src targets exist under the configured baseURL subpath
- same-page and cross-page fragment links point at existing ids
- JSON-LD blocks parse and do not contain zero-value dates

Standard library only. Run after `hugo`:
    python3 scripts/check_site.py
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

ATTR_RE = re.compile(r"""(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", re.I)
ID_RE = re.compile(r"""\bid\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", re.I)
SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1\s*>", re.I | re.S)
LD_JSON_RE = re.compile(r"""<script\b[^>]*type\s*=\s*["']?application/ld\+json["']?[^>]*>(.*?)</script>""", re.I | re.S)


def load_base(repo_root: Path) -> tuple[str, str]:
    config = (repo_root / "hugo.yml").read_text(encoding="utf-8")
    match = re.search(r'^baseURL:\s*["\']?([^"\'\s]+)', config, re.M)
    if not match:
        raise SystemExit("check_site: baseURL not found in hugo.yml")
    parsed = urllib.parse.urlsplit(match.group(1))
    base_path = parsed.path if parsed.path.endswith("/") else parsed.path + "/"
    return parsed.netloc, base_path


def strip_code(text: str) -> str:
    return SCRIPT_STYLE_RE.sub("", text)


def ids_for(text: str) -> set[str]:
    result: set[str] = set()
    for m in ID_RE.finditer(strip_code(text)):
        value = next(g for g in m.groups() if g is not None)
        result.add(html.unescape(value))
    return result


def url_path_for(page_file: Path, public: Path) -> str:
    rel = page_file.relative_to(public).as_posix()
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    return "/" + rel


def resolve_local_path(ref: str, page_path: str, netloc: str, base_path: str) -> tuple[str | None, str]:
    ref = ref.strip()
    if not ref:
        return None, ""
    if ref.startswith("#"):
        return page_path, ref[1:]

    parsed = urllib.parse.urlsplit(ref)
    if parsed.scheme in ("mailto", "javascript", "data", "tel"):
        return None, ""
    if parsed.scheme or parsed.netloc:
        if parsed.netloc and parsed.netloc != netloc:
            return None, ""
        if not parsed.path.startswith(base_path):
            return None, ""
        return "/" + parsed.path[len(base_path):], parsed.fragment

    joined = urllib.parse.urlsplit(urllib.parse.urljoin("https://site.invalid" + page_path, ref))
    path = joined.path
    if path.startswith(base_path):
        path = "/" + path[len(base_path):]
    return path, joined.fragment


def file_for_path(site_path: str, public: Path) -> Path:
    decoded = urllib.parse.unquote(site_path)
    candidate = public / decoded.lstrip("/")
    if decoded.endswith("/") or candidate.is_dir():
        candidate = candidate / "index.html"
    return candidate


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--public", type=Path, default=repo_root / "public")
    args = parser.parse_args()
    public = args.public.resolve()
    if not public.is_dir():
        print(f"check_site: missing {public}", file=sys.stderr)
        return 2

    netloc, base_path = load_base(repo_root)
    pages = sorted(public.rglob("*.html"))
    page_text = {p: p.read_text(encoding="utf-8", errors="ignore") for p in pages}
    page_ids = {p: ids_for(t) for p, t in page_text.items()}
    errors: list[str] = []
    checked_refs = 0

    for page in pages:
        text = page_text[page]
        page_path = url_path_for(page, public)
        for m in ATTR_RE.finditer(strip_code(text)):
            ref = html.unescape(next(g for g in m.groups() if g is not None))
            target_path, fragment = resolve_local_path(ref, page_path, netloc, base_path)
            if target_path is None:
                continue
            checked_refs += 1
            target_file = file_for_path(target_path, public)
            if not target_file.is_file():
                errors.append(f"{page.relative_to(public)}: broken local ref {ref!r} -> {target_path}")
                continue
            if fragment and target_file.suffix.lower() in (".html", ".htm"):
                frag = urllib.parse.unquote(html.unescape(fragment))
                if frag and frag not in page_ids.get(target_file, set()):
                    errors.append(f"{page.relative_to(public)}: broken anchor {ref!r}")

        for m in LD_JSON_RE.finditer(text):
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError as exc:
                errors.append(f"{page.relative_to(public)}: invalid JSON-LD: {exc}")
                continue
            for obj in data if isinstance(data, list) else [data]:
                if not isinstance(obj, dict):
                    continue
                for field in ("datePublished", "dateModified"):
                    if str(obj.get(field, "")).startswith("0001-01-01"):
                        errors.append(f"{page.relative_to(public)}: JSON-LD {field} is a zero date")

    print(f"check_site: {len(pages)} html pages, {checked_refs} local refs checked")
    if errors:
        print(f"check_site: {len(errors)} problem(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("check_site: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
