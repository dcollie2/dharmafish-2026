#!/usr/bin/env python3
"""Turn the content mined from the 2008 MySQL dump (data/extracted/) into
site sections (data/sections/*.json) and the old-URL map (data/old_id_map.json)."""
import csv, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "data", "extracted")
OUT = os.path.join(ROOT, "data", "sections")
os.makedirs(OUT, exist_ok=True)
load = lambda n: json.load(open(os.path.join(EX, n), encoding="utf-8"))
strip = lambda s: re.sub(r"<[^>]+>", "", s or "").strip()
intro = {p["label"]: p["text"] for p in load("section_pages.json")}
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def wayback(url):
    url = (url or "").strip().replace("\\", "/")
    if not url:
        return None
    if not re.match(r"https?://", url):
        url = "http://" + url
    return url


# Glossary
items = []
for g in sorted(load("glossary.json"), key=lambda g: g["term"].lower().lstrip("the ")):
    if not g["published"]:
        continue
    body = g["controversy"] or ""
    if g.get("explanation"):
        body += "<h3>Explanation</h3>" + g["explanation"]
    if g.get("by"):
        body += f"<p class=byline>— {g['by']}</p>"
    items.append({"title": g["term"], "group": g["term"].lstrip("the ").strip()[:1].upper(), "body": body})
json.dump({"title": "Glossary", "slug": "glossary", "order": 1, "inline": True,
           "intro": "<p>The Akvarium Glossary: a lexicon of words that mean something rather specific around here. Compiled 2003.</p>",
           "items": items}, open(os.path.join(OUT, "glossary.json"), "w"), ensure_ascii=False, indent=1)

# Resources (Akvarium-related only; the old "Other Bands" category is left out)
CAT_ORDER = ["Akvarium-related Internet Links", "Publications", "Shop On the Internet", "Shop in Person", "Russian Cultural Resources"]
items = []
for r in load("resources.json"):
    if not r["published"] or r["category"] not in CAT_ORDER:
        continue
    url = wayback(r["url"])
    where = ", ".join(x for x in [r.get("city"), r.get("region"), r.get("country")] if x)
    body = (r["description"] or "")
    if where:
        body += f"<p class=meta>{where}</p>"
    if r.get("author"):
        body += f"<p class=byline>— {r['author']}</p>"
    it = {"title": strip(r["title"]), "group": r["category"], "body": body}
    if url:
        it["url"] = url
        it["archive_url"] = "https://web.archive.org/web/2005/" + url
    if r.get("article"):
        art = r["article"]
        if "<p" not in art.lower():
            art = "".join(f"<p>{p.strip()}</p>" for p in re.split(r"\n\s*\n", art) if p.strip())
        it["article"] = art
    items.append(it)
items.sort(key=lambda i: (CAT_ORDER.index(i["group"]), i["title"].lower()))
json.dump({"title": "Resources", "slug": "resources", "order": 2, "inline": True,
           "intro": f"<p>{strip(intro.get('Resources', ''))}</p><p class=note>Collected 2001–2006. Most of these sites are long gone, so each one also has a link to its copy in the Wayback Machine.</p>",
           "items": items}, open(os.path.join(OUT, "resources.json"), "w"), ensure_ascii=False, indent=1)

# Timeline
items = []
for t in sorted(load("timeline.json"), key=lambda t: (t["year"], t["month"] or 0, t["day"] or 0)):
    if not t["published"]:
        continue
    when = " ".join(x for x in [MONTHS[t["month"] or 0], str(t["year"])] if x)
    body = (t["description"] or "") + (t.get("long_description") or "")
    items.append({"title": strip(t["event"]), "group": f"{t['year'] // 10 * 10}s", "date": when, "body": body})
json.dump({"title": "Timeline", "slug": "timeline", "order": 3, "inline": True, "layout": "timeline",
           "intro": "<p>A Russian Rock Timeline, 1957–1991. Incomplete and biased towards our predilections and obsessions. Page numbers refer to Artemy Troitsky’s <em>Back in the USSR</em>.</p>",
           "items": items}, open(os.path.join(OUT, "timeline.json"), "w"), ensure_ascii=False, indent=1)

# old content_id -> new id
m = {"album": {}, "song": {}, "musician": {}}
for row in csv.DictReader(open(os.path.join(EX, "old_id_map.csv"), encoding="utf-8")):
    if row["id_2023"]:
        m[row["kind"]][row["old_content_id"]] = row["id_2023"]
json.dump(m, open(os.path.join(ROOT, "data", "old_id_map.json"), "w"), indent=0)
print({k: len(v) for k, v in m.items()})
