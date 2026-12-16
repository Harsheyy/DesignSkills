#!/usr/bin/env python3
"""Report what changed between two dated captures of the same competitor. Deterministic.

Usage: diff_captures.py <old_capture_dir> <new_capture_dir> [--json]
Exit code 0 = no changes, 3 = changes found, 1 = error.

Compares: plans (added / removed / price or period changed, with before and after quotes), the toggle
state each page opened in, patterns seen (added / removed),
step count and step URLs, and the page text: lines added or removed that carry a price, a number,
a plan name or a heading. Cosmetic churn (whitespace, link URLs, tracking params) is ignored.
Screenshots are compared by hash only as a hint; the text diff is the evidence.
"""
import json, re, sys, hashlib, pathlib, difflib

def load(d):
    d = pathlib.Path(d); C = json.loads((d / "capture.json").read_text(encoding="utf-8")); return d, C

def clean_lines(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)                # drop link targets
    text = re.sub(r"!\[[^\]]*\]", "", text)                  # drop images
    out = []
    for l in text.splitlines():
        l = re.sub(r"\s+", " ", re.sub(r"[*_`]+", "", l)).strip()
        if l: out.append(l)
    return out

SIGNIFICANT = re.compile(r"[$€£¥₹]|\d|^#|free|trial|seat|user|month|year|annual|plan|tier|enterprise|contact", re.I)

def main(a, b, as_json=False):
    da, A = load(a); db, B = load(b)
    ch = {"from": A.get("captured_at"), "to": B.get("captured_at"), "competitor": B.get("competitor"),
          "plans": [], "patterns": {}, "steps": {}, "text": [], "screenshots_changed": []}
    key = lambda p: (p["name"] + (" / " + p["seat"] if p.get("seat") else "")).lower()
    pa = {key(p): p for p in A.get("plans", [])}; pb = {key(p): p for p in B.get("plans", [])}
    cur = lambda C: {s.get("currency") for s in C.get("steps", [])} - {None}
    if cur(A) and cur(B) and cur(A) != cur(B):
        ch["currency"] = {"was": sorted(cur(A)), "now": sorted(cur(B))}
    for k in sorted(set(pa) | set(pb)):
        if ch.get("currency"): break  # prices in different currencies aren't comparable: report the currency change only
        if k not in pb: ch["plans"].append({"plan": pa[k]["name"], "change": "removed", "was": pa[k].get("price")})
        elif k not in pa: ch["plans"].append({"plan": pb[k]["name"], "change": "added", "now": pb[k].get("price"), "evidence": pb[k].get("evidence")})
        else:
            for f in ("price", "period"):
                if (pa[k].get(f) or "") != (pb[k].get(f) or ""):
                    ch["plans"].append({"plan": pb[k]["name"], "change": f, "was": pa[k].get(f), "now": pb[k].get(f), "was_evidence": pa[k].get("evidence"), "evidence": pb[k].get("evidence")})
    sa = {x["pattern"].lower() for x in A.get("annotations", [])}; sb = {x["pattern"].lower() for x in B.get("annotations", [])}
    if sa != sb: ch["patterns"] = {"added": sorted(sb - sa), "removed": sorted(sa - sb)}
    ea = {(x["pattern"].lower(), x.get("step")): x.get("evidence") for x in A.get("annotations", [])}
    eb = {(x["pattern"].lower(), x.get("step")): x.get("evidence") for x in B.get("annotations", [])}
    ch["evidence_changed"] = [{"pattern": k[0], "step": k[1], "was": ea[k], "now": eb[k]} for k in sorted(set(ea) & set(eb), key=str) if ea[k] != eb[k]]
    ua = [s.get("url") for s in A.get("steps", [])]; ub = [s.get("url") for s in B.get("steps", [])]
    if len(ua) != len(ub) or [re.sub(r"[?#].*", "", u or "") for u in ua] != [re.sub(r"[?#].*", "", u or "") for u in ub]:
        ch["steps"] = {"was": len(ua), "now": len(ub), "urls_was": ua, "urls_now": ub}
    ch["loaded_state"] = [{"step": y["n"], "was": x.get("loaded_state"), "now": y.get("loaded_state")}
                          for x, y in zip(A.get("steps", []), B.get("steps", [])) if x.get("loaded_state") != y.get("loaded_state")]
    for sa_, sb_ in zip(A.get("steps", []), B.get("steps", [])):
        if sa_.get("markdown") and sb_.get("markdown"):
            la = clean_lines((da / sa_["markdown"]).read_text(encoding="utf-8")); lb = clean_lines((db / sb_["markdown"]).read_text(encoding="utf-8"))
            for op in difflib.ndiff(la, lb):
                if op[:2] in ("+ ", "- ") and SIGNIFICANT.search(op[2:]):
                    ch["text"].append({"step": sb_["n"], "change": "added" if op[0] == "+" else "removed", "line": op[2:][:200]})
        if sa_.get("screenshot") and sb_.get("screenshot"):
            ha = hashlib.sha256((da / sa_["screenshot"]).read_bytes()).hexdigest() if (da / sa_["screenshot"]).exists() else None
            hb = hashlib.sha256((db / sb_["screenshot"]).read_bytes()).hexdigest() if (db / sb_["screenshot"]).exists() else None
            if ha != hb: ch["screenshots_changed"].append(sb_["n"])
    changed = bool(ch["plans"] or ch["patterns"] or ch["steps"] or ch["text"] or ch["loaded_state"] or ch.get("currency") or ch["evidence_changed"])
    ch["changed"] = changed
    if as_json: print(json.dumps(ch, indent=2, ensure_ascii=False))
    else:
        print(f'{ch["competitor"]}: {ch["from"]} → {ch["to"]}: ' + ("CHANGES" if changed else "no changes"))
        for p in ch["plans"]:
            print(f'  plan {p["plan"]}: {p["change"]} {p.get("was","")} → {p.get("now","")}'.rstrip(" →"))
            if p.get("was_evidence"): print(f'    before: "{p["was_evidence"]}"')
            if p.get("evidence"): print(f'    after:  "{p["evidence"]}"')
        if ch.get("currency"): print(f'  currency changed {ch["currency"]["was"]} → {ch["currency"]["now"]}: likely the fetch location, not a price change. Re-capture with the same location before comparing prices.')
        for x in ch["evidence_changed"]: print(f'  pattern {x["pattern"]} (step {x["step"]}) evidence changed: "{x["was"]}" → "{x["now"]}"')
        for x in ch["loaded_state"]: print(f'  step {x["step"]} page now opens in {x["now"]!r} (was {x["was"]!r})')
        for k, v in ch["patterns"].items():
            for x in v: print(f"  pattern {k}: {x}")
        if ch["steps"]: print(f'  steps: {ch["steps"]["was"]} → {ch["steps"]["now"]}')
        for t in ch["text"][:40]: print(f'  step {t["step"]} {t["change"]}: {t["line"]}')
        if ch["screenshots_changed"] and not changed: print(f'  (screenshots differ on steps {ch["screenshots_changed"]} with no text change: likely rendering noise)')
    return 3 if changed else 0

if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--json"]
    if len(args) != 2: sys.exit(__doc__)
    sys.exit(main(args[0], args[1], "--json" in sys.argv))
