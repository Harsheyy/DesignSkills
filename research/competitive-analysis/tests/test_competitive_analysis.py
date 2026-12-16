#!/usr/bin/env python3
"""Fixture-based tests for the competitive-analysis verifiers. Stdlib only: python3 tests/test_competitive_analysis.py

fixtures/ holds a fake market: Acme Health (two dated captures), Beta Notes, the user's own OurChart
(baseline), a v1 capture from before the claims schema, and analysis.json tying them together.

1. The fixtures verify (no false rejects), and the v1 capture still verifies.
2. Targeted cases: each way a claim can be fabricated or overstated fails, with the reason in the message.
3. Mutation sweep: every quote in the fixtures is mutated (word swapped, word dropped, word inserted, number
   changed, two quotes spliced, pointed at another step). Every non-equivalent mutant must be caught:
   the catch rate is printed and must be 100%.
4. Monitor mode: the diff between Acme's two captures reports each planted change and nothing else.
"""
import copy, io, json, re, shutil, sys, tempfile, unittest, contextlib, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import verify_evidence as ve, verify_analysis as va, diff_captures as dc

FX = HERE / "fixtures"
ACME, ACME2 = FX / "acme/2026-12-01T0000Z", FX / "acme/2026-12-15T0000Z"

def run(fn, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = fn(*a, **k)
    return code, out.getvalue()

class Mutated:
    """A temp copy of a capture with capture.json edited by fn(capture_dict)."""
    def __init__(self, src, fn): self.src, self.fn = src, fn
    def __enter__(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp()); d = self.tmp / "cap"; shutil.copytree(self.src, d)
        C = json.loads((d / "capture.json").read_text()); self.fn(C)
        (d / "capture.json").write_text(json.dumps(C)); return d
    def __exit__(self, *a): shutil.rmtree(self.tmp)

def claim(C, cid): return next(c for c in C["claims"] if c["id"] == cid)

class Fixtures(unittest.TestCase):
    def test_all_fixture_captures_verify(self):
        for cap in sorted(FX.glob("*/*/capture.json")):
            code, out = run(ve.main, str(cap.parent))
            self.assertEqual(code, 0, f"{cap.parent}: {out}")

    def test_analysis_verifies(self):
        code, out = run(va.main, str(FX / "analysis.json"), "2026-12-16")
        self.assertEqual(code, 0, out)

class Fabrications(unittest.TestCase):
    def fails(self, fn, needle, src=ACME):
        with Mutated(src, fn) as d:
            code, out = run(ve.main, str(d))
        self.assertEqual(code, 1, f"expected failure containing {needle!r}, got:\n{out}")
        self.assertIn(needle.lower(), out.lower())

    def test_fabricated_quote(self):
        self.fails(lambda C: claim(C, "c11").update(evidence="Integrates with 400+ lab and billing systems."), "not found verbatim")
    def test_unproven_no_without_quote(self):
        self.fails(lambda C: (claim(C, "c3").update(status="no"), claim(C, "c3").pop("evidence")), 'a "no" needs an explicit statement')
    def test_no_with_quote_that_does_not_name_the_feature(self):
        self.fails(lambda C: claim(C, "c3").update(evidence="Contact sales for volume pricing."), "doesn't name")
    def test_unknown_when_feature_is_on_a_checked_page(self):
        self.fails(lambda C: claim(C, "c4").update(feature="SSO", aliases=[]), "appears on checked step")
    def test_false_absence(self):
        self.fails(lambda C: claim(C, "c9").update(terms=["SOC 2"], pages_checked=[2]), "does appear")
    def test_low_kappa_theme(self):
        self.fails(lambda C: claim(C, "c6").update(kappa=0.41), "kappa 0.41 < 0.6")
    def test_percentage_at_tiny_n(self):
        self.fails(lambda C: claim(C, "c6").update(claim="33% of reviews ask for offline charting"), "not a percentage")
    def test_percentage_that_does_not_match_counts(self):
        self.fails(lambda C: claim(C, "c6").update(k=40, n=120, anecdotal=False, claim="45% (95% CI 25-42%) ask for offline"), "k/n = 40/120")
    def test_percentage_without_interval(self):
        self.fails(lambda C: claim(C, "c6").update(k=40, n=120, anecdotal=False, claim="33% ask for offline"), "give the 95% interval")
    def test_percentage_from_stratified_sample(self):
        self.fails(lambda C: claim(C, "c6").update(k=40, n=120, anecdotal=False, sampling="stratified", claim="33% (95% CI 26-42%) ask for offline"), "stratified")
    def test_review_quote_passed_off_as_first_party(self):
        self.fails(lambda C: C["claims"].append({"id": "x1", "dimension": "features", "kind": "fact", "step": 4, "evidence": "I finish notes before the patient leaves",
                                                 "source_type": "first_party", "reliability": "B2"}), "keep first-party")
    def test_interpretation_without_basis(self):
        self.fails(lambda C: claim(C, "c10").update(basis=["c99"]), "basis 'c99'")
    def test_missing_reliability_grade(self):
        self.fails(lambda C: claim(C, "c11").pop("reliability"), "reliability missing")
    def test_bad_reliability_grade(self):
        self.fails(lambda C: claim(C, "c11").update(reliability="high"), "admiralty")
    def test_undated_changelog(self):
        self.fails(lambda C: claim(C, "c8").pop("date"), "needs date")
    def test_screenshot_cannot_back_a_feature(self):
        self.fails(lambda C: claim(C, "c7").update(evidence_type="screenshot", evidence="the security page shows a BAA badge"), "needs a quote")
    def test_edited_page_text(self):
        tmp = pathlib.Path(tempfile.mkdtemp()); d = tmp / "cap"; shutil.copytree(ACME, d)
        (d / "02-security.md").write_text((d / "02-security.md").read_text() + "\nHIPAA compliant on every plan.\n")
        code, out = run(ve.main, str(d)); shutil.rmtree(tmp)
        self.assertEqual(code, 1); self.assertIn("sha256 mismatch", out)

class Analysis(unittest.TestCase):
    def fails(self, fn, needle):
        A = json.loads((FX / "analysis.json").read_text()); fn(A)
        p = FX / "_mutated_analysis.json"; p.write_text(json.dumps(A))
        try: code, out = run(va.main, str(p), "2026-12-16")
        finally: p.unlink()
        self.assertEqual(code, 1, out); self.assertIn(needle.lower(), out.lower())

    def test_opportunity_missing_a_rivals_absence(self):
        self.fails(lambda A: A["opportunities"][0]["absence"].pop(), "no checked evidence that beta notes")
    def test_opportunity_absence_that_is_a_yes(self):
        self.fails(lambda A: A["opportunities"][0]["absence"][0].update(claims=["Acme Health/c7"]), "not evidence of absence")
    def test_opportunity_not_from_customers(self):
        self.fails(lambda A: A["opportunities"][0].update(complaint_claims=["Acme Health/c5"]), "not a review/internal theme")
    def test_unanswered_kit(self):
        self.fails(lambda A: A["answers"].pop(), "not answered")
    def test_weights(self):
        self.fails(lambda A: A["scorecard"]["criteria"][0].update(weight=0.9), "weights sum")
    def test_map_point_not_marked_judgment(self):
        self.fails(lambda A: A["positioning_map"]["points"][0].update(judgment=False), "judgment")
    def test_prediction_in_the_past(self):
        self.fails(lambda A: A["predictions"][0].update(by="2026-01-01"), "after the analysis date")
    def test_dangling_claim_reference(self):
        self.fails(lambda A: A["scorecard"]["scores"][0].update(claims=["Acme Health/c404"]), "not found")

def mutants(ev, other_quotes):
    w = ev.split()
    out = []
    if len(w) >= 3: out.append(("swap word", " ".join(w[:len(w) // 2] + ["excellent"] + w[len(w) // 2 + 1:])))
    if len(w) >= 4: out.append(("drop word", " ".join(w[:len(w) // 2] + w[len(w) // 2 + 1:])))
    out.append(("insert word", " ".join(w[:1] + ["fully"] + w[1:])))
    if re.search(r"\d", ev): out.append(("change number", re.sub(r"\d", lambda m: str((int(m.group()) + 1) % 10), ev, count=1)))
    for o in other_quotes[:1]:
        out.append(("splice quotes", " ".join(w[:max(2, len(w) // 2)] + o.split()[len(o.split()) // 2:])))
    return out

class MutationSweep(unittest.TestCase):
    def test_every_fabricated_quote_is_caught(self):
        caught = total = equivalent = 0; missed = []
        for cap in sorted(FX.glob("*/*/capture.json")):
            src = cap.parent
            C0, claims = ve.load(src)
            md = {s["n"]: ve.norm((src / s["markdown"]).read_text()) for s in C0["steps"] if s.get("markdown")}
            quotes = [(c, None) for c in claims if c.get("evidence") and c.get("evidence_type") != "screenshot" and c.get("step")]
            quotes += [(c, i) for c in claims for i, _ in enumerate(c.get("quotes") or [])]
            allq = [c.get("evidence") or "" for c, _ in quotes]
            for c, qi in quotes:
                ev = c["evidence"] if qi is None else c["quotes"][qi]["evidence"]
                step = c["step"] if qi is None else c["quotes"][qi]["step"]
                cases = mutants(ev, [q for q in allq if q != ev]) + [("other step", None)]
                for name, m in cases:
                    if name == "other step":
                        target = next((n for n in md if n != step), None)
                        if target is None or ve.norm(ev) in md[target]: continue
                    elif ve.norm(m) in md[step]: equivalent += 1; continue   # still true: not a fabrication
                    def edit(Cx, m=m, name=name, c=c, qi=qi, target=locals().get("target")):
                        key = "plans" if c.get("_legacy", "").startswith("plan") else "annotations" if c.get("_legacy") else "claims"
                        idx = int(c["_legacy"].split()[1]) if c.get("_legacy") else next(i for i, x in enumerate(Cx[key]) if x.get("id") == c["id"])
                        tgt = Cx[key][idx] if qi is None else Cx[key][idx]["quotes"][qi]
                        if name == "other step": tgt["step"] = target
                        else: tgt["evidence"] = m
                    with Mutated(src, edit) as d:
                        code, _ = run(ve.main, str(d))
                    total += 1
                    if code == 1: caught += 1
                    else: missed.append((src.name, c.get("id"), name, m))
        rate = 100 * caught / total if total else 0
        print(f"\nmutation sweep: {caught}/{total} fabricated quotes caught ({rate:.0f}%), {equivalent} equivalent mutants skipped", file=sys.stderr)
        self.assertEqual(missed, [], f"verifier missed: {missed}")

class Monitor(unittest.TestCase):
    def test_diff_reports_planted_changes(self):
        code, out = run(dc.main, str(ACME), str(ACME2), True)
        r = json.loads(out)
        self.assertEqual(code, 3)
        self.assertEqual([m["now"][0] for m in r["messaging"]], ["Your AI scribe for every visit"])
        self.assertEqual([(p["plan"], p["was"], p["now"]) for p in r["plans"]], [("Clinic", "$29", "$35")])
        self.assertEqual([(f["feature"], f["was"], f["now"]) for f in r["features"]], [("sso", "no", "yes")])
        self.assertEqual([e["date"] for e in r["new_entries"]], ["2026-12-10"])
        self.assertEqual(r["themes"], [])
    def test_same_capture_has_no_changes(self):
        code, out = run(dc.main, str(ACME), str(ACME))
        self.assertEqual(code, 0, out)

if __name__ == "__main__":
    unittest.main(verbosity=1)
