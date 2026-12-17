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
```

## Layout

- `hugo.yml` — site config. `params.search` keys (fields / contentLength /
  limit / fuzzy / casesensitive) drive the client-side search; see the
  commented defaults there.
- `content/*.md` + `*.zh.md` — three pages in two languages (`now`, `picks`,
  `about`). The Chinese language key is `zh`.
- `static/images/` — gallery assets. Reference them with leading-slash-free
  paths so `absURL` adds the `/profile/` subpath (see `layouts/_shortcodes/pic.html`).
- `layouts/` (site level) — overrides/extends the theme: render-link hook,
  `pic` shortcode, `extend_footer` script, gallery CSS in
  `assets/css/extended/`. Prefer adding site-level overrides here over
  editing `themes/hugo-PaperMod/` in place; see that directory's `FORK.md`.

## Search

The search engine is wired up (per-language `index.json` is built) but no
page exposes it yet — add `content/search.md` with `layout: search` to
enable, and the machinery in the theme activates.

## Theme

`themes/hugo-PaperMod/` is a vendored, locally modified fork of
[hugo-PaperMod](https://github.com/adityatelange/hugo-PaperMod). Read
[themes/hugo-PaperMod/FORK.md](themes/hugo-PaperMod/FORK.md) before updating
or modifying it.

## Note on URLs

The Chinese language key was renamed `cn` → `zh` (valid BCP47); old
`/profile/cn/...` URLs are no longer redirected.
