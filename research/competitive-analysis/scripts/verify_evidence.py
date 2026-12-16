#!/usr/bin/env python3
"""Check one competitor capture: every claim must be backed by the captured material, checked by script.

Usage: verify_evidence.py <capture_dir> [--json]   (the folder holding capture.json and the step files)
Exit 0 = OK, 1 = failures.

capture.json (v2; v1 captures with top-level "plans"/"annotations" still verify unchanged):
{
  "competitor": "Acme", "captured_at": "2026-12-15T19:00:00Z", "method": "firecrawl" | "browser" | "wayback" | "mixed",
  "steps": [{"n": 1, "url": "https://...", "action": "Open pricing page", "markdown": "01-pricing.md", "screenshot": "01-pricing.png",
             "markdown_sha256": "<printed by save_capture.py / wayback.py / reviews.py>", "currency": "USD", "location": "US",
             "kind": "page" (default) | "reviews" | "internal", "captured_at": "<only when it differs, e.g. a Wayback snapshot>",
             "source_type": "first_party" (default for pages) | "third_party" | "review" (default for kind reviews) | "internal",
             "loaded_state": "annual", "stopped": "<reason>", "not_captured": [{"state": "...", "reason": "..."}]}],
  "claims": [
    {"id": "c1", "dimension": "pricing", "kind": "plan", "name": "Pro", "seat": "Dev", "price": "$10", "period": "per user / month",
     "step": 1, "evidence": "<exact page text>", "source_type": "first_party", "reliability": "B2"},
    {"id": "c2", "dimension": "pricing", "kind": "pattern", "pattern": "decoy tier", "step": 1, "evidence": "...", "note": "..."},
    {"id": "c3", "dimension": "features", "kind": "feature", "feature": "SSO", "aliases": ["SAML"], "status": "yes|partial|no|unknown",
     "tier": "Enterprise", "step": 2, "evidence": "<quote that names the feature>"},
    {"id": "c4", "dimension": "features", "kind": "feature", "feature": "HIPAA BAA", "status": "unknown", "pages_checked": [2, 3, 5]},
    {"id": "c5", "dimension": "positioning", "kind": "absence", "terms": ["offline"], "pages_checked": [1, 4],
     "claim": "Messaging never mentions offline use"},
    {"id": "c6", "dimension": "sentiment", "kind": "theme", "theme": "crash_load", "k": 41, "n": 120, "kappa": 0.81,
     "date_range": "2026-03-02..2026-12-13", "sources": ["apple-app-store-us"], "codebook": "codebook-v1",
     "claim": "34% (95% CI 26-43%) of sampled reviews report crashes", "quotes": [{"step": 6, "evidence": "..."}]},
    {"id": "c7", "dimension": "momentum", "kind": "changelog", "date": "2026-11-20", "step": 7, "evidence": "..."},
    {"id": "c8", "dimension": "positioning", "kind": "interpretation", "claim": "Repositioning from docs to AI agents",
     "basis": ["c9", "c10"]}],
  "friction": [{"step": 1, "fields": 0, "decisions": 1, "clicks_to_next": 1}]
}
Every v2 claim needs id (unique), dimension (see DIMENSIONS), kind, source_type, and reliability (Admiralty code:
source reliability A-F x information credibility 1-6, e.g. "B2"; see references/evidence.md).

Rules:
- Text evidence is 3+ words and an exact substring (whitespace, quotes, markdown emphasis normalised) of the
  cited step's text. evidence_type "screenshot" only for kind pattern/headline/design (things page text can't show).
- A claim's source_type must equal its step's: a competitor's word about itself and a customer's word about it stay apart.
- plan: price inside its evidence; the evidence names the plan or is unique on the page.
- pattern: name is in a vocabulary table (references/patterns.md, references/dimensions/*.md) or "other: ...".
- feature: yes/partial/no need text evidence that names the feature (or an alias). "no" is never inferred from
  silence: no quote, no "no". unknown needs pages_checked, and fails if the feature or an alias appears on one of them.
- absence: none of its terms may appear on any of pages_checked (checked here, so "they never say X" is real).
- theme: integers 0 <= k <= n; kappa >= 0.6 from two independent coding passes (scripts/agreement.py); date_range,
  sources, codebook; 1+ quotes, each verbatim on a reviews/internal step. A percentage must equal round(100k/n) and
  carry the 95% Wilson interval computed here; if that interval is wider than +-10 points, the claim must be
  "anecdotal": true and give counts ("k of n"), not a percentage. "sampling": "random" | "stratified"
  (stratified by rating, say): a stratified sample's raw share isn't prevalence, so a percentage needs
  "weighted": true (reweighted to the population; the arithmetic is then the analyst's, and is not re-checked).
- changelog / hiring / funding: "date" (YYYY-MM-DD) plus text evidence.
- interpretation (kind, or "interpretation": true on any claim): needs "basis", ids of claims in this capture.
- markdown_sha256, when present, must match the saved file (proof it wasn't edited after capture).
"""
import json, re, sys, pathlib, hashlib, math

