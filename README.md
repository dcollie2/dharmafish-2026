# The Bodhisattvas of Babylon (dharmafish.org), restored

Live at [dharmafish.com](https://dharmafish.com/).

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

## Analytics

Page views go to [GoatCounter](https://dharmafish.goatcounter.com) (the same service police-cop.com uses) via a script tag in the page template in `build.py`. It sets no cookies and skips localhost, so it needs no consent notice.

## Deploy

Every push to `main` builds and deploys to GitHub Pages (`.github/workflows/deploy.yml`),
served at dharmafish.com (DNS on Cloudflare, records set to "DNS only").
Run the **Fetch images from the Wayback Machine** workflow once to pull archived images
into the repo; it redeploys when done. Albums without an archived cover get a generated
placeholder.

The base path comes from GitHub Pages itself: `/` with the custom domain attached
(Settings → Pages → Custom domain), `/dharmafish-2026/` without it. A repository variable
`SITE_BASE` overrides it. If the custom domain is ever changed, re-run the deploy workflow
so links are rebuilt for the new path.

## Share image, icons and search metadata

Every page gets a description, canonical URL (on `SITE_URL`, default `https://dharmafish.com`),
Open Graph and Twitter card tags pointing at `static/img/share.jpg` (1200×630), plus PNG icons
and a web manifest. The build also writes `robots.txt` and `sitemap.xml`; the search page and
404 are marked `noindex` and left out of the sitemap. To change the share image or icons, edit
`scripts/social/*.html` and run `node scripts/make_social_images.js` (needs Playwright), then
commit the PNG/JPEG files it writes.
