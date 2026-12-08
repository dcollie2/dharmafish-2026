#!/usr/bin/env python3
"""Static site generator for The Bodhisattvas of Babylon (dharmafish.org).

Reads data/*.json (exported from the 2023 Postgres dump) and writes _site/.
No dependencies beyond the Python 3 standard library.

    python3 build.py                 # base path from SITE_BASE env, default "/"
    SITE_BASE=/dharmafish/ python3 build.py

Extra sections: drop a JSON file into data/sections/ (see README) and it is
rendered as its own section with a list page and one page per entry.
"""
import html, json, os, re, shutil, unicodedata
from collections import defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
STATIC = os.path.join(ROOT, "static")
OUT = os.path.join(ROOT, "_site")
BASE = os.environ.get("SITE_BASE", "/")
if not BASE.endswith("/"):
    BASE += "/"
SITE_TITLE = "The Bodhisattvas of Babylon"
TAGLINE = "Truth. Enlightenment. Akvarium."


def load(name):
    with open(os.path.join(DATA, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def u(path=""):
    return BASE + path.lstrip("/")


def esc(s):
    return html.escape(s or "", quote=True)


def num(v, default=10**9):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def strip_tags(s):
    s = re.sub(r"<br\s*/?>|</p>|</li>|</div>", " ", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def slugify(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "item"


# ---------------------------------------------------------------- data
albums = {a["id"]: a for a in load("albums")}
songs = {s["id"]: s for s in load("songs")}
musicians = {m["id"]: m for m in load("musicians")}
categories = sorted(load("categories"), key=lambda c: num(c["order_number"]))
cat_by_id = {c["id"]: c for c in categories}
ratings = sorted(load("ratings"), key=lambda r: num(r["id"]))
rating_by_id = {r["id"]: r for r in ratings}
pages = {p["slug"]: p for p in load("pages")}
thoughts = load("thoughts")
wishes = sorted(load("wishes"), key=lambda w: num(w["order_number"]))
translations = load("translations")
visitor = {r["cacheable_id"]: r for r in load("rating_caches")
           if r["cacheable_type"] == "Album" and r["dimension"] == "quality"}

tracks_by_album = defaultdict(list)
albums_by_song = defaultdict(list)
for t in load("tracks"):
    if t["album_id"] in albums and t["song_id"] in songs:
        tracks_by_album[t["album_id"]].append(t)
        albums_by_song[t["song_id"]].append(t["album_id"])
for v in tracks_by_album.values():
    v.sort(key=lambda t: num(t["track_number"]))

gigs_by_album = defaultdict(list)
gigs_by_musician = defaultdict(list)
for g in load("gigs"):
    if g["album_id"] in albums and g["musician_id"] in musicians:
        gigs_by_album[g["album_id"]].append(g)
        gigs_by_musician[g["musician_id"]].append(g)
for v in gigs_by_album.values():
    v.sort(key=lambda g: num(g["order_number"]))

trans_by_song = defaultdict(list)
for t in translations:
    if t["song_id"] in songs:
        trans_by_song[t["song_id"]].append(t)

albums_by_cat = defaultdict(list)
for a in albums.values():
    albums_by_cat[a["category_id"]].append(a)


def album_sort(a):
    return (num(a["order_number"]), num(a["release_year"]), (a["title"] or "").lower())


for v in albums_by_cat.values():
    v.sort(key=album_sort)


def year(a):
    y = (a.get("release_year") or "").strip()
    return y if y and y != "0" else ""


def musician_name(m):
    return " ".join(x for x in [(m["first_name"] or "").strip(), (m["last_name"] or "").strip()] if x)


def musician_ru(m):
    return " ".join(x for x in [(m["first_name_russian"] or "").strip(), (m["last_name_russian"] or "").strip()] if x)


def song_label(s):
    """English title first when there is one, Russian alongside."""
    ru = (s["title"] or "").strip()
    en = (s["english_title"] or "").strip()
    return en or ru, (ru if en and en != ru else "")


# ---------------------------------------------------------------- images
BOBINA = "img/bobina-jupiter-203.jpg"
BOBINA_CREDIT = ('Tape-only release. Photo: Jupiter-203-stereo reel-to-reel recorder (Kyiv, 1979) by PVE, '
                 '<a href="https://commons.wikimedia.org/wiki/File:%D0%9A%D0%B0%D1%82%D1%83%D1%88%D0%B5%D1%87%D0%BD%D1%8B%D0%B9_%D0%BC%D0%B0%D0%B3%D0%BD%D0%B8%D1%82%D0%BE%D1%84%D0%BE%D0%BD_%22%D0%AE%D0%BF%D0%B8%D1%82%D0%B5%D1%80-203-%D1%81%D1%82%D0%B5%D1%80%D0%B5%D0%BE%22.jpg" rel="noopener">Wikimedia Commons</a>, '
                 '<a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="noopener">CC BY-SA 4.0</a>.')


TAPE_ONLY = set(load("tape_only")["ids"]) if os.path.exists(os.path.join(DATA, "tape_only.json")) else set()


def is_bobina(a):
    return (a.get("cover_file_name") or "").lower() == "bobina.gif" or a["id"] in TAPE_ONLY


def cover_file(a):
    if is_bobina(a) and os.path.exists(os.path.join(STATIC, BOBINA)):
        return BOBINA
    for ext in ("jpg", "jpeg", "png", "gif", "webp"):
        if os.path.exists(os.path.join(STATIC, "img/covers", f"{a['id']}.{ext}")):
            return f"img/covers/{a['id']}.{ext}"
    return None


def wish_file(w):
    for ext in ("jpg", "jpeg", "png", "gif", "webp"):
        if os.path.exists(os.path.join(STATIC, "img/wishes", f"{w['id']}.{ext}")):
            return f"img/wishes/{w['id']}.{ext}"
    return None


PLACEHOLDER_COLORS = ["#0f5e5c", "#7a1f2b", "#8a5a12", "#3c4f7a", "#5b3a6b", "#2f6b3a"]


def cover_html(a, cls="cover"):
    f = cover_file(a)
    alt = esc(f"Cover of {a['title'].strip()}")
    if f:
        return f'<img class="{cls}" src="{u(f)}" alt="{alt}" loading="lazy">'
    color = PLACEHOLDER_COLORS[num(a["id"], 0) % len(PLACEHOLDER_COLORS)]
    title = esc(a["title"].strip())
    ru = esc((a["russian_title"] or "").strip())
    return (f'<div class="{cls} placeholder" style="--ph:{color}" role="img" aria-label="{alt} (not archived)">'
            f'<span class="ph-title">{title}</span>{f"<span class=ph-ru>{ru}</span>" if ru and ru != title else ""}'
            f'<span class="ph-mark">☸</span></div>')


# ---------------------------------------------------------------- legacy HTML cleanup
LEGACY_IMG = {}  # legacy image URL -> local path (filled by scripts/legacy-images.json if present)
_legacy_manifest = os.path.join(ROOT, "scripts", "legacy-images.json")
if os.path.exists(_legacy_manifest):
    for item in json.load(open(_legacy_manifest, encoding="utf-8")):
        if os.path.exists(os.path.join(STATIC, item["path"])):
            for k in item["match"]:
                LEGACY_IMG[k] = item["path"]

OLD_IDS = {"album": {}, "song": {}, "musician": {}}
if os.path.exists(os.path.join(DATA, "old_id_map.json")):
    OLD_IDS = load("old_id_map")
OLD_SECTIONS = {"1012": "resources/", "1013": "pages/introduction/", "1014": "wishes/", "1015": "musicians/",
                "1018": "categories/", "1019": "songs/", "1021": "translations/", "1022": "", "1024": "thoughts/",
                "1030": "glossary/", "1031": "timeline/"}

INTERNAL = re.compile(
    r'^(?:(?:\.\./)+|/|https?://(?:www\.)?dharmafish\.(?:org|com)/)'
    r'(albums|songs|musicians|categories|translations|wishes|pages)(?:/([\w-]+))?/?$')


def rewrite_href(h):
    h = h.strip().replace("&rdquo;", "").replace("”", "")
    m = INTERNAL.match(h)
    if m:
        kind, ident = m.groups()
        if kind == "albums" and ident in albums:
            return u(f"albums/{ident}/")
        if kind == "songs" and ident in songs:
            return u(f"songs/{ident}/")
        if kind == "musicians" and ident in musicians:
            return u(f"musicians/{ident}/")
        if kind == "categories":
            return u(f"categories/{ident}/" if ident in cat_by_id else "categories/")
        if kind == "pages" and ident in pages:
            return u(f"pages/{ident}/")
        if not ident:
            return u(f"{kind}/")
        return None
    cm = re.search(r"content_id=(\d+)", h)
    if cm and re.search(r"dharmafish|\.htm", h):
        cid = cm.group(1)
        if cid in OLD_IDS["album"]:
            return u(f"albums/{OLD_IDS['album'][cid]}/")
        if cid in OLD_IDS["song"]:
            return u(f"songs/{OLD_IDS['song'][cid]}/")
        if cid in OLD_IDS["musician"]:
            return u(f"musicians/{OLD_IDS['musician'][cid]}/")
    lm = re.search(r"/s(\d{4})/\w+_list\.htm", h) or re.search(r"^(?:\.\./)*s(\d{4})/\w+_list\.htm", h)
    if lm and lm.group(1) in OLD_SECTIONS:
        return u(OLD_SECTIONS[lm.group(1)])
    if re.search(r"dharmafish\.(org|com)|\.htm|^\.\./|^img/", h):
        if "ivanovs_beatles" in h:
            return u("pages/ivanov/")
        return None  # dead link into the pre-2009 CMS
    if h.startswith("#"):
        return h
    if re.match(r"^(https?:|mailto:)", h):
        return None if h.startswith("mailto:") else h
    if re.match(r"^www\.", h):
        return "http://" + h
    return None


def clean_html(s):
    if not s:
        return ""
    if not re.search(r"<(p|br|div|li|blockquote)\b", s, flags=re.I):
        paras = [x.strip() for x in re.split(r"(?:\r?\n){2,}", s) if x.strip()]
        s = "".join("<p>" + re.sub(r"\r?\n", "<br>", x) + "</p>" for x in paras)
    s = re.sub(r"<(script|style|iframe|object|embed)[^>]*>.*?</\1>", "", s, flags=re.I | re.S)
    s = re.sub(r"</?font[^>]*>", "", s, flags=re.I)
    s = re.sub(r'\s(style|class|align|border|face|size|color|onclick|onmouseover)="[^"]*"', "", s, flags=re.I)
    s = re.sub(r"<center>(.*?)</center>", r'<p class="center">\1</p>', s, flags=re.I | re.S)
    s = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email removed]", s)  # never publish addresses

    def a_sub(m):
        attrs, inner = m.group(1), m.group(2)
        hm = re.search(r'href\s*=\s*"([^"]*)"', attrs, flags=re.I) or re.search(r"href\s*=\s*'([^']*)'", attrs, flags=re.I)
        if not hm:
            return inner
        new = rewrite_href(hm.group(1))
        if not new:
            return inner
        ext = ' rel="noopener"' if new.startswith("http") else ""
        return f'<a href="{esc(new)}"{ext}>{inner}</a>'

    s = re.sub(r"<a\b([^>]*)>(.*?)</a>", a_sub, s, flags=re.I | re.S)

    def img_sub(m):
        tag = m.group(0)
        sm = re.search(r'src\s*=\s*"([^"]*)"', tag, flags=re.I)
        if not sm:
            return ""
        src = sm.group(1)
        key = re.sub(r"^https?://web\.archive\.org/web/\d+\w*/", "", src)
        key = re.sub(r"^https?://(www\.)?dharmafish\.org/", "", key)
        key = re.sub(r"^(\.\./)+", "", key)
        local = LEGACY_IMG.get(src) or LEGACY_IMG.get(key)
        if not local:
            return ""
        am = re.search(r'alt\s*=\s*"([^"]*)"', tag, flags=re.I)
        alt = am.group(1) if am else ""
        return f'<img src="{u(local)}" alt="{alt}" loading="lazy" class="legacy">'

    s = re.sub(r"<img\b[^>]*>", img_sub, s, flags=re.I)
    s = re.sub(r"(<br\s*/?>\s*){3,}", "<br><br>", s, flags=re.I)
    return s.strip()


# ---------------------------------------------------------------- layout
NAV = [
    ("albums/", "Albums"),
    ("categories/", "Stuffography"),
    ("songs/", "Songs"),
    ("translations/", "Translations"),
    ("musicians/", "Musicians"),
    ("ziggurat/", "Ziggurat"),
    ("wishes/", "Wishes"),
]
SECTIONS = []  # extra sections from data/sections/*.json, added to NAV below

ICON_SEARCH = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="11" cy="11" r="7" '
               'fill="none" stroke="currentColor" stroke-width="2"/><path d="M20 20l-4-4" stroke="currentColor" '
               'stroke-width="2" stroke-linecap="round"/></svg>')


def page(path, title, body, active="", description="", wide=False):
    full_title = f"{title} · {SITE_TITLE}" if title else f"{SITE_TITLE} · {TAGLINE}"
    desc = esc(description or "An English-language guide to Akvarium (Aquarium) and Boris Grebenshikov: "
               "album reviews, lyrics, translations and musicians.")
    nav = "".join(
        f'<li><a href="{u(p)}"{" aria-current=page" if active == p else ""}>{esc(label)}</a></li>'
        for p, label in NAV)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="{u('assets/site.css')}">
<link rel="icon" href="{u('assets/favicon.svg')}" type="image/svg+xml">
<script>window.SITE_BASE={json.dumps(BASE)};</script>
<script src="{u('assets/site.js')}" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="masthead">
  <div class="masthead-inner">
    <a class="brand" href="{u()}"><span class="brand-mark" aria-hidden="true">☸</span><span class="brand-text"><span class="brand-title">The Bodhisattvas of Babylon</span><span class="brand-tag">{TAGLINE}</span></span></a>
    <form class="header-search" action="{u('search/')}" role="search">
      <label class="visually-hidden" for="hq">Search the site</label>
      <input id="hq" name="q" type="search" placeholder="Search albums, songs, lyrics…" autocomplete="off">
      <button type="submit" aria-label="Search">{ICON_SEARCH}</button>
    </form>
    <button class="nav-toggle" aria-expanded="false" aria-controls="sitenav">Menu</button>
  </div>
  <nav id="sitenav" class="sitenav" aria-label="Main"><ul>{nav}</ul></nav>
</header>
<main id="main" class="{'wide' if wide else ''}">
{body}
</main>
<footer class="sitefoot">
  <div class="thought" data-thought><span class="thought-label">Thought for the day</span><div class="thought-body"></div></div>
  <p>An English-language fan site about Akvarium (Аквариум) and Boris Grebenshikov, written by Dzhon, Dzhrew, Dji, Dzhubchik, Maik and friends, 2001–2015. Restored as a static archive in 2026.</p>
  <p><a href="{u('pages/introduction/')}">About this site</a> · <a href="{u('thoughts/')}">Thoughts</a> · <a href="{u('search/')}">Search</a></p>
</footer>
</body>
</html>
"""
    dest = os.path.join(OUT, path, "index.html") if not path.endswith(".html") else os.path.join(OUT, path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(doc)


def crumbs(*items):
    parts = [f'<a href="{u()}">Home</a>']
    for href, label in items:
        parts.append(f'<a href="{u(href)}">{esc(label)}</a>' if href else f'<span>{esc(label)}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ' <span aria-hidden="true">/</span> '.join(parts) + "</nav>"


def rating_badge(a):
    r = rating_by_id.get(a.get("rating_id"))
    if not r:
        return ""
    cls = "bad" if r["slug"] == "do-not-buy-this" else f"tier-{r['id']}"
    mark = ""
    if r["slug"] == "bodhisattva" and os.path.exists(os.path.join(STATIC, "img/legacy/buddha.gif")):
        mark = f'<img class="legacy-mark" src="{u("img/legacy/buddha.gif")}" alt="" width="16" height="16"> '
    return f'<a class="badge {cls}" href="{u("ziggurat/")}#{r["slug"]}">{mark}{esc(r["label"])}</a>'


def album_card(a):
    y = year(a)
    ru = (a["russian_title"] or "").strip()
    cat = cat_by_id.get(a["category_id"])
    return (f'<li class="card" data-cat="{esc(a["category_id"] or "")}" data-year="{esc(y)}" data-title="{esc(a["title"].strip().lower())}">'
            f'<a href="{u("albums/" + a["id"] + "/")}">{cover_html(a)}'
            f'<span class="card-title">{esc(a["title"].strip())}</span>'
            f'{f"<span class=card-ru lang=ru>{esc(ru)}</span>" if ru else ""}'
            f'<span class="card-meta">{esc(y)}{" · " + esc(cat["title"]) if cat else ""}</span></a>'
            f'{rating_badge(a)}</li>')


def album_grid(items):
    return '<ul class="grid">' + "".join(album_card(a) for a in items) + "</ul>"


# ---------------------------------------------------------------- pages
def build_home():
    featured = [a for a in albums.values() if a["state"] == "featured"]
    featured.sort(key=lambda a: -num(a["release_year"], 0))
    welcome = clean_html(next((p["contents"] for p in pages.values() if p["title"] == "Welcome"), ""))
    stats = [
        ("albums/", len(albums), "albums, books & films reviewed"),
        ("songs/", len(songs), "songs with lyrics"),
        ("translations/", len(translations), "English translations"),
        ("musicians/", len(musicians), "musicians"),
    ]
    stat_html = "".join(f'<a class="stat" href="{u(h)}"><strong>{n}</strong><span>{esc(l)}</span></a>' for h, n, l in stats)
    cats = "".join(
        f'<li><a href="{u("categories/" + c["id"] + "/")}">{esc(c["title"])}<span>{len(albums_by_cat[c["id"]])}</span></a></li>'
        for c in categories if albums_by_cat[c["id"]])
    body = f"""
<section class="hero">
  <h1>Welcome, pilgrim</h1>
  <div class="lead">{welcome}</div>
  <form class="hero-search" action="{u('search/')}" role="search">
    <label class="visually-hidden" for="q2">Search</label>
    <input id="q2" name="q" type="search" placeholder="Try “Сайгон”, “Equinox” or “kazoo”">
    <button type="submit">Search</button>
  </form>
  <div class="stats">{stat_html}</div>
</section>
<section>
  <h2>New from the Ziggurat</h2>
  {album_grid(featured)}
</section>
<div class="two-col">
<section class="panel">
  <h2>Stuffography</h2>
  <p>Every Akvarium-related record, book and film we could find, sorted into the levels of Babylon.</p>
  <ul class="cat-list">{cats}</ul>
</section>
<section class="panel">
  <h2>New here?</h2>
  <p>Start with <a href="{u('pages/introduction/')}">The Almost Complete List of All Akvarium Stuff</a>, our handbook for new acolytes. Then climb the <a href="{u('ziggurat/')}">Pilgrim’s Ziggurat</a> of recommended albums, browse the <a href="{u('translations/')}">song translations</a>, take the <a href="{u('pages/ivanov/')}">Ivanov’s Beatles</a> challenge, or ponder our <a href="{u('wishes/')}">wish list</a> of things that ought to exist.</p>
  <p>Confused by the vocabulary? The <a href="{u('glossary/')}">Glossary</a> explains tchoo, wilburizers and the lingham. For context, see the <a href="{u('timeline/')}">Russian Rock Timeline</a>, and for more reading, the <a href="{u('resources/')}">Resources</a>.</p>
</section>
</div>
"""
    page("", "", body, active="")


def build_albums():
    chips = "".join(f'<button type="button" class="chip" data-filter="{c["id"]}">{esc(c["title"])}</button>'
                    for c in categories if albums_by_cat[c["id"]])
    allalb = sorted(albums.values(), key=lambda a: (num(a["release_year"]), a["title"].lower()))
    body = f"""{crumbs((None, "Albums"))}
<h1>Albums</h1>
<p class="intro">All {len(albums)} reviewed records, books and films. Filter by category or sort by year or title.</p>
<div class="toolbar" data-album-tools>
  <div class="chips"><button type="button" class="chip on" data-filter="">All</button>{chips}</div>
  <label class="sort">Sort <select data-sort><option value="year">By year</option><option value="title">By title</option></select></label>
  <label class="filter-text"><span class="visually-hidden">Filter by title</span><input type="search" data-text placeholder="Filter by title"></label>
</div>
{album_grid(allalb)}
<p class="empty" hidden>No albums match.</p>
"""
    page("albums", "Albums", body, active="albums/", wide=True)

    for a in albums.values():
        aid = a["id"]
        cat = cat_by_id.get(a["category_id"])
        ru = (a["russian_title"] or "").strip()
        tr = (a["title_transliterated"] or "").strip()
        facts = []
        if year(a):
            facts.append(("Released", esc(year(a))))
        if (a["publisher"] or "").strip():
            facts.append(("Publisher", esc(a["publisher"].strip())))
        if cat:
            facts.append(("Category", f'<a href="{u("categories/" + cat["id"] + "/")}">{esc(cat["title"])}</a>'))
        r = rating_by_id.get(a["rating_id"])
        if r:
            facts.append(("Ziggurat level", rating_badge(a)))
        if a["guru_certified"] == "t":
            facts.append(("Guru certified", "Yes"))
        if (a["reviewer"] or "").strip():
            facts.append(("Reviewed by", esc(a["reviewer"].strip())))
        v = visitor.get(aid)
        if v:
            facts.append(("Visitor rating", f'{"★" * round(float(v["avg"]))}{"☆" * (5 - round(float(v["avg"])))} <small>({esc(v["qty"])} vote{"s" if v["qty"] != "1" else ""})</small>'))
        fact_html = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)

        tl = tracks_by_album.get(aid, [])
        track_html = ""
        if tl:
            items = []
            for t in tl:
                s = songs[t["song_id"]]
                main, sub = song_label(s)
                extra = f' <span class="ru" lang="ru">{esc(sub)}</span>' if sub else ""
                badge = ' <span class="mini" title="Has an English translation">EN</span>' if trans_by_song.get(s["id"]) else ""
                items.append(f'<li value="{num(t["track_number"], 0) or ""}"><a href="{u("songs/" + s["id"] + "/")}">{esc(main)}</a>{extra}{badge}</li>')
            track_html = f'<section class="panel"><h2>Tracks</h2><ol class="tracklist">{"".join(items)}</ol></section>'

        gl = gigs_by_album.get(aid, [])
        gig_html = ""
        if gl:
            items = []
            for g in gl:
                m = musicians[g["musician_id"]]
                role = (g["description"] or "").strip() or (m["plays"] or "").strip()
                items.append(f'<li><a href="{u("musicians/" + m["id"] + "/")}">{esc(musician_name(m))}</a>'
                             f'{f" <span class=role>{esc(role)}</span>" if role else ""}</li>')
            gig_html = f'<section class="panel"><h2>Musicians</h2><ul class="people">{"".join(items)}</ul></section>'

        review = clean_html(a["review"])
        short = clean_html(a["short_review"])
        notes = clean_html(a["boris_notes"])
        body = f"""{crumbs(("albums/", "Albums"), (("categories/" + cat["id"] + "/") if cat else None, cat["title"] if cat else ""), (None, a["title"].strip()))}
<article class="album">
  <div class="album-head">
    <div class="album-cover">{cover_html(a, "cover big")}{f'<p class="credit">{BOBINA_CREDIT}</p>' if cover_file(a) == BOBINA else ""}</div>
    <div class="album-info">
      <h1>{esc(a["title"].strip())}</h1>
      {f'<p class="ru-title" lang="ru">{esc(ru)}</p>' if ru else ""}
      {f'<p class="translit">{esc(tr)}</p>' if tr and tr != a["title"].strip() else ""}
      <dl class="facts">{fact_html}</dl>
      {f'<div class="short-review">{short}</div>' if short else ""}
    </div>
  </div>
  {f'<section class="prose review"><h2>Review</h2>{review}</section>' if review else ""}
  {f'<section class="prose notes"><h2>Boris notes</h2>{notes}</section>' if notes else ""}
  <div class="two-col">{track_html}{gig_html}</div>
</article>
"""
        page(f"albums/{aid}", a["title"].strip(), body, active="albums/",
             description=strip_tags(a["short_review"])[:200])


def build_categories():
    items = []
    for c in categories:
        al = albums_by_cat[c["id"]]
        if not al:
            continue
        thumbs = "".join(f'<span class="thumb">{cover_html(a, "cover")}</span>' for a in al[:4])
        items.append(f'<li class="cat-card"><a href="{u("categories/" + c["id"] + "/")}"><span class="thumbs">{thumbs}</span>'
                     f'<span class="cat-name">{esc(c["title"])}</span><span class="cat-count">{len(al)} items</span>'
                     f'<span class="cat-desc">{esc(strip_tags(c["description"])[:180])}{"…" if len(strip_tags(c["description"])) > 180 else ""}</span></a></li>')
    body = f"""{crumbs((None, "Stuffography"))}
<h1>Stuffography</h1>
<p class="intro">Reviews of all the Akvarium-related stuff we could find, from the Original Line-up through the bootlegs, books and oddball spinoffs.</p>
<ul class="cat-grid">{"".join(items)}</ul>"""
    page("categories", "Stuffography", body, active="categories/", wide=True)
    for c in categories:
        al = albums_by_cat[c["id"]]
        body = f"""{crumbs(("categories/", "Stuffography"), (None, c["title"]))}
<h1>{esc(c["title"])}</h1>
<div class="prose intro">{clean_html(c["description"])}</div>
{album_grid(al) if al else "<p>Nothing here yet.</p>"}"""
        page(f"categories/{c['id']}", c["title"], body, active="categories/", wide=True,
             description=strip_tags(c["description"])[:200])


def sort_key_ru(s):
    t = (s or "").strip().lower().lstrip("«\"'(.…")
    return t


def build_songs():
    rows = []
    for s in sorted(songs.values(), key=lambda s: sort_key_ru(s["title"] or s["english_title"])):
        en = (s["english_title"] or "").strip()
        ru = (s["title"] or "").strip()
        tl = (s["transliterated_title"] or "").strip()
        nt = len(trans_by_song.get(s["id"], []))
        na = len(set(albums_by_song.get(s["id"], [])))
        rows.append(f'<li data-text="{esc((ru + " " + en + " " + tl).lower())}"><a href="{u("songs/" + s["id"] + "/")}">'
                    f'<span class="song-ru" lang="ru">{esc(ru or en)}</span>'
                    f'{f"<span class=song-en>{esc(en)}</span>" if en and ru else ""}</a>'
                    f'<span class="song-meta">{f"<span class=mini>EN</span>" if nt else ""}{f"{na} album" + ("s" if na != 1 else "") if na else ""}</span></li>')
    body = f"""{crumbs((None, "Songs"))}
<h1>Songs</h1>
<p class="intro">{len(songs)} songs, most with full Russian lyrics. Songs marked <span class="mini">EN</span> have at least one English translation.</p>
<div class="toolbar"><label class="filter-text grow"><span class="visually-hidden">Filter songs</span><input type="search" data-list-filter="#songlist" placeholder="Filter by Russian or English title"></label>
<label class="check"><input type="checkbox" data-only-translated="#songlist"> Only translated</label></div>
<ul id="songlist" class="songlist">{"".join(rows)}</ul>
<p class="empty" hidden>No songs match.</p>"""
    page("songs", "Songs", body, active="songs/")

    for s in songs.values():
        sid = s["id"]
        main, sub = song_label(s)
        ru = (s["title"] or "").strip()
        en = (s["english_title"] or "").strip()
        tl = (s["transliterated_title"] or "").strip()
        appears = []
        for aid in dict.fromkeys(albums_by_song.get(sid, [])):
            a = albums[aid]
            appears.append(f'<li><a href="{u("albums/" + aid + "/")}">{cover_html(a, "cover tiny")}<span>{esc(a["title"].strip())}{f" <small>({esc(year(a))})</small>" if year(a) else ""}</span></a></li>')
        trs = []
        for t in sorted(trans_by_song.get(sid, []), key=lambda t: t["created_at"] or ""):
            who = esc((t["translator"] or "Anonymous").strip())
            iv = '<span class="badge ivanov" title="An Ivanov’s Beatles translation: singable mondegreen English">Ivanov’s Beatles</span>' if t["ivanov"] == "t" else ""
            tnotes = clean_html(t["notes"])
            trs.append(f'<article class="translation" id="t{t["id"]}"><header><h3>Translation by {who}</h3>{iv}</header>'
                       f'<div class="verse">{clean_html(t["translation"])}</div>'
                       f'{f"<details class=tnotes><summary>Translator’s notes</summary><div class=prose>{tnotes}</div></details>" if tnotes else ""}</article>')
        lyrics = clean_html(s["lyrics"])
        notes = clean_html(s["notes"])
        has_both = bool(lyrics and trs)
        body = f"""{crumbs(("songs/", "Songs"), (None, main))}
<article class="song">
  <h1 lang="ru">{esc(ru or en)}</h1>
  {f'<p class="en-title">{esc(en)}</p>' if en and ru else ""}
  {f'<p class="translit">{esc(tl)}</p>' if tl else ""}
  {f'<p class="author">Words &amp; music: {esc(s["author"].strip())}</p>' if (s["author"] or "").strip() else ""}
  {f'<div class="view-toggle" role="group" aria-label="Layout"><button type="button" class="chip on" data-view="stack">Stacked</button><button type="button" class="chip" data-view="side">Side by side</button></div>' if has_both else ""}
  <div class="song-body{' has-both' if has_both else ''}">
    {f'<section class="lyrics"><h2>Lyrics</h2><div class="verse" lang="ru">{lyrics}</div></section>' if lyrics else ""}
    {f'<section class="translations"><h2>{"Translations" if len(trs) > 1 else "Translation"}</h2>{"".join(trs)}</section>' if trs else ""}
  </div>
  {f'<section class="prose notes"><h2>Notes</h2>{notes}</section>' if notes else ""}
  {f'<section class="panel"><h2>Appears on</h2><ul class="appears">{"".join(appears)}</ul></section>' if appears else ""}
</article>"""
        page(f"songs/{sid}", f"{main}" + (f" ({sub})" if sub else ""), body, active="songs/",
             description=f"Lyrics{' and English translation' if trs else ''} for the Akvarium song {ru or en}.")


def build_translations():
    rows = []
    sids = sorted(trans_by_song, key=lambda sid: sort_key_ru(songs[sid]["english_title"] or songs[sid]["title"]))
    for sid in sids:
        s = songs[sid]
        main, sub = song_label(s)
        ts = trans_by_song[sid]
        who = ", ".join(dict.fromkeys((t["translator"] or "Anonymous").strip() for t in ts))
        iv = any(t["ivanov"] == "t" for t in ts)
        rows.append(f'<li data-text="{esc((main + " " + sub + " " + who).lower())}"{" data-ivanov" if iv else ""}>'
                    f'<a href="{u("songs/" + sid + "/")}"><span class="song-ru">{esc(main)}</span>'
                    f'{f"<span class=song-en lang=ru>{esc(sub)}</span>" if sub else ""}</a>'
                    f'<span class="song-meta">{esc(who)}{" <span class=mini>IB</span>" if iv else ""}</span></li>')
    body = f"""{crumbs((None, "Translations"))}
<h1>Translations</h1>
<p class="intro">{len(translations)} English translations of {len(trans_by_song)} songs, some faithful, some lovingly unfaithful. Entries marked <span class="mini">IB</span> are entries in the <a href="{u('pages/ivanov/')}">Ivanov’s Beatles</a> challenge.</p>
<div class="toolbar"><label class="filter-text grow"><span class="visually-hidden">Filter translations</span><input type="search" data-list-filter="#translist" placeholder="Filter by title or translator"></label>
<label class="check"><input type="checkbox" data-only-ivanov="#translist"> Only Ivanov’s Beatles</label></div>
<ul id="translist" class="songlist">{"".join(rows)}</ul>
<p class="empty" hidden>Nothing matches.</p>"""
    page("translations", "Translations", body, active="translations/")


def build_musicians():
    ms = sorted(musicians.values(), key=lambda m: (num(m["order_number"]), (m["last_name"] or "").lower()))
    core = [m for m in ms if m["order_number"]]
    rest = sorted([m for m in ms if not m["order_number"]], key=lambda m: ((m["last_name"] or "").lower(), (m["first_name"] or "").lower()))

    def li(m):
        n = len({g["album_id"] for g in gigs_by_musician.get(m["id"], [])})
        return (f'<li data-text="{esc((musician_name(m) + " " + musician_ru(m) + " " + (m["plays"] or "")).lower())}">'
                f'<a href="{u("musicians/" + m["id"] + "/")}"><span class="song-ru">{esc(musician_name(m))}</span>'
                f'{f"<span class=song-en>{esc(m["plays"].strip())}</span>" if (m["plays"] or "").strip() else ""}</a>'
                f'<span class="song-meta">{f"{n} album" + ("s" if n != 1 else "") if n else ""}</span></li>')
    body = f"""{crumbs((None, "Musicians"))}
<h1>Musicians</h1>
<p class="intro">{len(musicians)} people who have played in, with, or near Akvarium.</p>
<div class="toolbar"><label class="filter-text grow"><span class="visually-hidden">Filter musicians</span><input type="search" data-list-filter="#mlist" placeholder="Filter by name or instrument"></label></div>
<div id="mlist">
{f'<h2>The core</h2><ul class="songlist">{"".join(li(m) for m in core)}</ul>' if core else ""}
<h2>Everyone else</h2><ul class="songlist">{"".join(li(m) for m in rest)}</ul>
</div>
<p class="empty" hidden>Nobody matches.</p>"""
    page("musicians", "Musicians", body, active="musicians/")

    for m in musicians.values():
        al = []
        seen = set()
        for g in gigs_by_musician.get(m["id"], []):
            if g["album_id"] not in seen:
                seen.add(g["album_id"])
                al.append(albums[g["album_id"]])
        al.sort(key=lambda a: (num(a["release_year"]), a["title"].lower()))
        bday = ""
        if m["birthday"]:
            try:
                d = datetime.strptime(m["birthday"][:19], "%Y-%m-%d %H:%M:%S")
                # stored at 21:00 the evening before (Moscow offset); the real date is the next day
                if d.hour >= 12:
                    from datetime import timedelta
                    d = d + timedelta(days=1)
                bday = d.strftime("%-d %B %Y")
            except ValueError:
                pass
        ru = musician_ru(m)
        body = f"""{crumbs(("musicians/", "Musicians"), (None, musician_name(m)))}
<article class="musician">
  <h1>{esc(musician_name(m))}</h1>
  {f'<p class="ru-title" lang="ru">{esc(ru)}</p>' if ru else ""}
  <dl class="facts">
    {f"<dt>Plays</dt><dd>{esc(m['plays'].strip())}</dd>" if (m["plays"] or "").strip() else ""}
    {f"<dt>Born</dt><dd>{esc(bday)}</dd>" if bday else ""}
  </dl>
  {f'<div class="prose">{clean_html(m["description"])}</div>' if (m["description"] or "").strip() else ""}
  {f"<h2>Appears on</h2>{album_grid(al)}" if al else ""}
</article>"""
        page(f"musicians/{m['id']}", musician_name(m), body, active="musicians/",
             description=strip_tags(m["description"])[:200])


def build_ziggurat():
    tiers = []
    for r in ratings:
        al = sorted([a for a in albums.values() if a["rating_id"] == r["id"]], key=lambda a: (num(a["release_year"]), a["title"]))
        tiers.append(f'<section class="tier tier-{r["id"]}{" bad" if r["slug"] == "do-not-buy-this" else ""}" id="{r["slug"]}">'
                     f'<h2>{esc(r["label"])} <small>{len(al)}</small></h2><div class="prose">{clean_html(r["description"])}</div>'
                     f'{album_grid(al)}</section>')
    body = f"""{crumbs((None, "Pilgrim’s Ziggurat"))}
<h1>The Pilgrim’s Ziggurat</h1>
<p class="intro">The recommended path through the albums, from the first tier for initiates to the summit for Bodhisattvas, plus a warning list at the bottom.</p>
{"".join(tiers)}"""
    page("ziggurat", "The Pilgrim’s Ziggurat", body, active="ziggurat/", wide=True)


def build_wishes():
    items = []
    for w in wishes:
        f = wish_file(w)
        img = f'<img src="{u(f)}" alt="{esc(w["title"])}" loading="lazy">' if f else ""
        items.append(f'<article class="wish" id="wish-{w["id"]}">{f"<figure>{img}</figure>" if img else ""}'
                     f'<div><h2>{esc(w["title"])}</h2><div class="prose">{clean_html(w["description"])}</div></div></article>')
    body = f"""{crumbs((None, "Wishes"))}
<h1>The Wish List</h1>
<p class="intro">Stuff we think ought to exist. Manufacturers, take note.</p>
<div class="wishes">{"".join(items)}</div>"""
    page("wishes", "The Wish List", body, active="wishes/")


def build_pages():
    for slug, p in pages.items():
        if p["title"] == "Welcome":
            continue
        body = f"""{crumbs((None, p["title"]))}
<article class="prose page"><h1>{esc(p["title"])}</h1>{clean_html(p["contents"])}</article>"""
        page(f"pages/{slug}", p["title"], body)


def build_thoughts():
    qs = "".join(f"<blockquote>{clean_html(t['quote'])}</blockquote>" for t in thoughts)
    page("thoughts", "Thoughts", f'{crumbs((None, "Thoughts"))}<h1>Thoughts</h1><p class="intro">Fragments, quotes and koans that used to rotate through the sidebar.</p><div class="thoughts">{qs}</div>')


def build_sections():
    sdir = os.path.join(DATA, "sections")
    if not os.path.isdir(sdir):
        return
    secs = [json.load(open(os.path.join(sdir, fn), encoding="utf-8")) for fn in sorted(os.listdir(sdir)) if fn.endswith(".json")]
    secs.sort(key=lambda x: (x.get("order", 99), x["title"]))
    for sec in secs:
        slug = sec.get("slug") or slugify(sec["title"])
        inline = sec.get("inline")
        used = set()
        for it in sec.get("items", []):
            base = it.get("slug") or slugify(it["title"])
            sl, n = base, 2
            while sl in used:
                sl, n = f"{base}-{n}", n + 1
            used.add(sl)
            it["slug"] = sl
            it["_href"] = f"{slug}/#{sl}" if inline and not it.get("article") else f"{slug}/{sl}/"
        groups = defaultdict(list)
        for it in sec.get("items", []):
            groups[it.get("group", "")].append(it)
        parts = []
        jump = ""
        if len(groups) > 3:
            jump = '<nav class="jump" aria-label="Jump to">' + "".join(
                f'<a href="#g-{slugify(g)}">{esc(g)}</a>' for g in groups if g) + "</nav>"
        for gname, its in groups.items():
            head = f'<h2 id="g-{slugify(gname)}">{esc(gname)}</h2>' if gname else ""
            if inline:
                arts = []
                for it in its:
                    links = []
                    if it.get("article"):
                        links.append(f'<a href="{u(slug + "/" + it["slug"] + "/")}">Read the article</a>')
                    if it.get("url"):
                        links.append(f'<a href="{esc(it["url"])}" rel="noopener">Original site</a>')
                    if it.get("archive_url"):
                        links.append(f'<a href="{esc(it["archive_url"])}" rel="noopener">Archived copy</a>')
                    arts.append(f'<article class="entry" id="{it["slug"]}" data-text="{esc((it["title"] + " " + strip_tags(it.get("body", ""))).lower())}">'
                                f'{f"<p class=entry-date>{esc(it["date"])}</p>" if it.get("date") else ""}'
                                f'<h3>{esc(it["title"])}</h3><div class="prose">{clean_html(it.get("body", ""))}</div>'
                                f'{"<p class=entry-links>" + " · ".join(links) + "</p>" if links else ""}</article>')
                parts.append(f'<section class="entry-group">{head}{"".join(arts)}</section>')
            else:
                lis = "".join(
                    f'<li data-text="{esc((it["title"] + " " + strip_tags(it.get("body", ""))).lower())}"><a href="{u(it["_href"])}"><span class="song-ru">{esc(it["title"])}</span>'
                    f'{f"<span class=song-en>{esc(strip_tags(it.get("summary") or it.get("body", ""))[:140])}</span>" if it.get("summary") or it.get("body") else ""}</a></li>'
                    for it in its)
                parts.append(head + f'<ul class="songlist">{lis}</ul>')
        cls = "timeline" if sec.get("layout") == "timeline" else ""
        filt = "" if sec.get("layout") == "timeline" else f'<div class="toolbar"><label class="filter-text grow"><span class="visually-hidden">Filter</span><input type="search" data-list-filter="#seclist" placeholder="Filter {esc(sec["title"].lower())}"></label></div>'
        body = f"""{crumbs((None, sec["title"]))}<h1>{esc(sec["title"])}</h1>
<div class="prose intro">{clean_html(sec.get("intro", ""))}</div>
{jump}{filt}
<div id="seclist" class="{cls}">{"".join(parts)}</div><p class="empty" hidden>Nothing matches.</p>"""
        page(slug, sec["title"], body, active=slug + "/")
        for it in sec.get("items", []):
            if inline and not it.get("article"):
                continue
            content = it.get("article") or it.get("body", "")
            body = f"""{crumbs((slug + "/", sec["title"]), (None, it["title"]))}
<article class="prose page"><h1>{esc(it["title"])}</h1>{clean_html(content)}
{f'<p><a href="{esc(it["url"])}" rel="noopener">{esc(it["url"])}</a></p>' if it.get("url") else ""}</article>"""
            page(f"{slug}/{it['slug']}", it["title"], body, active=slug + "/")
        SECTIONS.append((slug + "/", sec["title"], sec, slug))


def build_search():
    body = f"""{crumbs((None, "Search"))}
<h1>Search</h1>
<form class="big-search" role="search" data-search-form>
  <label class="visually-hidden" for="sq">Search</label>
  <input id="sq" name="q" type="search" placeholder="Album, song, lyric, musician…" autofocus autocomplete="off">
</form>
<div class="search-filters chips" data-search-filters>
  <button type="button" class="chip on" data-type="">All</button>
  <button type="button" class="chip" data-type="album">Albums</button>
  <button type="button" class="chip" data-type="song">Songs &amp; lyrics</button>
  <button type="button" class="chip" data-type="translation">Translations</button>
  <button type="button" class="chip" data-type="musician">Musicians</button>
  <button type="button" class="chip" data-type="page">Other</button>
</div>
<p class="search-status" aria-live="polite" data-search-status>Type to search. Works with Russian or English, and ignores ё/е.</p>
<ol class="results" data-search-results></ol>"""
    page("search", "Search", body)

    idx = []
    for a in albums.values():
        idx.append({"t": "album", "u": f"albums/{a['id']}/", "h": a["title"].strip(),
                    "s": " · ".join(x for x in [(a["russian_title"] or "").strip(), year(a)] if x),
                    "k": " ".join([a["russian_title"] or "", a["title_transliterated"] or "", a["publisher"] or ""]),
                    "x": strip_tags((a["short_review"] or "") + " " + (a["review"] or "") + " " + (a["boris_notes"] or ""))})
    for s in songs.values():
        main, sub = song_label(s)
        idx.append({"t": "song", "u": f"songs/{s['id']}/", "h": (s["title"] or "").strip() or main,
                    "s": (s["english_title"] or "").strip() if (s["title"] or "").strip() else "",
                    "k": " ".join([s["english_title"] or "", s["transliterated_title"] or "", s["author"] or ""]),
                    "x": strip_tags((s["lyrics"] or "") + " " + (s["notes"] or ""))})
    for t in translations:
        if t["song_id"] not in songs:
            continue
        s = songs[t["song_id"]]
        main, sub = song_label(s)
        idx.append({"t": "translation", "u": f"songs/{s['id']}/#t{t['id']}", "h": main,
                    "s": f"Translation by {(t['translator'] or 'Anonymous').strip()}",
                    "k": (s["title"] or "") + " " + (t["translator"] or ""),
                    "x": strip_tags((t["translation"] or "") + " " + (t["notes"] or ""))})
    for m in musicians.values():
        idx.append({"t": "musician", "u": f"musicians/{m['id']}/", "h": musician_name(m), "s": (m["plays"] or "").strip(),
                    "k": musician_ru(m), "x": strip_tags(m["description"])})
    for c in categories:
        idx.append({"t": "page", "u": f"categories/{c['id']}/", "h": c["title"], "s": "Category", "k": "", "x": strip_tags(c["description"])})
    for slug, p in pages.items():
        if p["title"] != "Welcome":
            idx.append({"t": "page", "u": f"pages/{slug}/", "h": p["title"], "s": "Page", "k": "", "x": strip_tags(p["contents"])})
    for w in wishes:
        idx.append({"t": "page", "u": f"wishes/#wish-{w['id']}", "h": w["title"], "s": "Wish list", "k": "", "x": strip_tags(w["description"])})
    for href, title, sec, slug in SECTIONS:
        for it in sec.get("items", []):
            idx.append({"t": "page", "u": it["_href"], "h": it["title"], "s": title, "k": it.get("group", ""), "x": strip_tags(it.get("body", "") + " " + it.get("article", ""))})
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    with open(os.path.join(OUT, "assets", "search-index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, "assets", "old-ids.json"), "w", encoding="utf-8") as f:
        json.dump({"ids": OLD_IDS, "sections": OLD_SECTIONS}, f, separators=(",", ":"))
    with open(os.path.join(OUT, "assets", "thoughts.json"), "w", encoding="utf-8") as f:
        json.dump([clean_html(t["quote"]) for t in thoughts], f, ensure_ascii=False)


def build_404():
    page("404.html", "Lost in Babylon", f"""<section class="hero small"><h1>Lost in Babylon</h1>
<p>This page isn’t here. Maybe it never was; maybe it went the way of the Original Line-up.</p>
<p data-old-redirect hidden>This looks like an address from the old site. Taking you to its new home…</p>
<p><a class="button" href="{u()}">Back to the start</a> <a class="button ghost" href="{u('search/')}">Search</a></p></section>""")


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(STATIC, OUT, dirs_exist_ok=True)
    sdir = os.path.join(DATA, "sections")
    if os.path.isdir(sdir):
        pre = [json.load(open(os.path.join(sdir, fn), encoding="utf-8")) for fn in os.listdir(sdir) if fn.endswith(".json")]
        for sec in sorted(pre, key=lambda x: (x.get("order", 99), x["title"])):
            NAV.insert(len(NAV) - 1, ((sec.get("slug") or slugify(sec["title"])) + "/", sec["title"]))
    NAV[:] = [n for n in NAV if n[0] != "ziggurat/"]  # reachable from the home page, album pages and badges
    build_sections()
    build_home(); build_albums(); build_categories(); build_songs(); build_translations()
    build_musicians(); build_ziggurat(); build_wishes(); build_pages(); build_thoughts()
    build_search(); build_404()
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    n = sum(len(fs) for _, _, fs in os.walk(OUT))
    covers = sum(1 for a in albums.values() if cover_file(a))
    print(f"Built {n} files into {OUT} (base {BASE}); {covers}/{len(albums)} albums have cover images")


if __name__ == "__main__":
    main()