DIMENSIONS = {"pricing", "onboarding", "positioning", "features", "core_task", "design", "trust", "integrations", "sentiment", "momentum"}
SOURCE_TYPES = {"first_party", "third_party", "review", "internal"}
SCREENSHOT_KINDS = {"pattern", "headline", "design"}
DATED_KINDS = {"changelog", "hiring", "funding"}
KAPPA_MIN, CI_MAX_HALF = 0.6, 10.0

def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace(" ", " ")
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)        # markdown links -> text
    s = re.sub(r"[*_`#>|]+", " ", s)                       # emphasis, headings, tables
    s = re.sub(r"\\(.)", r"\1", s)                         # escapes
    return re.sub(r"\s+", " ", s).strip().lower()

def vocabulary() -> set:
    """Pattern names: first column of tables headed 'Pattern' in references/patterns.md and references/dimensions/*.md."""
    root = pathlib.Path(__file__).resolve().parent.parent / "references"
    out = set()
    for p in [root / "patterns.md", *sorted((root / "dimensions").glob("*.md"))]:
        if not p.exists(): continue
        in_table = False
        for line in p.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.lstrip().startswith("|"): in_table = False; continue
            if cells[0] == "Pattern": in_table = True; continue
            if in_table and cells[0] and not set(cells[0]) <= set("-: "): out.add(cells[0].lower())
    return out

def wilson(k, n, z=1.96):
    if n == 0: return 0.0, 100.0
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * max(0.0, c - h), 100 * min(1.0, c + h)

def legacy_claims(C):
    """v1 plans/annotations as v2 claims, so old captures verify (and diff) under the same rules."""
    out = []
    for i, p in enumerate(C.get("plans", [])):
        out.append({"id": f"plan{i}", "dimension": "pricing", "kind": "plan", "source_type": "first_party", "_legacy": f"plan {i}", **p})
    for i, a in enumerate(C.get("annotations", [])):
        out.append({"id": f"annotation{i}", "dimension": "pricing", "kind": "pattern", "source_type": "first_party", "_legacy": f"annotation {i}", **a})
    return out

def load(d):
    d = pathlib.Path(d)
    C = json.loads((d / "capture.json").read_text(encoding="utf-8"))
    return C, legacy_claims(C) + list(C.get("claims", []))

def term_in(t, text):
    t = norm(t)
    return bool(t) and re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", text) is not None

