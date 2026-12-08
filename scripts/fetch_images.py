#!/usr/bin/env python3
"""Download archived album covers, wish illustrations and old inline images
from the Wayback Machine into static/img/. Safe to re-run: files that already
exist are skipped. Runs in GitHub Actions (see .github/workflows/fetch-images.yml).
"""
import json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "dharmafish-archive-restore/1.0 (static site rebuild)"
MAGIC = [(b"\xff\xd8\xff", "jpg"), (b"\x89PNG", "png"), (b"GIF8", "gif"), (b"RIFF", "webp")]


def get(url, tries=3):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(3 * (n + 1))
        except Exception:
            time.sleep(3 * (n + 1))
    return None


def image_ext(data):
    if not data or len(data) < 200:
        return None
    for sig, ext in MAGIC:
        if data.startswith(sig):
            return ext
    return None


def existing(dest):
    for ext in ("jpg", "png", "gif", "webp"):
        if os.path.exists(f"{dest}.{ext}"):
            return True
    return False


def cdx_urls(prefix):
    q = urllib.parse.urlencode({"url": prefix, "matchType": "prefix", "output": "json",
                                "filter": "statuscode:200", "fl": "timestamp,original"})
    data = get("https://web.archive.org/cdx/search/cdx?" + q)
    if not data:
        return []
    try:
        rows = json.loads(data)[1:]
    except ValueError:
        return []
    rows.sort(key=lambda r: (0 if "/large." in r[1] else 1 if "/medium." in r[1] else 2, r[0]))
    return [f"https://web.archive.org/web/{ts}id_/{orig}" for ts, orig in rows]


def fetch(dest_noext, urls, cdx_prefix=None):
    dest_noext = os.path.join(ROOT, dest_noext)
    if existing(dest_noext):
        return "skip"
    tried = set()
    for pass_urls in (urls, None):
        if pass_urls is None:
            if not cdx_prefix:
                break
            pass_urls = cdx_urls(cdx_prefix)
        for url in pass_urls:
            if url in tried:
                continue
            tried.add(url)
            data = get(url)
            ext = image_ext(data)
            if ext:
                os.makedirs(os.path.dirname(dest_noext), exist_ok=True)
                with open(f"{dest_noext}.{ext}", "wb") as f:
                    f.write(data)
                return "ok"
            time.sleep(0.5)
    return "missing"


def main():
    results = {"ok": [], "skip": [], "missing": []}
    jobs = [(i["dest"], i["urls"], i.get("cdx_prefix"), None)
            for i in json.load(open(os.path.join(ROOT, "scripts/images.json")))]
    jobs += [("static/" + i["path"].rsplit(".", 1)[0], i["urls"], None, i["path"])
             for i in json.load(open(os.path.join(ROOT, "scripts/legacy-images.json")))]

    def work(job):
        dest, urls, cdx, keep = job
        r = fetch(dest, urls, cdx) if not (keep and os.path.exists(os.path.join(ROOT, "static", keep))) else "skip"
        if r == "ok" and keep:  # keep the original file name so the build manifest matches
            want = os.path.join(ROOT, "static", keep)
            for ext in ("jpg", "png", "gif", "webp"):
                p = os.path.join(ROOT, f"{dest}.{ext}")
                if os.path.exists(p) and p != want:
                    os.replace(p, want)
        print(r, dest, flush=True)
        return r, dest

    with ThreadPoolExecutor(max_workers=6) as ex:
        for r, dest in ex.map(work, jobs):
            results[r].append(dest)
    print(f"\nDownloaded {len(results['ok'])}, already had {len(results['skip'])}, missing {len(results['missing'])}")
    for m in results["missing"]:
        print("  missing:", m)
    with open(os.path.join(ROOT, "scripts/missing-images.txt"), "w") as f:
        f.write("\n".join(sorted(results["missing"])) + "\n")


if __name__ == "__main__":
    sys.exit(main())
