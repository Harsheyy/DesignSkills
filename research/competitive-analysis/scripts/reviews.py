#!/usr/bin/env python3
"""Collect customer reviews as raw, dated, quotable text, from sources that allow it.

Usage:
  reviews.py apple  <app_id> <out_dir> [--country us] [--pages 10]
      Apple's public customer-review feed (itunes.apple.com/.../rss/customerreviews), up to 50 per page,
      10 pages, most recent first. Allowed: it's an official public feed.
  reviews.py import <file.csv|file.json> <out_dir> --source <name>
      Reviews the USER exported or copied themselves (G2, Capterra, Reddit, support tickets, win/loss
      notes...). CSV columns, any case: id, date, rating, title, text (or body/review), role (optional),
      url (optional). Use this for sites whose terms forbid scraping.

Writes, appending and de-duplicating by (source, id):
  reviews.jsonl  one review per line: {id, source, date (YYYY-MM-DD), rating, title, text, role, url}
  reviews.md     the same reviews as quotable text, one "## <source>:<id> · <date> · <rating>★" block each.
                 Cite review quotes against this file (the verifier does), as a step with "kind": "reviews".
Prints the count, date range and rating mix: record them as the sample's n, date_range and sources.

Sites checked on 2026-12-16 and NOT to scrape: G2 (terms forbid extraction "whether or not publicly
accessible", AI crawlers disallowed on reviews), Trustpilot (robots Disallow: /, terms forbid scraping),
Reddit (robots Disallow: /), TrustRadius (robots.txt itself 403). Capterra's terms page refused automated
access, so its terms couldn't be confirmed: ask the user to export. Re-check if a site's policy may have changed.
"""
import sys, json, csv, pathlib, datetime, urllib.request, subprocess, collections, time

def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "competitive-analysis-skill"}), timeout=60) as r: return r.read()
    except Exception:
        r = subprocess.run(["curl", "-sSfL", "--max-time", "60", url], capture_output=True)
        if r.returncode: return b""
        return r.stdout

def apple(app_id, country="us", pages=10):
    out = []
    for p in range(1, pages + 1):
        raw = get(f"https://itunes.apple.com/{country}/rss/customerreviews/page={p}/id={app_id}/sortby=mostrecent/json")
        try: entries = json.loads(raw)["feed"].get("entry", [])
        except Exception: break
        if isinstance(entries, dict): entries = [entries]
        rows = [e for e in entries if "im:rating" in e]
        if not rows: break
        for e in rows:
            out.append({"id": e["id"]["label"], "source": f"apple-app-store-{country}", "date": e["updated"]["label"][:10],
                        "rating": int(e["im:rating"]["label"]), "title": e["title"]["label"], "text": e["content"]["label"],
                        "role": None, "url": f"https://apps.apple.com/{country}/app/id{app_id}?see-all=reviews"})
        time.sleep(1)
    return out

def import_file(path, source):
    p = pathlib.Path(path)
    rows = json.loads(p.read_text(encoding="utf-8")) if p.suffix == ".json" else list(csv.DictReader(p.open(encoding="utf-8-sig")))
    out = []
    for i, r in enumerate(rows):
        r = {k.strip().lower(): v for k, v in r.items()}
        text = r.get("text") or r.get("body") or r.get("review") or ""
        if not text.strip(): continue
        rating = r.get("rating")
        out.append({"id": str(r.get("id") or i + 1), "source": source, "date": (r.get("date") or "")[:10],
                    "rating": float(rating) if rating not in (None, "") else None, "title": r.get("title") or "",
                    "text": text.strip(), "role": r.get("role") or None, "url": r.get("url") or None})
    return out

def write(out_dir, new):
    d = pathlib.Path(out_dir); d.mkdir(parents=True, exist_ok=True)
    f = d / "reviews.jsonl"
    old = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []
    seen = {(r["source"], r["id"]) for r in old}
    allr = old + [r for r in new if (r["source"], r["id"]) not in seen]
    f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in allr), encoding="utf-8")
    md = []
    for r in allr:
        stars = f'{r["rating"]:g}★' if r.get("rating") is not None else "no rating"
        md.append(f'## {r["source"]}:{r["id"]} · {r["date"] or "undated"} · {stars}' + (f' · {r["role"]}' if r.get("role") else "")
                  + f'\n\n{r["title"]}\n\n{r["text"]}\n')
    (d / "reviews.md").write_text("\n".join(md), encoding="utf-8")
    dates = sorted(r["date"] for r in allr if r.get("date"))
    print(f"{len(allr)} reviews ({len(allr) - len(old)} new) in {d}/reviews.jsonl and reviews.md")
    if dates: print(f"date_range {dates[0]} .. {dates[-1]}")
    print("sources", dict(collections.Counter(r["source"] for r in allr)))
    print("ratings", dict(sorted(collections.Counter(r.get("rating") for r in allr).items(), key=lambda x: str(x[0]))))
    print("now (UTC):", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, dflt=None: a[a.index(k) + 1] if k in a else dflt
    if len(a) >= 3 and a[0] == "apple": write(a[2], apple(a[1], opt("--country", "us"), int(opt("--pages", "10"))))
    elif len(a) >= 3 and a[0] == "import" and opt("--source"): write(a[2], import_file(a[1], opt("--source")))
    else: sys.exit(__doc__)
