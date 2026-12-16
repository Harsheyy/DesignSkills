#!/usr/bin/env python3
"""Check the cross-competitor synthesis: every score, placement, opportunity and prediction must point at
verified claims, and the analysis must answer the questions it was scoped to answer.

Usage: verify_analysis.py <analysis.json> [--today YYYY-MM-DD]
Exit 0 = OK, 1 = failures. Runs verify_evidence.py on every capture it references first.

analysis.json (paths relative to this file):
{
  "date": "2026-12-16", "depth": "quick" | "standard" | "full",
  "kits": [{"id": "K1", "question": "Where can we win on price?", "decision": "Q1 pricing change", "by": "2027-02-01"}],
  "competitors": [{"name": "Acme", "tier": "direct" | "indirect" | "substitute" | "baseline", "capture": "competitors/acme/2026-12-16T0100Z"}],
  "answers": [{"kit": "K1", "answer": "...", "claims": ["Acme/c3", "Beta/c7"]}],
  "scorecard": {"criteria": [{"name": "Price for 10 seats", "weight": 0.4, "kits": ["K1"]}],
                "scores": [{"competitor": "Acme", "criterion": "Price for 10 seats", "score": 3, "claims": ["Acme/c1"]}]},
  "positioning_map": {"x": "Generalist <-> Clinical", "y": "Self-serve <-> Sales-led",
                      "points": [{"competitor": "Acme", "x": 0.2, "y": 0.8, "claims": ["Acme/c5"], "judgment": true}]},
  "canvas": {"factors": ["Price", "SSO"], "levels": [{"competitor": "Acme", "factor": "Price", "level": 4, "claims": ["Acme/c1"]}],
             "errc": {"eliminate": [], "reduce": [], "raise": [], "create": []}},
  "kano": [{"factor": "SSO", "category": "must-be" | "performance" | "attractive" | "indifferent", "claims": ["Acme/c9"]}],
  "opportunities": [{"id": "O1", "statement": "...", "kits": ["K2"], "complaint_claims": ["Acme/c6"],
                     "absence": [{"competitor": "Acme", "claims": ["Acme/c4"]}, ...one per non-baseline competitor]}],
  "predictions": [{"id": "P1", "competitor": "Acme", "statement": "Moves SSO to Business by 2027-06-30", "by": "2027-06-30",
                   "basis": ["Acme/c3"], "outcome": null | "hit" | "miss", "scored_on": "YYYY-MM-DD", "outcome_claims": []}]
}
Claim references are "<competitor name>/<claim id>" and must exist in that competitor's verified capture.

Rules: every capture verifies; there is a baseline row (the user's own product) or a warning; every KIT has an
answer citing claims; criteria weights sum to 1 and each criterion serves a KIT; every score, canvas level, Kano
category and map point cites 1+ claims; map points are marked judgment; complaint_claims are review/internal
themes; each opportunity has absence evidence for every non-baseline competitor, and that evidence is a
feature claim with status no/unknown or an absence claim (silence you checked, not silence you assumed);
predictions are dated after the analysis, cite a basis, and are scored (hit/miss with outcome_claims) only after
their date.
"""
import json, re, sys, pathlib, datetime, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verify_evidence import load

HERE = pathlib.Path(__file__).resolve().parent

