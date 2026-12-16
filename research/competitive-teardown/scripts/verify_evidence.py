#!/usr/bin/env python3
"""Check a teardown capture: every claim must quote the captured page verbatim.

Usage: verify_evidence.py <capture_dir>   (the folder holding capture.json and the step files)

capture.json:
{
  "competitor": "Acme", "captured_at": "2026-12-15T19:00:00Z", "method": "firecrawl" | "browser",
  "steps": [{"n": 1, "url": "https://...", "action": "Open pricing page", "markdown": "01-pricing.md", "screenshot": "01-pricing.png",
             "markdown_sha256": "<printed by save_capture.py>", "currency": "USD", "location": "US",
             "loaded_state": "annual" (which toggle state the page opened in, if any), "stopped": "<reason>" (only if the flow stopped here),
             "not_captured": [{"state": "monthly billing", "reason": "no browser or scrape actions available"}]}],
  "plans": [{"name": "Pro", "seat": "Dev" (optional, for per-seat-type prices), "price": "$10", "period": "per user / month, billed annually", "step": 1, "evidence": "<exact page text>"}],
  "annotations": [{"step": 1, "pattern": "decoy tier" | "other: <plain description>", "evidence": "<exact page text>", "note": "..."},
                  {"step": 1, "pattern": "annual-default toggle", "evidence_type": "screenshot", "evidence": "<what the screenshot shows, where>"}],
  "friction": [{"step": 1, "fields": 0, "decisions": 1, "clicks_to_next": 1}]
}

Rules: step files exist; every plan and annotation cites a step that exists; text evidence is 3+ words
and an exact substring (whitespace/quotes/markdown emphasis normalised) of that step's markdown; a plan's
evidence contains its price AND either its name or a quote that occurs only once on the page (so it
can't belong to another plan); every pattern is in references/patterns.md or starts with "other:".
evidence_type "screenshot" is allowed for annotations only (things page text can't show, like a
toggle's state): the step must have a screenshot, and it is reported as not script-verified.
markdown_sha256, when present, must match the saved file (proof it wasn't edited after capture).
A step with loaded_state needs an annotation on that step naming the state, or it's reported as unverified.
"""
import json, re, sys, pathlib, hashlib

def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace(" ", " ")
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)        # markdown links -> text
    s = re.sub(r"[*_`#>|]+", " ", s)                       # emphasis, headings, tables
    s = re.sub(r"\\(.)", r"\1", s)                         # escapes
    return re.sub(r"\s+", " ", s).strip().lower()

def vocabulary() -> set:
    """Pattern names: first column of the tables in references/patterns.md."""
    p = pathlib.Path(__file__).resolve().parent.parent / "references" / "patterns.md"
    out = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) >= 2 and cells[0] and cells[0] != "Pattern" and not set(cells[0]) <= set("-: "):
            out.add(cells[0].lower())
    return out

def main(cdir: str) -> int:
    d = pathlib.Path(cdir)
    C = json.loads((d / "capture.json").read_text(encoding="utf-8"))
    errs, vocab = [], vocabulary()
    md = {}
    for s in C.get("steps", []):
        for key in ("markdown", "screenshot"):
            if s.get(key) and not (d / s[key]).exists(): errs.append(f'step {s["n"]}: {key} file {s[key]} missing')
        if s.get("markdown") and (d / s["markdown"]).exists():
            raw = (d / s["markdown"]).read_bytes(); md[s["n"]] = norm(raw.decode("utf-8"))
            if s.get("markdown_sha256") and hashlib.sha256(raw).hexdigest() != s["markdown_sha256"]:
                errs.append(f'step {s["n"]}: {s["markdown"]} has changed since capture (sha256 mismatch)')
    if not C.get("captured_at"): errs.append("captured_at missing: every capture must be dated")
    shots = 0
    def check(kind, i, item):
        st = item.get("step")
        if kind == "annotation" and item.get("evidence_type") == "screenshot":
            nonlocal shots; shots += 1
            step = next((s for s in C.get("steps", []) if s["n"] == st), None)
            if not step or not step.get("screenshot"): errs.append(f"{kind} {i}: screenshot evidence but step {st} has no screenshot")
            if len(item.get("evidence", "").split()) < 4: errs.append(f"{kind} {i}: describe what the screenshot shows, and where")
            return
        if st not in md: errs.append(f"{kind} {i}: step {st} has no captured markdown"); return
        ev = norm(item.get("evidence", ""))
        if len(ev.split()) < 3: errs.append(f"{kind} {i}: evidence too short (3+ words): {item.get('evidence')!r}"); return
        if ev not in md[st]: errs.append(f'{kind} {i}: evidence not found verbatim on step {st}: {item["evidence"][:70]!r}'); return
        if kind == "plan":
            if norm(item.get("name", "x")) not in ev and md[st].count(ev) > 1:
                errs.append(f'plan {i} ({item.get("name")}): evidence appears {md[st].count(ev)} times on the page and doesn\'t name the plan; quote a longer, unique line')
    for i, p in enumerate(C.get("plans", [])):
        check("plan", i, p)
        if p.get("price") and not re.search(r"(?<![\d.,])" + re.escape(norm(p["price"])) + r"(?![\d.,])", norm(p.get("evidence", ""))):
            errs.append(f'plan {i} ({p.get("name")}): price {p["price"]!r} is not in its evidence')
    for i, a in enumerate(C.get("annotations", [])):
        check("annotation", i, a)
        pat = a.get("pattern", "").strip().lower()
        if not (pat in vocab or pat.startswith("other:")):
            errs.append(f'annotation {i}: pattern {a.get("pattern")!r} is not in patterns.md (use "other: <description>")')
    warns = []
    for s_ in C.get("steps", []):
        if s_.get("loaded_state") and not any(a.get("step") == s_["n"] and s_["loaded_state"].lower() in (a.get("evidence", "") + " " + a.get("note", "")).lower() for a in C.get("annotations", [])):
            warns.append(f'step {s_["n"]}: loaded_state {s_["loaded_state"]!r} has no annotation naming it (unverified)')
        if not s_.get("markdown_sha256"): warns.append(f'step {s_["n"]}: no markdown_sha256 (record the hash save_capture.py prints)')
    n_ok = len(C.get("plans", [])) + len(C.get("annotations", []))
    print(f'{C.get("competitor")}: {len(C.get("steps", []))} steps, {len(C.get("plans", []))} plans, {len(C.get("annotations", []))} annotations'
          + (f' ({shots} from screenshots, not script-verified)' if shots else ''))
    for w in warns: print("WARN", w)
    for e in errs: print("FAIL", e)
    if not errs: print("OK")
    return 1 if errs else 0

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
