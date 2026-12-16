#!/usr/bin/env python3
"""Write a Firecrawl scrape result to a step's files exactly, without retyping.

Usage: save_capture.py <result.json> <capture_dir> <step_prefix>     e.g. ... 01-pricing
  <result.json>: the scrape tool's result as saved to a file by the harness. Results are saved to a
  file when they're large: ask for formats ["markdown", "screenshot", "html"] so they always are.
  Never retype a result by hand.
Writes <step_prefix>.md (the page markdown, byte for byte) and downloads <step_prefix>.png from the
screenshot URL if present (the signed URL expires: run this right after scraping). Prints the sha256
of each and the current UTC time, to record in capture.json as markdown_sha256 / captured_at.
"""
import json, sys, hashlib, pathlib, subprocess, urllib.request, datetime

def find(obj, key):
    if isinstance(obj, dict):
        if key in obj and isinstance(obj[key], str): return obj[key]
        for v in obj.values():
            r = find(v, key)
            if r: return r
    elif isinstance(obj, list):
        for v in obj:
            r = find(v, key)
            if r: return r
    elif isinstance(obj, str) and obj.lstrip().startswith(("{", "[")):
        try: return find(json.loads(obj), key)
        except ValueError: return None
    return None

def main(src, cdir, prefix):
    data = json.loads(pathlib.Path(src).read_text(encoding="utf-8"))
    d = pathlib.Path(cdir); d.mkdir(parents=True, exist_ok=True)
    md = find(data, "markdown")
    if not md: sys.exit("no markdown field found in the result")
    (d / f"{prefix}.md").write_text(md, encoding="utf-8")
    print(f"{prefix}.md sha256 {hashlib.sha256(md.encode()).hexdigest()} ({len(md)} chars)")
    shot = find(data, "screenshot")
    if shot and shot.startswith("http"):
        out = d / f"{prefix}.png"
        try:
            req = urllib.request.Request(shot, headers={"User-Agent": "competitive-analysis-capture"})
            with urllib.request.urlopen(req, timeout=60) as r: out.write_bytes(r.read())
        except Exception as e:  # e.g. python.org Python on macOS without CA certificates
            r = subprocess.run(["curl", "-sSfL", "-o", str(out), shot], capture_output=True, text=True)
            if r.returncode != 0:
                print(f"screenshot download failed ({e.__class__.__name__}; curl: {r.stderr.strip()[:120]}). The URL may have expired: re-scrape.")
                return 1
        print(f"{prefix}.png sha256 {hashlib.sha256(out.read_bytes()).hexdigest()} ({out.stat().st_size} bytes)")
    else:
        print("no screenshot URL in the result")
    print("now (UTC):", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return 0

if __name__ == "__main__":
    if len(sys.argv) != 4: sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