def main(path, today=None):
    p = pathlib.Path(path); A = json.loads(p.read_text(encoding="utf-8")); root = p.parent
    errs, warns = [], []
    today = today or datetime.date.today().isoformat()
    comps, claims = {}, {}
    for c in A.get("competitors", []):
        comps[c["name"]] = c
        if c.get("tier") not in ("direct", "indirect", "substitute", "baseline"): errs.append(f'competitor {c["name"]}: tier must be direct, indirect, substitute or baseline')
        if not c.get("capture"):
            if c.get("tier") != "substitute": errs.append(f'competitor {c["name"]}: no capture')
            continue
        cd = root / c["capture"]
        if not (cd / "capture.json").exists(): errs.append(f'competitor {c["name"]}: {c["capture"]}/capture.json missing'); continue
        r = subprocess.run([sys.executable, str(HERE / "verify_evidence.py"), str(cd), "--json"], capture_output=True, text=True)
        try: res = json.loads(r.stdout)
        except ValueError: errs.append(f'competitor {c["name"]}: verifier crashed: {r.stderr[-200:]}'); continue
        if not res["ok"]: errs.append(f'competitor {c["name"]}: capture fails verification ({len(res["errors"])} errors): run verify_evidence.py on it')
        for cl in load(cd)[1]: claims[f'{c["name"]}/{cl.get("id")}'] = cl
    if not any(c.get("tier") == "baseline" for c in comps.values()):
        warns.append("no baseline row: add the user's own product (tier baseline) so the tables show where they stand")
    for c in A.get("competitors", []):
        for h in c.get("history", []):
            hd = root / h
            if not (hd / "capture.json").exists(): errs.append(f'competitor {c["name"]}: history capture {h} missing'); continue
            r = subprocess.run([sys.executable, str(HERE / "verify_evidence.py"), str(hd), "--json"], capture_output=True, text=True)
            if not json.loads(r.stdout or '{"ok": false}')["ok"]: errs.append(f'competitor {c["name"]}: history capture {h} fails verification')
            for cl in load(hd)[1]: claims[f'{h}#{cl.get("id")}'] = cl
    kits = {k["id"]: k for k in A.get("kits", [])}
    if not kits:
        if A.get("scoped") is False: warns.append("not scoped: no KITs, so this renders as a competitor profile, not a recommendation")
        else: errs.append("no kits: scope the analysis to 3-5 questions tied to decisions before capturing (or set scoped: false for a profile)")
    for k in kits.values():
        if not k.get("decision"): errs.append(f'kit {k["id"]}: name the decision it feeds')

    def refs(where, lst, need=1):
        lst = lst or []
        if len(lst) < need: errs.append(f"{where}: cites no claims")
        for r in lst:
            if r not in claims: errs.append(f"{where}: claim {r!r} not found (use '<competitor>/<claim id>' from a verified capture)")
        return [claims[r] for r in lst if r in claims]

    answered = set()
    for a in A.get("answers", []):
        answered.add(a.get("kit")); refs(f'answer to {a.get("kit")}', a.get("claims"))
    for k in kits:
        if k not in answered: errs.append(f"kit {k}: not answered: the summary must answer every scoping question")

    sc = A.get("scorecard")
    if sc:
        crit = {c["name"]: c for c in sc.get("criteria", [])}
        tw = sum(c.get("weight", 0) for c in crit.values())
        if abs(tw - 1) > 0.01: errs.append(f"scorecard: weights sum to {tw:g}, not 1")
        for c in crit.values():
            if not set(c.get("kits", [])) & set(kits): warns.append(f'scorecard criterion {c["name"]!r} serves no KIT: cut it or tie it to one')
        for s in sc.get("scores", []):
            if s.get("criterion") not in crit: errs.append(f'score {s.get("competitor")}/{s.get("criterion")}: unknown criterion')
            if s.get("competitor") not in comps: errs.append(f'score: unknown competitor {s.get("competitor")!r}')
            refs(f'score {s.get("competitor")}/{s.get("criterion")}', s.get("claims"))
    pm = A.get("positioning_map")
    if pm:
        for pt in pm.get("points", []):
            if pt.get("judgment") is not True: errs.append(f'map point {pt.get("competitor")}: placement is judgment; mark "judgment": true')
            refs(f'map point {pt.get("competitor")}', pt.get("claims"))
    cv = A.get("canvas")
    if cv:
        for lv in cv.get("levels", []):
            if lv.get("factor") not in cv.get("factors", []): errs.append(f'canvas level {lv.get("competitor")}/{lv.get("factor")}: unknown factor')
            refs(f'canvas {lv.get("competitor")}/{lv.get("factor")}', lv.get("claims"))
    for kn in A.get("kano", []):
        if kn.get("category") not in ("must-be", "performance", "attractive", "indifferent", "reverse"): errs.append(f'kano {kn.get("factor")}: bad category')
        refs(f'kano {kn.get("factor")}', kn.get("claims"))

    rivals = [n for n, c in comps.items() if c.get("tier") != "baseline" and c.get("capture")]
    for o in A.get("opportunities", []):
        L = f'opportunity {o.get("id")}'
        if not set(o.get("kits", [])) & set(kits): warns.append(f"{L}: serves no KIT")
        for cl in refs(f"{L} complaints", o.get("complaint_claims")):
            if cl.get("kind") != "theme" or cl.get("source_type") not in ("review", "internal"):
                errs.append(f'{L}: complaint {cl.get("id")} is not a review/internal theme: an opportunity starts from what customers say')
        covered = {}
        for ab in o.get("absence", []):
            ok = []
            for cl in refs(f'{L} absence for {ab.get("competitor")}', ab.get("claims")):
                if (cl.get("kind") == "feature" and cl.get("status") in ("no", "unknown")) or cl.get("kind") == "absence": ok.append(cl)
                else: errs.append(f'{L}: {ab.get("competitor")}/{cl.get("id")} is not evidence of absence (need a feature no/unknown or an absence claim)')
            if ok: covered[ab.get("competitor")] = ok
        for r in rivals:
            if r not in covered: errs.append(f"{L}: no checked evidence that {r} leaves this unaddressed; without it this is not an opportunity")
    for pr in A.get("predictions", []):
        L = f'prediction {pr.get("id")}'
        by = pr.get("by", "")
        if not by or by <= A.get("date", today): errs.append(f"{L}: 'by' must be a date after the analysis date")
        refs(f"{L} basis", pr.get("basis"))
        if pr.get("outcome") is not None:
            if pr["outcome"] not in ("hit", "miss"): errs.append(f"{L}: outcome must be hit, miss or null")
            if (pr.get("scored_on") or "") < by and pr["outcome"] == "miss": errs.append(f"{L}: scored a miss before its date")
            refs(f"{L} outcome", pr.get("outcome_claims"))
        elif by < today: warns.append(f"{L}: its date has passed: re-capture and score it")

    # prose tokens: {competitor/id}, {competitor/id:field}, {@/json/pointer}
    def prose_fields(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items(): yield from prose_fields(v, f"{path}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o): yield from prose_fields(v, f"{path}/{i}")
        elif isinstance(o, str): yield path, o
    for path, text in prose_fields({k: A.get(k) for k in ("summary", "answers", "titles", "opportunities", "predictions", "kits")}):
        for tok in re.findall(r"\{([^{}]+)\}", text):
            if tok.startswith("@"):
                try:
                    o = A
                    for part in [x for x in tok[1:].split("/") if x]: o = o[int(part)] if isinstance(o, list) else o[part]
                except (KeyError, IndexError, ValueError): errs.append(f"{path}: token {{{tok}}} points at nothing in analysis.json")
                continue
            ref, _, field = tok.partition(":")
            if ref not in claims: errs.append(f"{path}: token {{{tok}}}: claim {ref!r} not found")
            elif field and field != "quote" and field not in claims[ref]: errs.append(f"{path}: token {{{tok}}}: claim has no field {field!r}")
        if re.search(r"\d", re.sub(r"\{[^{}]+\}", "", text)) and (path.startswith("/titles/") or path.rsplit("/", 1)[-1] in ("situation", "complication", "question", "answer", "recommendation", "decision", "statement")) and not path.startswith("/kits/"):
            errs.append(f"{path}: a number typed into prose; cite it with a {{competitor/id:field}} token so it traces to evidence")

    n_ref = len(claims)
    print(f"analysis: {len(comps)} competitors, {len(kits)} KITs, {n_ref} claims available, "
          f'{len(A.get("opportunities", []))} opportunities, {len(A.get("predictions", []))} predictions')
    for w in warns: print("WARN", w)
    for e in errs: print("FAIL", e)
    if not errs: print("OK")
    return 1 if errs else 0

if __name__ == "__main__":
    a = sys.argv[1:]
    today = a[a.index("--today") + 1] if "--today" in a else None
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--today")]
    if len(pos) != 1: sys.exit(__doc__)
    sys.exit(main(pos[0], today))