def main(cdir: str, as_json=False) -> int:
    d = pathlib.Path(cdir)
    C, claims = load(d)
    errs, warns, vocab = [], [], vocabulary()
    steps = {s["n"]: s for s in C.get("steps", [])}
    md = {}
    for s in C.get("steps", []):
        s.setdefault("source_type", "review" if s.get("kind") == "reviews" else "internal" if s.get("kind") == "internal" else "first_party")
        for key in ("markdown", "screenshot"):
            if s.get(key) and not (d / s[key]).exists(): errs.append(f'step {s["n"]}: {key} file {s[key]} missing')
        if s.get("markdown") and (d / s["markdown"]).exists():
            raw = (d / s["markdown"]).read_bytes(); md[s["n"]] = norm(raw.decode("utf-8"))
            if s.get("markdown_sha256") and hashlib.sha256(raw).hexdigest() != s["markdown_sha256"]:
                errs.append(f'step {s["n"]}: {s["markdown"]} has changed since capture (sha256 mismatch)')
            if not s.get("markdown_sha256"): warns.append(f'step {s["n"]}: no markdown_sha256 (record the hash the capture script prints)')
        if s.get("source_type") not in SOURCE_TYPES: errs.append(f'step {s["n"]}: source_type {s.get("source_type")!r} not one of {sorted(SOURCE_TYPES)}')
    if not C.get("captured_at"): errs.append("captured_at missing: every capture must be dated")

    ids = {}
    for c in claims:
        if c.get("id") in ids: errs.append(f'claim {c.get("id")}: duplicate id')
        ids[c.get("id")] = c
    counts = {"verified": 0, "screenshot": 0, "interpretation": 0}
    label = lambda c: c.get("_legacy") or f'claim {c.get("id")}'

    def text_ok(c, st, ev, what="evidence"):
        """Verbatim check of one quote on one step. Returns the normalised quote or None."""
        if st not in steps: errs.append(f"{label(c)}: step {st} does not exist"); return None
        if st not in md: errs.append(f"{label(c)}: step {st} has no captured text"); return None
        if steps[st].get("source_type") != c.get("source_type"):
            errs.append(f'{label(c)}: source_type {c.get("source_type")!r} but step {st} is {steps[st].get("source_type")!r}: keep first-party, third-party and review evidence apart')
        e = norm(ev or "")
        if len(e.split()) < 3: errs.append(f"{label(c)}: {what} too short (3+ words): {ev!r}"); return None
        if e not in md[st]: errs.append(f"{label(c)}: {what} not found verbatim on step {st}: {(ev or '')[:70]!r}"); return None
        return e

    names_feature = lambda c, text: any(term_in(t, text) for t in [c.get("feature", "")] + list(c.get("aliases", [])))

    for c in claims:
        L, kind = label(c), c.get("kind")
        if not c.get("_legacy"):
            for f in ("id", "dimension", "kind", "source_type", "reliability"):
                if not c.get(f) and not (f == "reliability" and kind == "interpretation"): errs.append(f"{L}: {f} missing")
            if c.get("dimension") and c["dimension"] not in DIMENSIONS: errs.append(f'{L}: dimension {c["dimension"]!r} not one of {sorted(DIMENSIONS)}')
            if c.get("source_type") and c["source_type"] not in SOURCE_TYPES: errs.append(f'{L}: source_type {c["source_type"]!r} not one of {sorted(SOURCE_TYPES)}')
            if c.get("reliability") and not re.fullmatch(r"[A-F][1-6]", str(c["reliability"])): errs.append(f'{L}: reliability {c["reliability"]!r} is not an Admiralty code like B2')
        if kind == "interpretation" or c.get("interpretation") is True:
            counts["interpretation"] += 1
            basis = c.get("basis") or []
            if not basis: errs.append(f"{L}: an interpretation needs basis: the ids of the claims it rests on")
            for b in basis:
                if b not in ids: errs.append(f"{L}: basis {b!r} is not a claim in this capture")
            if kind == "interpretation": continue
        if c.get("evidence_type") == "screenshot":
            if kind not in SCREENSHOT_KINDS: errs.append(f"{L}: screenshot evidence is only for {sorted(SCREENSHOT_KINDS)}; a {kind} needs a quote")
            st = steps.get(c.get("step"))
            if not st or not st.get("screenshot"): errs.append(f'{L}: screenshot evidence but step {c.get("step")} has no screenshot')
            if len((c.get("evidence") or "").split()) < 4: errs.append(f"{L}: describe what the screenshot shows, and where")
            counts["screenshot"] += 1
        elif kind == "plan":
            e = text_ok(c, c.get("step"), c.get("evidence"))
            if e is not None:
                if norm(c.get("name", "x")) not in e and md[c["step"]].count(e) > 1:
                    errs.append(f'{L} ({c.get("name")}): evidence appears {md[c["step"]].count(e)} times on the page and doesn\'t name the plan; quote a longer, unique line')
                counts["verified"] += 1
            if c.get("price") and not re.search(r"(?<![\d.,])" + re.escape(norm(c["price"])) + r"(?![\d.,])", norm(c.get("evidence", ""))):
                errs.append(f'{L} ({c.get("name")}): price {c["price"]!r} is not in its evidence')
        elif kind == "feature":
            status = c.get("status")
            if status not in ("yes", "partial", "no", "unknown"): errs.append(f"{L}: status {status!r} must be yes, partial, no or unknown"); continue
            if status == "unknown":
                pc = c.get("pages_checked") or []
                if not pc: errs.append(f"{L}: unknown needs pages_checked: the steps you looked at")
                for st in pc:
                    if st not in md: errs.append(f"{L}: pages_checked step {st} has no captured text")
                    elif names_feature(c, md[st]): errs.append(f'{L}: "{c.get("feature")}" appears on checked step {st}: quote it and set yes/partial/no instead of unknown')
                continue
            if not c.get("evidence"):
                errs.append(f'{L}: status {status!r} with no quote. A "no" needs an explicit statement (e.g. "SSO available on Enterprise only"); without one the status is unknown, with pages_checked')
                continue
            e = text_ok(c, c.get("step"), c.get("evidence"))
            if e is not None:
                if not names_feature(c, e): errs.append(f'{L}: evidence doesn\'t name "{c.get("feature")}" (or an alias), so it can\'t show status {status!r}')
                else: counts["verified"] += 1
        elif kind == "absence":
            terms, pc = c.get("terms") or [], c.get("pages_checked") or []
            if not terms or not pc: errs.append(f"{L}: absence needs terms and pages_checked")
            for st in pc:
                if st not in md: errs.append(f"{L}: pages_checked step {st} has no captured text"); continue
                for t in terms:
                    if term_in(t, md[st]): errs.append(f'{L}: term {t!r} DOES appear on step {st}, so this absence is false')
            counts["verified"] += 1
        elif kind == "theme":
            k, n = c.get("k"), c.get("n")
            if not (isinstance(k, int) and isinstance(n, int) and 0 <= k <= n and n > 0): errs.append(f"{L}: needs integer counts 0 <= k <= n, n > 0"); continue
            kap = c.get("kappa")
            if not isinstance(kap, (int, float)): errs.append(f"{L}: kappa missing: themes need two independent coding passes (scripts/agreement.py)")
            elif kap < KAPPA_MIN: errs.append(f"{L}: kappa {kap} < {KAPPA_MIN}: coders didn't agree on this theme; sharpen the codebook and recode, or drop it")
            for f in ("date_range", "sources", "codebook"):
                if not c.get(f): errs.append(f"{L}: {f} missing")
            if c.get("date_range") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.\.\d{4}-\d{2}-\d{2}", c["date_range"]): errs.append(f"{L}: date_range must be YYYY-MM-DD..YYYY-MM-DD")
            quotes = c.get("quotes") or []
            if not quotes: errs.append(f"{L}: a theme needs 1+ verbatim review quotes")
            for q in quotes:
                if text_ok(c, q.get("step"), q.get("evidence"), "quote") is not None and steps[q["step"]].get("kind") not in ("reviews", "internal"):
                    errs.append(f'{L}: quote cites step {q["step"]}, which is not a reviews/internal step')
            lo, hi = wilson(k, n)
            pcts = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", c.get("claim", ""))]
            nums = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)", c.get("claim", ""))]
            if pcts and c.get("sampling") == "stratified" and not c.get("weighted"):
                errs.append(f"{L}: a percentage from a stratified sample misstates prevalence: give counts, or reweight to the population and set weighted: true")
            if pcts and not c.get("weighted"):
                share = 100 * k / n
                if abs(pcts[0] - share) > 0.5: errs.append(f"{L}: claim says {pcts[0]:g}% but k/n = {k}/{n} = {share:.0f}%")
                if (hi - lo) / 2 > CI_MAX_HALF:
                    errs.append(f"{L}: 95% CI is {lo:.0f}-{hi:.0f}% (+-{(hi - lo) / 2:.0f} pts) at n={n}: mark anecdotal and state \"{k} of {n}\", not a percentage")
                elif not any(abs(a - lo) <= 1 for a in nums) or not any(abs(b - hi) <= 1 for b in nums):
                    errs.append(f"{L}: give the 95% interval with the percentage: \"{share:.0f}% (95% CI {lo:.0f}-{hi:.0f}%)\"")
            elif (hi - lo) / 2 > CI_MAX_HALF and not c.get("anecdotal"):
                warns.append(f'{L}: n={n} gives a 95% CI of +-{(hi - lo) / 2:.0f} pts: mark "anecdotal": true')
            counts["verified"] += 1
        else:  # pattern, headline, proof_point, trust, integration, changelog, hiring, funding, design, fact, ...
            if kind == "pattern":
                pat = (c.get("pattern") or "").strip().lower()
                if not (pat in vocab or pat.startswith("other:")):
                    errs.append(f'{L}: pattern {c.get("pattern")!r} is not in a vocabulary table (use "other: <description>")')
            if kind in DATED_KINDS and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(c.get("date", ""))):
                errs.append(f"{L}: a {kind} claim needs date YYYY-MM-DD")
            if text_ok(c, c.get("step"), c.get("evidence")) is not None: counts["verified"] += 1

    for s in C.get("steps", []):
        if s.get("loaded_state") and not any(c.get("step") == s["n"] and s["loaded_state"].lower() in ((c.get("evidence") or "") + " " + (c.get("note") or "")).lower() for c in claims):
            warns.append(f'step {s["n"]}: loaded_state {s["loaded_state"]!r} has no claim naming it (unverified)')

    by_dim = {}
    for c in claims: by_dim[c.get("dimension", "?")] = by_dim.get(c.get("dimension", "?"), 0) + 1
    result = {"competitor": C.get("competitor"), "steps": len(steps), "claims": len(claims), "by_dimension": by_dim, **counts,
              "ok": not errs, "errors": errs, "warnings": warns}
    if as_json: print(json.dumps(result, indent=2))
    else:
        print(f'{C.get("competitor")}: {len(steps)} steps, {len(claims)} claims ' + json.dumps(by_dim)
              + (f' ({counts["screenshot"]} from screenshots, not script-verified)' if counts["screenshot"] else '')
              + (f' ({counts["interpretation"]} interpretations)' if counts["interpretation"] else ''))
        for w in warns: print("WARN", w)
        for e in errs: print("FAIL", e)
        if not errs: print("OK")
    return 1 if errs else 0

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--json"]
    if len(args) != 1: sys.exit(__doc__)
    sys.exit(main(args[0], "--json" in sys.argv))
