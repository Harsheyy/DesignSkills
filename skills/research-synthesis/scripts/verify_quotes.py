#!/usr/bin/env python3
"""Fail loudly if any quote is not verbatim in its transcript.

quotes.json: [{"file": "p3.txt", "participant": "P3", "timestamp": "00:12:31", "quote": "..."}]
Transcript lines look like: "[00:12:31] P3: text ..." (timestamp optional).
Matching is exact after normalising whitespace and curly quotes; case-sensitive.
"""
import json, re, sys, pathlib

def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()

LINE = re.compile(r"^\s*(?:\[(?P<ts>[\d:]+)\]\s*)?(?P<who>[A-Za-z0-9 _-]+?):\s*(?P<text>.*)$")

def main(tdir: str, qfile: str) -> int:
    quotes = json.loads(pathlib.Path(qfile).read_text())
    cache, failures = {}, []
    for i, q in enumerate(quotes):
        path = pathlib.Path(tdir) / q["file"]
        if path not in cache:
            if not path.exists():
                failures.append((i, "missing file", q["file"])); continue
            cache[path] = [LINE.match(l) for l in path.read_text().splitlines()]
        needle = norm(q["quote"].strip(" .…").removeprefix("[…]").removesuffix("[…]"))
        hits = [m for m in cache[path] if m and needle in norm(m.group("text"))]
        if not hits:
            failures.append((i, "not verbatim", q["quote"][:80])); continue
        ok = [m for m in hits if m.group("who").strip() == q["participant"] and (not q.get("timestamp") or m.group("ts") == q["timestamp"])]
        if not ok:
            failures.append((i, "attribution mismatch", f'{q["participant"]} {q.get("timestamp")} vs {[ (m.group("who"), m.group("ts")) for m in hits]}'))
    print(f"{len(quotes) - len(failures)}/{len(quotes)} quotes verified")
    for f in failures: print("FAIL", *f)
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
