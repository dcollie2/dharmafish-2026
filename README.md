# The Bodhisattvas of Babylon (dharmafish.org), restored

An English-language fan site about Akvarium (Аквариум) and Boris Grebenshikov, written
2001–2015 and rebuilt in 2026 as a static site from the last database dump (April 2023).

## What is here

| Path | What |
|---|---|
| `data/*.json` | Site content exported from the 2023 Postgres dump: albums, songs, tracks, translations, musicians, gigs, categories, ratings, thoughts, pages, wishes. Account tables and translator email addresses were left out on purpose. |
| `data/sections/` | Optional extra sections (glossary, resources…), see the README there. |
| `build.py` | The generator. Standard-library Python 3 only. |
| `static/` | CSS, JS and images copied into the site as-is. |
| `scripts/fetch_images.py` | Recovers album covers, wish illustrations and old inline images from the Wayback Machine. |

## Build locally

```sh
python3 build.py                       # writes _site/ for serving at /
SITE_BASE=/dharmafish/ python3 build.py  # for a project page on GitHub Pages
python3 -m http.server -d _site 8000
```

## Deploy

Every push to `main` builds and deploys to GitHub Pages (`.github/workflows/deploy.yml`).
Run the **Fetch images from the Wayback Machine** workflow once to pull archived images
into the repo; it redeploys when done. Albums without an archived cover get a generated
placeholder.

When the dharmafish.org domain is back: add it under Settings → Pages → Custom domain,
and set the repository variable `SITE_BASE` to `/`.
