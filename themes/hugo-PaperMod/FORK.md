# Fork notes

This directory is a **vendored, locally modified fork** of
[hugo-PaperMod](https://github.com/adityatelange/hugo-PaperMod), committed
directly into this repo (no submodule, no fork remote). The exact upstream
base commit was not recorded at vendoring time; the tree corresponds to the
upstream generation that required Hugo ≥ 0.146.0 (theme.toml `min_version`
has since been raised locally to 0.158.0).

## Local modifications on top of upstream

- **Search**: Fuse.js removed (`assets/js/fuse.basic.min.js` deleted);
  `assets/js/fastsearch.js` is a dependency-free client-side engine (weighted
  exact matching + typo-tolerant fallback), configured via `params.search`
  with legacy `params.fuseOpts` keys partially honored. `layouts/index.json`
  builds a configurable per-language index.
- **Hugo 0.158+ API migration**: `.Language.LanguageDirection` →
  `.Language.Direction`, min-version floor raised, templates moved to the
  newer layout primitives (`templates/stylesheet.html`,
  `templates/_funcs/main-section-pages.html`).
- **CSS bundling** refactored into a cached partial
  (`templates/stylesheet.html`, called via `partialCached` from head.html).
- **Language switcher**: `_partials/header.html` links to the current page's
  translation in the target language (falling back to that language's home
  page), instead of always linking to the translated home page via
  `site.Home.Translations`.
- **Anchor handler hardening**: `_partials/footer.html` looks up fragments
  with `getElementById` (escaping-safe), falls back to native navigation when
  the target is missing, drops deprecated `substr`, and replaces `#top` with
  `location.pathname + location.search` instead of `" "`.
- **JSON-LD dates**: `templates/schema_json.html` omits `datePublished` /
  `dateModified` when Hugo's dates are zero instead of emitting `0001-01-01`.
- **Perf / a11y**: debounced menu-scroll persistence, rAF-throttled
  top-link, focus management for anchors, `fetchpriority`/`decoding` on
  covers and content images, intrinsic width/height for content images.
- Theme `.github/` and README reflect the local floor; they are inert in
  this repo (GitHub reads only the root `.github/`).

## Sync strategy

There is none yet — updating upstream means manual re-porting. Current
decision: keep the vendored fork as-is and document local edits here; revisit
before the next major Hugo or PaperMod upgrade. Options, in order of effort:

1. Reset this directory to upstream and move local changes into **site-level
   overrides** (`layouts/`, `assets/` at repo root shadow theme paths),
   keeping only unavoidable in-place edits documented here (not currently the
   state of this directory).
2. Fork PaperMod on GitHub, push the local state as a branch with the base
   upstream commit recorded, merge upstream from there.

When touching this directory, update this file with what changed and why.
