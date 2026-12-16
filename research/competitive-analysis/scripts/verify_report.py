#!/usr/bin/env python3
"""Check a rendered report against its verified sources: nothing in the HTML may say more than the evidence.

Usage: verify_report.py <analysis.json> <report.html>
Exit 0 = OK, 1 = failures.

Fails when:
- an element's data-src doesn't resolve, or its text (or an SVG mark's data-value) differs from what it resolves to;
- a data-claim names a claim that isn't in a verified capture;
- a quote (q.q) isn't exactly its claim's captured words;
- any visible text contains a digit outside a data-src element (numbers typed into the report have no source),
  except ordinal markers (class "n": evidence numbers, axis ticks);
- the analysis or any capture fails verification.
"""
import sys, pathlib, subprocess, json
from html.parser import HTMLParser
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from render_report import Data

HERE = pathlib.Path(__file__).resolve().parent
VOID = {"meta", "link", "br", "img", "input", "hr", "source", "circle", "line", "rect", "polyline", "path"}

class Walk(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.items, self.stray, self.claims = [], [], [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("data-claim"): self.claims.append(a["data-claim"])
        node = {"tag": tag, "a": a, "text": []}
        if tag in VOID or tag in ("circle",):
            if a.get("data-src"): self.items.append(node)
            if tag in VOID: return
        self.stack.append(node)
    def handle_startendtag(self, tag, attrs):
        a = dict(attrs)
        if a.get("data-claim"): self.claims.append(a["data-claim"])
        if a.get("data-src"): self.items.append({"tag": tag, "a": a, "text": []})
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                node = self.stack.pop(i)
                if node["a"].get("data-src"): self.items.append(node)
                if self.stack and node["a"].get("data-src"): self.stack[-1]["text"].append("".join(node["text"]))
                elif self.stack: self.stack[-1]["text"].append("".join(node["text"]))
                del self.stack[i:]
                return
    def handle_data(self, d):
        if not self.stack: return
        tags = [n["tag"] for n in self.stack]
        if any(t in ("style", "script", "title", "head") for t in tags): return
        for n in self.stack: pass
        self.stack[-1]["text"].append(d)
        sourced = any(n["a"].get("data-src") for n in self.stack)
        ordinal = any("n" in (n["a"].get("class") or "").split() for n in self.stack)
        if not sourced and not ordinal and any(ch.isdigit() for ch in d):
            self.stray.append(d.strip()[:80])

def main(analysis, report):
    errs = []
    r = subprocess.run([sys.executable, str(HERE / "verify_analysis.py"), analysis], capture_output=True, text=True)
    if r.returncode != 0: errs.append("analysis fails verify_analysis.py: the report can't be trusted until it passes")
    D = Data(analysis)
    w = Walk(); w.feed(pathlib.Path(report).read_text(encoding="utf-8"))
    checked = 0
    for it in w.items:
        src = it["a"]["data-src"]
        try: want = D.resolve(src)
        except Exception as e: errs.append(f"data-src {src!r} doesn't resolve ({e.__class__.__name__})"); continue
        got = it["a"].get("data-value") if "data-value" in it["a"] else "".join(it["text"]).strip()
        if it["tag"] in ("circle",) and "data-value" in it["a"]:
            try: ok = abs(float(got) - float(want)) < 1e-9
            except ValueError: ok = False
        else: ok = got == want
        if not ok: errs.append(f"{src}: report shows {got[:70]!r}, source says {want[:70]!r}")
        checked += 1
    for c in set(w.claims):
        if c not in D.claims: errs.append(f"data-claim {c!r} is not a verified claim")
    for s in w.stray: errs.append(f"number with no source in the report text: {s!r}")
    print(f"report: {checked} sourced values and quotes checked, {len(set(w.claims))} claims cited")
    for e in errs: print("FAIL", e)
    if not errs: print("OK")
    return 1 if errs else 0

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
