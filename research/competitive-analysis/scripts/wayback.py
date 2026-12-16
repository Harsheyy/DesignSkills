#!/usr/bin/env python3
"""Rebuild a page's history from the Internet Archive, so an analysis sees direction, not just today.

Usage:
  wayback.py list  <url> [--from YYYYMMDD] [--to YYYYMMDD] [--monthly]
      Distinct-content snapshots (CDX, status 200, collapsed by content digest). --monthly keeps the
      first per month. Prints "timestamp  archive_url". The count is the page's coverage: report it.
  wayback.py fetch <url> <timestamp> <capture_dir> <step_prefix>
      Downloads the ORIGINAL archived HTML (the id_ form, no archive toolbar), converts it to plain text
      lines deterministically, writes <step_prefix>.md and <step_prefix>.html, and prints sha256 and the
      snapshot time to record as the step's markdown_sha256 and captured_at (the snapshot's time, not now).
      Set the step's "method": "wayback" and "url" to the archive URL.

Pages that render their text with JavaScript archive as near-empty HTML: fetch warns when the text is
under 400 characters. Record such a snapshot as not_captured; don't fill the gap from memory.
Public archive only. It throttles bursts (connection refused after ~12 quick fetches): fetch waits 3 s\nbetween calls and backs off on refusal.
"""
import sys, json, re, time, hashlib, pathlib, datetime, urllib.request, urllib.parse, subprocess
from html.parser import HTMLParser

UA = {"User-Agent": "competitive-analysis-skill (wayback backfill)"}

def get(url, timeout=60, tries=4):
    """The archive refuses connections when hit too fast: back off and retry rather than fail the backfill."""
    for i in range(tries):
        try: return _get(url, timeout)
        except SystemExit:
            if i == tries - 1: raise
            time.sleep(15 * (i + 1))

def _get(url, timeout):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r: return r.read()
    except Exception:  # python.org Python on macOS may lack CA certificates
        r = subprocess.run(["curl", "-sSfL", "--max-time", str(timeout), "-A", UA["User-Agent"], url], capture_output=True)
        if r.returncode: raise SystemExit(f"fetch failed: {url}: {r.stderr.decode()[:200]}")
        return r.stdout

def snapshots(url, frm=None, to=None, monthly=False):
    q = {"url": url, "output": "json", "fl": "timestamp,digest", "filter": "statuscode:200", "collapse": "digest"}
    if frm: q["from"] = frm
    if to: q["to"] = to
    rows = json.loads(get("https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q)) or b"[]")[1:]
    out, seen = [], set()
    for ts, _ in rows:
        if monthly:
            if ts[:6] in seen: continue
            seen.add(ts[:6])
        out.append(ts)
    return out

BLOCK = {"p", "div", "li", "tr", "section", "article", "header", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "br", "td", "th", "button", "a", "span", "label", "summary", "dt", "dd"}
class Text(HTMLParser):
    """Visible text, one line per block element; headings keep a # marker so diffs can weight them."""
    def __init__(self):
        super().__init__(); self.lines, self.cur, self.skip, self.h = [], [], 0, None
    def flush(self):
        t = re.sub(r"\s+", " ", "".join(self.cur)).strip()
        if t: self.lines.append(("#" * int(self.h[1]) + " " if self.h else "") + t)
        self.cur = []
    def handle_starttag(self, tag, a):
        if tag in ("script", "style", "noscript", "svg", "template"): self.skip += 1
        elif tag in BLOCK: self.flush(); self.h = tag if re.fullmatch(r"h[1-6]", tag) else self.h
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "template"): self.skip = max(0, self.skip - 1)
        elif tag in BLOCK:
            self.flush()
            if re.fullmatch(r"h[1-6]", tag): self.h = None
    def handle_data(self, d):
        if not self.skip: self.cur.append(d)

def html_to_text(html: str) -> str:
    p = Text(); p.feed(html); p.flush()
    out = []
    for l in p.lines:  # drop consecutive duplicates (nested blocks repeat text)
        if not out or out[-1] != l: out.append(l)
    return "\n".join(out) + "\n"

def fetch(url, ts, cdir, prefix):
    d = pathlib.Path(cdir); d.mkdir(parents=True, exist_ok=True)
    raw = get(f"https://web.archive.org/web/{ts}id_/{url}")
    if raw[:2] == b"\x1f\x8b":  # id_ replays the original Content-Encoding
        import gzip; raw = gzip.decompress(raw)
    html = raw.decode("utf-8", "replace")
    text = html_to_text(html)
    (d / f"{prefix}.html").write_bytes(raw)
    (d / f"{prefix}.md").write_text(text, encoding="utf-8")
    when = datetime.datetime.strptime(ts[:14], "%Y%m%d%H%M%S").strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"{prefix}.md sha256 {hashlib.sha256(text.encode()).hexdigest()} ({len(text)} chars)")
    print(f"archive_url https://web.archive.org/web/{ts}/{url}")
    print(f"captured_at {when}")
    if len(text) < 400: print("WARN text under 400 chars: the page is probably rendered by JavaScript. Record as not_captured.")
    time.sleep(3)
    return 0

if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if len(a) >= 2 and a[0] == "list":
        s = snapshots(a[1], opt("--from"), opt("--to"), "--monthly" in a)
        for ts in s: print(ts, f"https://web.archive.org/web/{ts}/{a[1]}")
        print(f"{len(s)} distinct snapshots", file=sys.stderr)
    elif len(a) == 5 and a[0] == "fetch":
        sys.exit(fetch(*a[1:]))
    else:
        sys.exit(__doc__)
