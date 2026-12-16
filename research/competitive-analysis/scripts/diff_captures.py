#!/usr/bin/env python3
"""Report what changed between two dated captures of the same competitor. Deterministic.

Usage: diff_captures.py <old_capture_dir> <new_capture_dir> [--json]
Exit code 0 = no changes, 3 = changes found, 1 = error.

Compares, strongest signal first:
- messaging: each page's hero (first H1 and the line after it). A changed hero is a positioning move and
  often comes before a price change.
- plans: added / removed / price or period changed, with before and after quotes; currency changes.
- features: status changes (yes / partial / no / unknown), keyed by feature (+ tier).
- changelog / hiring / funding: entries new since the old capture.
- review themes: a theme's share moved only if the two 95% Wilson intervals don't overlap ("shift");
  overlapping intervals are noise and aren't reported.
- patterns added / removed, the toggle state each page opened in, step count and URLs.
- page text: lines added or removed that carry a price, a number or a plan term, compared as
  multisets (a moved line is not a change). Copyright lines and link targets are ignored. Other changed
  lines are only counted.
Steps are paired in order (step 1 with step 1...): capture flows in the same order each time.
Screenshots are compared by hash only as a hint; the text is the evidence.

Measured on Internet Archive history (2025): Notion and Figma pricing pages, 9 snapshot pairs with no
known change gave 0 significant text lines in 8 and 1 real copy edit in the 9th; both known price changes
(Notion Business $15 -> $20, May 2025; Figma seat types, March 2025) were flagged. Notion's homepage hero
changed 4 times in 11 monthly pairs and all 4 were caught, with no false hero changes; whole-heading diffs
were noisy (navigation menus: 34 flagged lines in one quiet pair, 3 once headings stopped counting as
significant), so only the hero is treated as messaging.
"""
import json, re, sys, hashlib, pathlib, collections, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verify_evidence import load, wilson

VOLATILE = re.compile(r"©|copyright \d{4}|all rights reserved", re.I)
SIGNIFICANT = re.compile(r"[$€£¥₹]|\d|free|trial|seat|user|month|year|annual|plan|tier|enterprise|contact", re.I)

def clean_lines(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)                # drop link targets
    text = re.sub(r"!\[[^\]]*\]", "", text)                  # drop images
    out = []
    for l in text.splitlines():
        l = re.sub(r"\s+", " ", re.sub(r"[*_`\[\]]+", "", l)).strip()
        if l and not VOLATILE.search(l): out.append(l)
    return out

DATEISH = re.compile(r"^\W*(\d{4}-\d{2}-\d{2}|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2},? \d{4}|\d{1,2} (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{4})\W*$", re.I)

def hero(lines):
    """First H1 and the next non-heading-marker line: the page's headline and subhead."""
    for i, l in enumerate(lines):
        if re.match(r"#\s", l):
            nxt = next((re.sub(r"^#+\s*", "", x) for x in lines[i + 1:i + 4] if x), "")
            if DATEISH.search(nxt): nxt = ""   # changelogs and blogs: the "subhead" is just the newest entry's date
            return re.sub(r"^#+\s*", "", l), nxt
    return None

