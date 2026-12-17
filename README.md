# StellarTide — profile

Personal profile site (EN / 中文), deployed to GitHub Pages at
<https://www.luochang.ink/profile/> on push to `main`
(the old luochang212.github.io URLs redirect there).

## Build

Requires **Hugo extended ≥ 0.158.0** (CI pins 0.172.3; the theme errors out
below 0.158).

```sh
hugo server -D                    # local preview
hugo --minify                     # production build into public/
python3 scripts/check_site.py     # validate built links, anchors, headings, JSON-LD
```

CI (`.github/workflows/ci.yml`) builds and runs `check_site.py` on every pull
request and on `main`; the deploy workflow deploys from `hugo.yml`'s `baseURL`.

## Content conventions

- Every page needs `title` and `description` front matter — the page `<h1>`,
  `<title>`, social metadata and JSON-LD all derive from them.
- Pages are paired by filename (`about.md` / `about.zh.md`); the Chinese
  language key is `zh`.
- `data/picks.yaml` is the single source for the Picks gallery (books, music,
  creators); render a section with `{{< gallery "books" >}}` etc. Both
  language versions read the same data.
- `content/about.md` and `about.zh.md` keep translated prose; their GitHub
  repository link sets are checked for parity by `check_site.py`.

## Layout

- `hugo.yml` — site config (`baseURL`, languages/locales, menus, profile mode,
  shared social icons). `params.search` keys (fields / contentLength / limit /
  fuzzy / casesensitive) are documented in a commented block.
- `content/*.md` + `*.zh.md` — three pages in two languages (`now`, `picks`,
  `about`).
- `data/picks.yaml` — shared gallery entries.
- `static/images/` — gallery assets. Reference them with leading-slash-free
  paths so `absURL` adds the `/profile/` subpath (see
  `layouts/_partials/linked-image.html`).
- `layouts/` (site level) — overrides/extends the theme: render-link hook,
  `pic` and `gallery` shortcodes, shared linked-image partial, `extend_footer`
  script. Prefer adding site-level overrides here over editing
  `themes/hugo-PaperMod/` in place; see that directory's `FORK.md`.
- `assets/css/extended/` — site CSS bundled by the theme (gallery grids, page
  title style).
- `scripts/check_site.py` — dependency-free post-build validation.

## Search

The search engine is wired up (per-language `index.json` is built) but no
page exposes it yet — add `content/search.md` with `layout: search` to
enable, and the machinery in the theme activates. This is intentionally left
dormant for now (no menu entry or search page).

## Theme

`themes/hugo-PaperMod/` is a vendored, locally modified fork of
[hugo-PaperMod](https://github.com/adityatelange/hugo-PaperMod). Read
[themes/hugo-PaperMod/FORK.md](themes/hugo-PaperMod/FORK.md) before updating
or modifying it.

## Note on URLs

The Chinese language key was renamed `cn` → `zh` (valid BCP47). Old
`/profile/cn/...` URLs redirect to the matching `/profile/zh/...` page via
static redirects under `static/cn/`.
