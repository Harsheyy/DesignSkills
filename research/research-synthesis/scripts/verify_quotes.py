#!/usr/bin/env python3
"""Fail loudly if any quote is not verbatim in its transcript.

Usage: verify_quotes.py <transcripts_dir> <quotes.json>
quotes.json: [{"file": "p3.txt", "participant": "P3", "timestamp": "00:12:31", "quote": "..."}]
Transcript lines: "[00:12:31] P3: text ..." or "P3 (00:12:31): text ..." (timestamp optional only in
files that have no timestamps at all; in timestamped files, untimed lines like "Study: ..." are headers).
Lines that look like speech but can't be parsed are reported as warnings, never silently dropped.

Matching is exact after normalising whitespace and curly quotes; case-sensitive.
A quote may elide words with "[…]" (or "[...]"): every piece must appear, in order, in ONE line.
Quotes attributed to an interviewer/moderator are rejected: interviewer words are never evidence.
"""
import json, re, sys, pathlib

INTERVIEWER = {"i", "int", "interviewer", "moderator", "mod", "researcher", "q"}
LINE = re.compile(r"^\s*(?:\[(?P<ts>[\d:]+)\]\s*)?(?P<who>[A-Za-z0-9 _-]+?)\s*(?:\((?P<ts2>[\d:]+)\))?\s*:\s*(?P<text>.*)$")
ELLIPSIS = re.compile(r"\s*\[(?:…|\.\.\.)\]\s*")

def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()

def pieces(quote: str):
    q = norm(quote).strip(' "')
    return [p.strip(" .…") for p in ELLIPSIS.split(q) if p.strip(" .…")]

def in_order(parts, text: str) -> bool:
    pos = 0
    for p in parts:
        i = text.find(p, pos)
        if i < 0: return False
        pos = i + len(p)
    return True

WARNINGS = []

def load(path: pathlib.Path):
    raw = []
    for n, l in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = LINE.match(l)
        if m: raw.append((n, m.group("ts") or m.group("ts2"), m.group("who").strip(), norm(m.group("text"))))
        elif l.strip():
            WARNINGS.append(f"{path.name}:{n}: not a speaker line, ignored: {l.strip()[:60]!r}")
    timed = any(ts for _, ts, _, _ in raw)
    out = []
    for n, ts, who, text in raw:
        if timed and not ts:
            WARNINGS.append(f"{path.name}:{n}: no timestamp in a timestamped file, treated as a header: {who!r}"); continue
        out.append({"line": n, "ts": ts, "who": who, "text": text})
    return out

def verify(tdir, quotes):
    """Returns (results, failures). results[i] = {"line": n} for verified quotes."""
    cache, failures, results = {}, [], [None] * len(quotes)
    for i, q in enumerate(quotes):
        path = pathlib.Path(tdir) / q["file"]
        if path not in cache:
            if not path.exists():
                failures.append((i, "missing file", q["file"])); continue
            cache[path] = load(path)
        if q["participant"].strip().lower() in INTERVIEWER:
            failures.append((i, "interviewer line", "quotes must come from participants, not the interviewer")); continue
        parts = pieces(q["quote"])
        if not parts or sum(len(p.split()) for p in parts) < 3:
            failures.append((i, "too short", q["quote"][:80])); continue
        hits = [m for m in cache[path] if in_order(parts, m["text"])]
        if not hits:
            failures.append((i, "not verbatim", q["quote"][:80])); continue
        ok = [m for m in hits if m["who"] == q["participant"] and (not q.get("timestamp") or m["ts"] == q["timestamp"])]
        if not ok:
            failures.append((i, "attribution mismatch", f'{q["participant"]} {q.get("timestamp")} vs {[(m["who"], m["ts"]) for m in hits]}')); continue
        results[i] = {"line": ok[0]["line"]}
    return results, failures

def main(tdir: str, qfile: str) -> int:
    data = json.loads(pathlib.Path(qfile).read_text(encoding="utf-8"))
    quotes = data["quotes"] if isinstance(data, dict) else data
    _, failures = verify(tdir, quotes)
    print(f"{len(quotes) - len(failures)}/{len(quotes)} quotes verified")
    for w in WARNINGS: print("WARN", w)
    for f in failures: print("FAIL", *f)
    return 1 if failures else 0

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:3]))