def main(a, b, as_json=False):
    da, db = pathlib.Path(a), pathlib.Path(b)
    (A, CA), (B, CB) = load(da), load(db)
    ch = {"from": A.get("captured_at"), "to": B.get("captured_at"), "competitor": B.get("competitor"),
          "messaging": [], "plans": [], "features": [], "new_entries": [], "themes": [], "patterns": {}, "steps": {},
          "loaded_state": [], "text": [], "other_lines_changed": 0, "screenshots_changed": []}
    kind = lambda C, k: [c for c in C if c.get("kind") == k]

    # plans
    key = lambda p: (p.get("name", "") + (" / " + p["seat"] if p.get("seat") else "")).lower()
    pa = {key(p): p for p in kind(CA, "plan")}; pb = {key(p): p for p in kind(CB, "plan")}
    cur = lambda C: {s.get("currency") for s in C.get("steps", [])} - {None}
    if cur(A) and cur(B) and cur(A) != cur(B): ch["currency"] = {"was": sorted(cur(A)), "now": sorted(cur(B))}
    for k in sorted(set(pa) | set(pb)):
        if ch.get("currency"): break  # prices in different currencies aren't comparable
        if k not in pb: ch["plans"].append({"plan": pa[k]["name"], "change": "removed", "was": pa[k].get("price")})
        elif k not in pa: ch["plans"].append({"plan": pb[k]["name"], "change": "added", "now": pb[k].get("price"), "evidence": pb[k].get("evidence")})
        else:
            for f in ("price", "period"):
                if (pa[k].get(f) or "") != (pb[k].get(f) or ""):
                    ch["plans"].append({"plan": pb[k]["name"], "change": f, "was": pa[k].get(f), "now": pb[k].get(f), "was_evidence": pa[k].get("evidence"), "evidence": pb[k].get("evidence")})

    # features
    fkey = lambda f: (f.get("feature", "").lower(), (f.get("tier") or "").lower())
    fa = {fkey(f): f for f in kind(CA, "feature")}; fb = {fkey(f): f for f in kind(CB, "feature")}
    for k in sorted(set(fa) | set(fb)):
        was, now = fa.get(k, {}).get("status"), fb.get(k, {}).get("status")
        if was != now and not (was is None and now is None):
            ch["features"].append({"feature": k[0], "tier": k[1] or None, "was": was, "now": now,
                                   "was_evidence": fa.get(k, {}).get("evidence"), "evidence": fb.get(k, {}).get("evidence")})

    # dated entries new since the old capture
    for k_ in ("changelog", "hiring", "funding"):
        seen = {(c.get("date"), (c.get("evidence") or "").strip().lower()) for c in kind(CA, k_)}
        for c in kind(CB, k_):
            if (c.get("date"), (c.get("evidence") or "").strip().lower()) not in seen:
                ch["new_entries"].append({"kind": k_, "date": c.get("date"), "evidence": c.get("evidence")})

    # review themes: only non-overlapping 95% intervals count as a shift
    ta = {c.get("theme"): c for c in kind(CA, "theme")}; tb = {c.get("theme"): c for c in kind(CB, "theme")}
    for t in sorted(set(ta) & set(tb), key=str):
        x, y = ta[t], tb[t]
        if not all(isinstance(z.get(f), int) and z.get("n") for z in (x, y) for f in ("k", "n")): continue
        (l1, h1), (l2, h2) = wilson(x["k"], x["n"]), wilson(y["k"], y["n"])
        if h1 < l2 or h2 < l1:
            ch["themes"].append({"theme": t, "was": f'{x["k"]}/{x["n"]} ({l1:.0f}-{h1:.0f}%)', "now": f'{y["k"]}/{y["n"]} ({l2:.0f}-{h2:.0f}%)',
                                 "direction": "up" if l2 > h1 else "down"})
    for t in sorted(set(tb) - set(ta), key=str): ch["themes"].append({"theme": t, "was": None, "now": f'{tb[t].get("k")}/{tb[t].get("n")}', "direction": "new"})

    # patterns
    pat = lambda C: {(c.get("pattern") or "").lower() for c in kind(C, "pattern")}
    if pat(CA) != pat(CB): ch["patterns"] = {"added": sorted(pat(CB) - pat(CA)), "removed": sorted(pat(CA) - pat(CB))}
    ea = {((c.get("pattern") or "").lower(), c.get("step")): c.get("evidence") for c in kind(CA, "pattern")}
    eb = {((c.get("pattern") or "").lower(), c.get("step")): c.get("evidence") for c in kind(CB, "pattern")}
    ch["evidence_changed"] = [{"pattern": k[0], "step": k[1], "was": ea[k], "now": eb[k]} for k in sorted(set(ea) & set(eb), key=str) if ea[k] != eb[k]]

    # steps
    ua = [s.get("url") for s in A.get("steps", [])]; ub = [s.get("url") for s in B.get("steps", [])]
    strip = lambda u: re.sub(r"^https?://web\.archive\.org/web/\d+(id_)?/", "", re.sub(r"[?#].*", "", u or ""))
    if len(ua) != len(ub) or [strip(u) for u in ua] != [strip(u) for u in ub]:
        ch["steps"] = {"was": len(ua), "now": len(ub), "urls_was": ua, "urls_now": ub}
    for x, y in zip(A.get("steps", []), B.get("steps", [])):
        if x.get("loaded_state") != y.get("loaded_state"): ch["loaded_state"].append({"step": y["n"], "was": x.get("loaded_state"), "now": y.get("loaded_state")})
        if x.get("kind", "page") == "page" and y.get("kind", "page") == "page" and x.get("markdown") and y.get("markdown") \
                and (da / x["markdown"]).exists() and (db / y["markdown"]).exists():
            la = clean_lines((da / x["markdown"]).read_text(encoding="utf-8")); lb = clean_lines((db / y["markdown"]).read_text(encoding="utf-8"))
            ha, hb = hero(la), hero(lb)
            if ha != hb and (ha or hb):
                ch["messaging"].append({"step": y["n"], "url": strip(y.get("url")), "was": ha, "now": hb})
            ma, mb = collections.Counter(la), collections.Counter(lb)
            for sign, diff in (("removed", ma - mb), ("added", mb - ma)):
                for l in diff:
                    if SIGNIFICANT.search(l): ch["text"].append({"step": y["n"], "change": sign, "line": l[:200]})
                    else: ch["other_lines_changed"] += diff[l]
        if x.get("screenshot") and y.get("screenshot"):
            ha_ = hashlib.sha256((da / x["screenshot"]).read_bytes()).hexdigest() if (da / x["screenshot"]).exists() else None
            hb_ = hashlib.sha256((db / y["screenshot"]).read_bytes()).hexdigest() if (db / y["screenshot"]).exists() else None
            if ha_ != hb_: ch["screenshots_changed"].append(y["n"])

    changed = bool(ch["messaging"] or ch["plans"] or ch["features"] or ch["new_entries"] or ch["themes"] or ch["patterns"]
                   or ch["steps"] or ch["text"] or ch["loaded_state"] or ch.get("currency") or ch["evidence_changed"])
    ch["changed"] = changed
    if as_json: print(json.dumps(ch, indent=2, ensure_ascii=False))
    else:
        print(f'{ch["competitor"]}: {ch["from"]} → {ch["to"]}: ' + ("CHANGES" if changed else "no changes"))
        for m in ch["messaging"]:
            print(f'  MESSAGING step {m["step"]} ({m["url"]}):')
            print(f'    before: {" / ".join(m["was"]) if m["was"] else "(no H1)"}')
            print(f'    after:  {" / ".join(m["now"]) if m["now"] else "(no H1)"}')
        for p in ch["plans"]:
            print(f'  plan {p["plan"]}: {p["change"]} {p.get("was","")} → {p.get("now","")}'.rstrip(" →"))
            if p.get("was_evidence"): print(f'    before: "{p["was_evidence"]}"')
            if p.get("evidence"): print(f'    after:  "{p["evidence"]}"')
        if ch.get("currency"): print(f'  currency changed {ch["currency"]["was"]} → {ch["currency"]["now"]}: likely the fetch location, not a price change. Re-capture with the same location before comparing prices.')
        for f in ch["features"]: print(f'  feature {f["feature"]}{" (" + f["tier"] + ")" if f["tier"] else ""}: {f["was"]} → {f["now"]}' + (f'  "{f["evidence"]}"' if f.get("evidence") else ""))
        for e in ch["new_entries"]: print(f'  new {e["kind"]} {e["date"]}: "{e["evidence"]}"')
        for t in ch["themes"]: print(f'  review theme {t["theme"]}: {t["direction"]} {t["was"]} → {t["now"]}')
        for x in ch["evidence_changed"]: print(f'  pattern {x["pattern"]} (step {x["step"]}) evidence changed: "{x["was"]}" → "{x["now"]}"')
        for x in ch["loaded_state"]: print(f'  step {x["step"]} page now opens in {x["now"]!r} (was {x["was"]!r})')
        for k, v in ch["patterns"].items():
            for x in v: print(f"  pattern {k}: {x}")
        if ch["steps"]: print(f'  steps: {ch["steps"]["was"]} → {ch["steps"]["now"]}')
        for t in ch["text"][:40]: print(f'  step {t["step"]} {t["change"]}: {t["line"]}')
        if len(ch["text"]) > 40: print(f'  … {len(ch["text"]) - 40} more significant lines (--json for all)')
        if ch["other_lines_changed"]: print(f'  ({ch["other_lines_changed"]} other lines changed with no price, number or plan term)')
        if ch["screenshots_changed"] and not changed: print(f'  (screenshots differ on steps {ch["screenshots_changed"]} with no text change: likely rendering noise)')
    return 3 if changed else 0

if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--json"]
    if len(args) != 2: sys.exit(__doc__)
    sys.exit(main(args[0], args[1], "--json" in sys.argv))
