#!/usr/bin/env python3
"""Static regression checks for the built Hugo site (public/).

Checks:
- local href/src targets exist under the configured baseURL subpath
- same-page/cross-page fragment links have matching id targets
- content pages have a non-empty <h1>
- JSON-LD blocks parse and contain non-empty BlogPosting headline/description
- search index entries have non-empty titles

Standard library only; run after `hugo`:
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
H1_RE = re.compile(r"<h1\b[^>]*>(.*?)</h1\s*>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title\s*>", re.I | re.S)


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
    clean = strip_code(text)
    result: set[str] = set()
    for m in ID_RE.finditer(clean):
        value = next(g for g in m.groups() if g is not None)
        result.add(html.unescape(value))
    return result


def url_path_for(page_file: Path, public: Path) -> str:
    rel = page_file.relative_to(public).as_posix()
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    return "/" + rel


def resolve_local_path(
    ref: str, page_path: str, netloc: str, base_path: str
) -> tuple[str | None, str]:
    """Return (site-relative path, fragment) for local refs, else (None, '')."""
    ref = ref.strip()
    if not ref or ref.startswith("#"):
        return (page_path if ref.startswith("#") else None), ref[1:] if ref.startswith("#") else ""

    parsed = urllib.parse.urlsplit(ref)
    if parsed.scheme in ("mailto", "javascript", "data", "tel"):
        return None, ""
    if parsed.scheme or parsed.netloc:
        if parsed.netloc and parsed.netloc != netloc:
            return None, ""
        path = parsed.path
        if not path.startswith(base_path):
            return None, ""
        site_path = "/" + path[len(base_path):]
        return site_path, parsed.fragment

    joined = urllib.parse.urlsplit(urllib.parse.urljoin("https://site.invalid" + page_path, ref))
    path = joined.path
    if path.startswith(base_path):
        path = "/" + path[len(base_path):]
    return path, joined.fragment


def file_for_path(site_path: str, public: Path) -> Path:
    decoded = urllib.parse.unquote(site_path)
    rel = decoded.lstrip("/")
    candidate = public / rel
    if decoded.endswith("/"):
        candidate = candidate / "index.html"
    elif candidate.is_dir():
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
    page_ids: dict[Path, set[str]] = {}
    page_text: dict[Path, str] = {}
    errors: list[str] = []
    checked_refs = 0

    for page in pages:
        text = page.read_text(encoding="utf-8", errors="ignore")
        page_text[page] = text
        page_ids[page] = ids_for(text)

    for page in pages:
        text = page_text[page]
        page_path = url_path_for(page, public)
        clean = strip_code(text)

        for m in ATTR_RE.finditer(clean):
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

        # Content pages must expose a real heading and title.
        if "post-single" in clean:
            h1s = [html.unescape(TAG_RE.sub("", h)).strip() for h in H1_RE.findall(clean)]
            if not h1s or not any(h1s):
                errors.append(f"{page.relative_to(public)}: empty/missing <h1>")
            title_match = TITLE_RE.search(clean)
            if not title_match or not html.unescape(title_match.group(1)).strip():
                errors.append(f"{page.relative_to(public)}: empty/missing <title>")

        for m in LD_JSON_RE.finditer(text):
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError as exc:
                errors.append(f"{page.relative_to(public)}: invalid JSON-LD: {exc}")
                continue
            objects = data if isinstance(data, list) else [data]
            for obj in objects:
                if isinstance(obj, dict) and obj.get("@type") == "BlogPosting":
                    for field in ("headline", "name", "description"):
                        if not str(obj.get(field, "")).strip():
                            errors.append(f"{page.relative_to(public)}: JSON-LD BlogPosting missing {field}")
                    for field in ("datePublished", "dateModified"):
                        if str(obj.get(field, "")).startswith("0001-01-01"):
                            errors.append(f"{page.relative_to(public)}: JSON-LD {field} is zero date")

    # The About pages are translated prose but must list the same repos.
    about_en = public / "about" / "index.html"
    about_zh = public / "zh" / "about" / "index.html"
    if about_en.is_file() and about_zh.is_file():
        repo_re = re.compile(r"https://github\.com/luochang212/[A-Za-z0-9_.-]+")
        repos_en = set(repo_re.findall(strip_code(about_en.read_text(encoding="utf-8", errors="ignore"))))
        repos_zh = set(repo_re.findall(strip_code(about_zh.read_text(encoding="utf-8", errors="ignore"))))
        if repos_en != repos_zh:
            only_en = sorted(repos_en - repos_zh)
            only_zh = sorted(repos_zh - repos_en)
            errors.append(
                "about pages list different GitHub repos "
                f"(en-only={only_en}, zh-only={only_zh})"
            )

    for index_file in sorted(public.rglob("index.json")):
        try:
            entries = json.loads(index_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{index_file.relative_to(public)}: invalid JSON: {exc}")
            continue
        if not isinstance(entries, list):
            continue
        for item in entries:
            if isinstance(item, dict) and not str(item.get("title", "")).strip():
                errors.append(f"{index_file.relative_to(public)}: search entry has empty title")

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
