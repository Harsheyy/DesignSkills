#!/usr/bin/env python3
"""Render a verified competitive analysis as one self-contained HTML report for leadership.

Usage: render_report.py <analysis.json> <out.html> [--evidence popover|footnote|drawer] [--crops on|off]
  (crops come only from crops.json, written by locate_quotes.py on macOS)
                        [--length full|summary] [--no-charts]
Refuses to render unless verify_analysis.py passes. Deterministic: the same inputs give byte-identical HTML
(no render-time clock, sorted iteration, stable ids). No JavaScript; inline CSS and SVG only; prints to PDF.

Every number, quote and chart point in the output carries data-src="<source>" naming where its text comes from:
  claim:<competitor>/<id>:<field>     a field of a verified claim (price, status, evidence, k, n, kappa, date...)
  analysis:<json pointer>             a value written in analysis.json (scores, weights, levels, dates)
  capture:<competitor>:<field>        capture metadata (captured_at, method, currency)
  history:<capture dir>:<field>       a dated capture in a competitor's history
  calc:<what>:<args>                  arithmetic on the above (weighted totals, Wilson intervals, coverage)
scripts/verify_report.py re-resolves every data-src and fails on any mismatch, and on any digit in the
report's text that has no data-src.

Prose in analysis.json (summary, answers, titles, opportunities, predictions) cites with tokens instead of
typing numbers:  {Acme Health/c1}  a citation;  {Acme Health/c1:price}  the value plus its citation;
{@/predictions/0/by}  a value from analysis.json.

analysis.json additions read here (all optional except where verify_analysis requires them):
  "title": "the finding, as a sentence", "doc_title": "a short page name (browser tab, artifact title)", "sample": true (marks the whole report as sample data), "notice": "Confidential - internal",
  "author": "...", "scoped": false (a profile-only report with no KITs),
  "summary": {"situation", "complication", "question", "answer", "recommendation", "decision"},
  "titles": {"profiles", "features", "pricing", "scorecard", "canvas", "kano", "map", "history", "themes",
             "opportunities", "predictions"}   action titles: each a sentence stating the takeaway,
  competitors[].history: [capture dirs, oldest first]  for the headline timeline.
Confidence words follow ICD 203, from the weakest Admiralty credibility digit among an answer's claims
(interpretations count through their basis), matching Admiralty's own wording: 1 confirmed -> very likely,
2 probably true -> likely, 3 possibly true -> roughly even chance, 4 doubtful -> unlikely, 5 improbable -> very
unlikely, 6 -> cannot be judged. An answer resting on an anecdotal review theme is capped at roughly even chance.
"""
import base64, html, json, math, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verify_evidence import load, norm, wilson

HERE = pathlib.Path(__file__).resolve().parent
ICD = {1: "very likely", 2: "likely", 3: "roughly even chance", 4: "unlikely", 5: "very unlikely", 6: "cannot be judged"}
STATUS = ["yes", "partial", "no", "unknown"]

def esc(s): return html.escape(str(s), quote=True)

def pointer(obj, p):
    for part in [x for x in p.split("/") if x != ""]:
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj

def fmt(v):
    if isinstance(v, float): return f"{v:.2f}".rstrip("0").rstrip(".") if v != int(v) else str(int(v))
    if isinstance(v, bool): return "yes" if v else "no"
    if isinstance(v, list): return " / ".join(str(x) for x in v)
    return str(v)

class Data:
    """Everything the report may show, loaded from verified files only. verify_report.py resolves through this too."""
    def __init__(self, analysis_path):
        self.path = pathlib.Path(analysis_path); self.root = self.path.parent
        self.A = json.loads(self.path.read_text(encoding="utf-8"))
        self.comps, self.claims, self.caps = [], {}, {}
        for c in self.A.get("competitors", []):
            self.comps.append(c)
            if c.get("capture"):
                C, cl = load(self.root / c["capture"])
                self.caps[c["name"]] = (C, self.root / c["capture"])
                for x in cl: self.claims[f'{c["name"]}/{x.get("id")}'] = x
            for h in c.get("history", []):
                if (self.root / h / "capture.json").exists():
                    C, cl = load(self.root / h)
                    self.caps[h] = (C, self.root / h)
                    for x in cl: self.claims[f'{h}#{x.get("id")}'] = x

    def resolve(self, src):
        kind, _, rest = src.partition(":")
        if kind == "claim":
            ref, _, field = rest.rpartition(":")
            c = self.claims[ref]
            return fmt(c["quotes"][0]["evidence"]) if field == "quote" else fmt(c[field])
        if kind == "analysis": return fmt(pointer(self.A, rest))
        if kind == "cap":  # cap:<competitor>:/json/pointer/into/capture.json, e.g. a stopped step's url or reason
            comp, _, ptr = rest.partition(":/")
            return fmt(pointer(self.caps[comp][0], "/" + ptr))
        if kind in ("capture", "history"):
            key, _, field = rest.rpartition(":")
            C = self.caps[key][0]
            v = C.get(field)
            if field == "captured_at": v = (v or "")[:10]
            if field == "steps": v = len(C.get("steps", []))
            return fmt(v)
        if kind == "calc":
            what, _, args = rest.partition(":")
            if what == "weighted":
                sc = self.A["scorecard"]; w = {c["name"]: c["weight"] for c in sc["criteria"]}
                tot = sum(w.get(s["criterion"], 0) * s["score"] for s in sc["scores"] if s["competitor"] == args)
                return f"{tot:.1f}"
            if what in ("ci_lo", "ci_hi"):
                c = self.claims[args]; lo, hi = wilson(c["k"], c["n"])
                return f"{round(lo if what == 'ci_lo' else hi)}"
            if what == "snapshots": return str(len(self.comps_by(args).get("history", [])))
            if what == "count":
                return str(sum(1 for r, c in self.claims.items() if "#" not in r and c.get("dimension") == args))
        raise KeyError(src)

    def comps_by(self, name): return next(c for c in self.comps if c["name"] == name)

    def weakest(self, refs, seen=None):
        """Weakest Admiralty credibility digit among refs; interpretations count through their basis."""
        seen = seen or set(); digits = []
        for r in refs:
            if r in seen or r not in self.claims: continue
            seen.add(r); c = self.claims[r]
            if c.get("kind") == "interpretation" or c.get("interpretation") is True:
                comp = r.split("/")[0]
                d = self.weakest([f"{comp}/{b}" for b in c.get("basis", [])], seen)
                if d: digits.append(d)
            elif re.fullmatch(r"[A-F][1-6]", str(c.get("reliability", ""))):
                digits.append(max(int(c["reliability"][1]), 3 if c.get("anecdotal") else 0))
        return max(digits) if digits else None

class Report:
    def __init__(self, D, evidence="popover", crops="on", length="full", charts=True):
        self.D, self.mode, self.crops, self.length, self.charts = D, evidence, crops == "on", length, charts
        self.ev, self.ev_ix, self.pops = [], {}, []

    # ---- evidence and values -------------------------------------------------------------------
    def cite(self, refs):
        out = []
        for r in refs:
            if r not in self.ev_ix: self.ev.append(r); self.ev_ix[r] = len(self.ev)
            i = self.ev_ix[r]
            if self.mode == "popover":
                out.append(f'<button class="evb n" popovertarget="pv{i}" data-claim="{esc(r)}" aria-label="Evidence {i}">{i}</button>')
            else:
                out.append(f'<a class="evl n" href="#ev{i}" data-claim="{esc(r)}" aria-label="Evidence {i}">{i}</a>')
        return f'<sup class="cites">{"".join(out)}</sup>' if out else ""

    @staticmethod
    def gap_ptrs(C):
        """JSON pointers to every not_captured entry, on the capture itself and on its steps."""
        return [f"/not_captured/{j}" for j in range(len(C.get("not_captured", [])))] + \
               [f"/steps/{i}/not_captured/{j}" for i, st in enumerate(C.get("steps", [])) for j in range(len(st.get("not_captured", [])))]

    def val(self, src, cls="v"):
        return f'<span class="{cls}" data-src="{esc(src)}">{esc(self.D.resolve(src))}</span>'

    def prose(self, text, skip=()):
        out, pos, pending = [], 0, []
        for m in re.finditer(r"\{([^{}]+)\}", text or ""):
            out.append(esc(text[pos:m.start()])); tok = m.group(1); pos = m.end()
            if tok.startswith("@"): out.append(self.val("analysis:" + tok[1:])); continue
            ref, _, field = tok.partition(":") if tok.count(":") == 1 else (tok, "", "")
            if field in ("evidence", "quote"):
                out.append(f'<q class="q" data-src="claim:{esc(ref)}:{field}">{esc(self.D.resolve(f"claim:{ref}:{field}"))}</q>')
                if ref not in skip and ref not in pending: pending.append(ref)
            elif field:
                out.append(self.val(f"claim:{ref}:{field}"))
                if ref not in skip and ref not in pending: pending.append(ref)
            else:
                out.append(self.cite([ref])); skip = tuple(skip) + (ref,)
        tail, end = esc((text or "")[pos:]), self.cite([r for r in pending if r not in skip])
        if out and tail.strip() and len(tail.strip()) <= 2:  # keep a citation and the closing punctuation on one line
            return "".join(out[:-1]) + f'<span class="nw">{out[-1]}{tail}{end}</span>'
        return "".join(out) + tail + end

    def quote(self, ref, field="evidence"):
        return f'<q class="q" data-src="claim:{esc(ref)}:{field}">{esc(self.D.resolve(f"claim:{ref}:{field}"))}</q>{self.cite([ref])}'

    def confidence(self, refs):
        d = self.D.weakest(refs)
        word = ICD.get(d, "cannot be judged")
        fp = all(self.D.claims[r].get("source_type") == "first_party" for r in refs if r in self.D.claims and self.D.claims[r].get("kind") != "interpretation")
        return word, fp

    def title(self, key, fallback):
        t = self.D.A.get("titles", {}).get(key)
        return self.prose(t) if t else esc(fallback)

    # ---- sections ----------------------------------------------------------------------------------
    def header(self):
        A, s = self.D.A, self.D.A.get("summary", {})
        notes = []
        if A.get("sample"): notes.append('<p class="notice">Sample data: a fictional market, rendered to show the format.</p>')
        if A.get("notice"): notes.append(f'<p class="notice">{esc(A["notice"])}</p>')
        if A.get("scoped") is False: notes.append('<p class="notice">Not scoped: no decision questions were set, so this is a competitor profile, not a recommendation.</p>')
        meta = f'Competitive analysis · {self.val("analysis:/date")} · depth: {esc(A.get("depth", ""))}' + (f' · {esc(A["author"])}' if A.get("author") else "")
        kits = []
        answers = {a["kit"]: a for a in A.get("answers", [])}
        for k in A.get("kits", []):
            a = answers.get(k["id"], {})
            word, fp = self.confidence(a.get("claims", []))
            kits.append(f'<li><p class="kq">{esc(k["question"])}</p><p class="ka">{self.prose(a.get("answer", "Not answered."), skip=a.get("claims", []))}{self.cite([r for r in a.get("claims", []) if "{" + r + "}" not in a.get("answer", "")])}</p>'
                        f'<p class="kc"><span class="conf c-{esc(word.split()[0])}">{esc(word.capitalize())}</span>'
                        + (' <span class="chip">first-party evidence only</span>' if fp else "")
                        + f' <span class="kd">Decides: {self.prose(k.get("decision", ""))}</span></p></li>')
        scqa = "".join(f'<p><b>{lbl}.</b> {self.prose(s[key])}</p>' for key, lbl in
                       (("situation", "Situation"), ("complication", "Complication"), ("question", "Question")) if s.get(key))
        rec = s.get("recommendation") or s.get("answer") or ""
        pic = self.canvas_svg(compact=True) if (self.charts and A.get("canvas")) else ""
        return f'''<header class="band top">{"".join(notes)}<p class="meta">{meta}</p>
<h1>{esc(A.get("title", "Competitive analysis"))}</h1>
<div class="lead"><div class="readout">{f'<p class="label">{"Finding" if A.get("scoped") is False else "Recommendation"}</p><p class="rec">{self.prose(rec)}</p>' if rec else ""}
{f'<div class="decision"><p class="label">Decision requested</p><p>{self.prose(s["decision"])}</p></div>' if s.get("decision") else ""}
{f'<div class="scqa">{scqa}</div>' if scqa else ""}</div>
<div class="strips">{f'<ol class="kits">{"".join(kits)}</ol>' if kits else ""}{f'<figure class="pic">{pic}<figcaption>Strategy canvas: where each product invests, <span class="n">0 to 5</span>. Lines that overlap show where everyone competes on the same thing.</figcaption></figure>' if pic else ""}</div></div></header>'''

    def nav(self, secs):
        return '<nav class="scroll secnav" aria-label="Sections">' + "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t in secs) + "</nav>"

    def section(self, sid, title, body, note=""):
        return f'<section class="band" id="{sid}"><h2>{title}</h2>{f"<p class=sub>{note}</p>" if note else ""}{body}</section>'

    def profiles(self):
        cards = []
        for c in sorted(self.D.comps, key=lambda c: (c.get("tier") != "baseline", ["baseline", "direct", "indirect", "substitute"].index(c.get("tier", "substitute")))):
            n = c["name"]
            if n not in self.D.caps:
                cards.append(f'<article class="card"><h3>{esc(n)}</h3><p class="tier">{esc(c.get("tier"))}</p><p class="muted">No capture: a substitute for the job, listed so the comparison isn\'t only between products.</p></article>'); continue
            C, _ = self.D.caps[n]
            cl = [(r, x) for r, x in self.D.claims.items() if r.startswith(n + "/")]
            rows = []
            hl = [r for r, x in cl if x.get("kind") == "headline" and x.get("evidence_type") != "screenshot"]
            if hl: rows.append(f'<dt>Says</dt><dd>{self.quote(hl[0])}</dd>')
            plans = [(r, x) for r, x in cl if x.get("kind") == "plan"]
            if plans: rows.append("<dt>Prices</dt><dd>" + "; ".join(f'{esc(x.get("name"))} {self.val(f"claim:{r}:price")}{self.cite([r])}' for r, x in plans) + "</dd>")
            trust = [(r, x) for r, x in cl if x.get("kind") == "feature" and x.get("dimension") == "trust"]
            if trust: rows.append("<dt>Trust</dt><dd>" + "; ".join(f'{self.val(f"claim:{r}:feature", "t")}: {self.val(f"claim:{r}:status")}' + (f' ({self.val(f"claim:{r}:tier")})' if x.get("tier") else "") + self.cite([r]) for r, x in trust) + "</dd>")
            th = [(r, x) for r, x in cl if x.get("kind") == "theme"]
            if th: rows.append("<dt>Customers say</dt><dd>" + "; ".join(f'{esc(x["theme"].replace("_", " "))}: {self.val(f"claim:{r}:k")} of {self.val(f"claim:{r}:n")}{self.cite([r])}' for r, x in th) + "</dd>")
            ch = sorted([(r, x) for r, x in cl if x.get("kind") == "changelog"], key=lambda t: t[1].get("date", ""), reverse=True)
            if ch: rows.append(f'<dt>Latest release</dt><dd>{self.val(f"claim:{ch[0][0]}:date")}: {self.quote(ch[0][0])}</dd>')
            gaps = [f'{self.val(f"cap:{n}:{p}/state", "t")}: {self.val(f"cap:{n}:{p}/reason", "t")}' for p in self.gap_ptrs(C)] + \
                   [f'{self.val(f"cap:{n}:/steps/{i}/url", "t")}: stopped, {self.val(f"cap:{n}:/steps/{i}/stopped", "t")}' for i, s in enumerate(C.get("steps", [])) if s.get("stopped")]
            if gaps: rows.append(f'<dt>Not captured</dt><dd>{"; ".join(gaps)}</dd>')
            cards.append(f'<article class="card{" base" if c.get("tier") == "baseline" else ""}"><h3>{esc(n)}</h3><p class="tier">{esc(c.get("tier"))} · captured {self.val(f"capture:{n}:captured_at")}</p><dl>{"".join(rows)}</dl></article>')
        return f'<div class="cards">{"".join(cards)}</div>'

    def ordered(self):
        tier = {"baseline": 0, "direct": 1, "indirect": 2}
        return [c["name"] for c in sorted(self.D.comps, key=lambda c: tier.get(c.get("tier"), 3)) if c["name"] in self.D.caps]

    def features(self):
        comps = self.ordered()
        feats = {}
        for r, x in self.D.claims.items():
            if "#" in r or x.get("kind") != "feature": continue
            feats.setdefault(x["feature"].lower(), {"name": x["feature"], "ref": r})[r.split("/")[0]] = r
        if not feats: return ""
        head = "".join(f"<th scope=col>{esc(c)}</th>" for c in comps)
        body = []
        for k in sorted(feats):
            cells = []
            for c in comps:
                r = feats[k].get(c)
                if not r: cells.append('<td class="st-none">not assessed</td>'); continue
                x = self.D.claims[r]
                cells.append(f'<td class="st-{esc(x["status"])}">{self.val(f"claim:{r}:status", "stv")}'
                             + (f'<span class="tiern">{self.val(f"claim:{r}:tier")}</span>' if x.get("tier") else "") + self.cite([r]) + "</td>")
            body.append(f'<tr><th scope=row>{self.val(f'claim:{feats[k]["ref"]}:feature', "t")}</th>{"".join(cells)}</tr>')
        key = '<p class="legend"><span class="sw st-yes">yes</span><span class="sw st-partial">partial</span><span class="sw st-no">no: stated</span><span class="sw st-unknown">unknown: not found on the pages checked</span></p>'
        return f'{key}<div class="scroll"><table class="heat"><thead><tr><th scope=col><span class="vh">Feature</span></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'

    def pricing(self):
        rows = []
        for c in self.ordered():
            for r, x in self.D.claims.items():
                if r.startswith(c + "/") and x.get("kind") == "plan":
                    rows.append(f'<tr><td>{esc(c)}</td><td>{esc(x.get("name"))}</td><td class="num">{self.val(f"claim:{r}:price")}{self.cite([r])}</td><td>{self.val(f"claim:{r}:period")}</td></tr>')
        return f'<div class="scroll"><table class="stack"><thead><tr><th>Product</th><th>Plan</th><th>Price</th><th>Period</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>' if rows else ""

    def scorecard(self):
        sc = self.D.A.get("scorecard")
        if not sc: return ""
        comps = [c for c in self.ordered() if any(s["competitor"] == c for s in sc["scores"])]
        rows = []
        for ci, cr in enumerate(sc["criteria"]):
            cells = []
            for c in comps:
                si = next((i for i, s in enumerate(sc["scores"]) if s["competitor"] == c and s["criterion"] == cr["name"]), None)
                if si is None: cells.append('<td class="muted">not scored</td>'); continue
                s = sc["scores"][si]
                cells.append(f'<td class="num"><span class="bar" style="--w:{s["score"] * 20}%"></span>{self.val(f"analysis:/scorecard/scores/{si}/score")}{self.cite(s["claims"])}</td>')
            rows.append(f'<tr><th scope=row>{esc(cr["name"])} <span class="muted">weight {self.val(f"analysis:/scorecard/criteria/{ci}/weight")}</span></th>{"".join(cells)}</tr>')
        tot = "".join(f'<td class="num total">{self.val(f"calc:weighted:{c}")}</td>' for c in comps)
        return (f'<div class="scroll"><table class="score"><thead><tr><th>Criterion</th>{"".join(f"<th scope=col>{esc(c)}</th>" for c in comps)}</tr></thead>'
                f'<tbody>{"".join(rows)}<tr class="tot"><th scope=row>Weighted score, out of <span class="n">5</span></th>{tot}</tr></tbody></table></div>'
                '<p class="sub">Scores are <span class="n">0 to 5</span> against a rubric written before scoring. Criteria and weights were set by the decision owner.</p>')

    def canvas_svg(self, compact=False):
        cv = self.D.A.get("canvas")
        if not cv or not cv.get("levels"): return ""
        F = cv["factors"]; comps = [c for c in self.ordered() if any(l["competitor"] == c for l in cv["levels"])]
        W, H, L, T, B = 640, 260, 40, 20, 46
        x = lambda i: L + (W - L - 20) * (i + 0.5) / len(F); y = lambda v: T + (H - T - B) * (1 - v / 5)
        g = [f'<line x1="{L}" x2="{W - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/><text x="{L - 8}" y="{y(v) + 4:.1f}" class="tick n" text-anchor="end">{v}</text>' for v in range(0, 6)]
        g += [f'<text x="{x(i):.1f}" y="{H - B + 20}" class="axl" text-anchor="middle">{esc(f)}</text>' for i, f in enumerate(F)]
        for ci, c in enumerate(comps):
            pts = [(i, li, l) for li, l in enumerate(cv["levels"]) if l["competitor"] == c for i, f in enumerate(F) if l["factor"] == f]
            pts.sort()
            cls = "s0" if self.D.comps_by(c).get("tier") == "baseline" else f"s{min(ci, 3)}"
            if len(pts) > 1: g.append(f'<polyline class="ln {cls}" points="{" ".join(f"{x(i):.1f},{y(l["level"]):.1f}" for i, _, l in pts)}"/>')
            for i, li, l in pts:
                g.append(f'<circle class="dot {cls}" cx="{x(i):.1f}" cy="{y(l["level"]):.1f}" r="5" data-src="analysis:/canvas/levels/{li}/level" data-value="{l["level"]}"><title>{esc(c)}, {esc(l["factor"])}</title></circle>')
        leg = "".join(f'<span class="lg"><i class="{"s0" if self.D.comps_by(c).get("tier") == "baseline" else f"s{min(ci, 3)}"}"></i>{esc(c)}</span>' for ci, c in enumerate(comps))
        missing = any(not any(l["competitor"] == c and l["factor"] == f for l in cv["levels"]) for c in comps for f in F)
        note = '<p class="small muted">A line that stops means that factor wasn’t assessed for that product.</p>' if missing and not compact else ""
        return f'<div class="legend">{leg}</div><svg viewBox="0 0 {W} {H}" role="img" aria-label="Strategy canvas">{"".join(g)}</svg>{note}'

    def canvas(self):
        cv = self.D.A.get("canvas")
        if not cv: return ""
        tbl = []
        for li, l in enumerate(cv["levels"]):
            tbl.append(f'<tr><td>{esc(l["competitor"])}</td><td>{esc(l["factor"])}</td><td class="num">{self.val(f"analysis:/canvas/levels/{li}/level")}{self.cite(l["claims"])}</td></tr>')
        errc = cv.get("errc", {})
        grid = "".join(f'<div class="errc-{k}"><h3>{k.capitalize()}</h3><ul>{"".join(f"<li>{esc(i)}</li>" for i in errc.get(k, [])) or "<li class=muted>nothing</li>"}</ul></div>' for k in ("eliminate", "reduce", "raise", "create"))
        chart = self.canvas_svg() if (self.charts and self.length == "full") else ""
        return f'{chart}<details class="tv"><summary>Canvas as a table</summary><div class="scroll"><table><thead><tr><th>Product</th><th>Factor</th><th>Level</th></tr></thead><tbody>{"".join(tbl)}</tbody></table></div></details><div class="errc">{grid}</div>'

    def kano(self):
        k = self.D.A.get("kano")
        if not k: return ""
        return '<div class="scroll"><table class="stack"><thead><tr><th>Factor</th><th>Kano category</th><th>Meaning</th></tr></thead><tbody>' + "".join(
            f'<tr><td>{esc(x["factor"])}</td><td><b>{esc(x["category"])}</b>{self.cite(x["claims"])}</td><td>{esc({"must-be": "Expected: missing it costs customers, having it wins none", "performance": "More is better, less is worse", "attractive": "Delights when present, not missed when absent", "indifferent": "Customers don’t mention it", "reverse": "Some customers actively dislike it"}.get(x["category"], ""))}</td></tr>'
            for x in k) + "</tbody></table></div>"

    def posmap(self):
        pm = self.D.A.get("positioning_map")
        if not pm or not self.charts: return ""
        W, H, P = 560, 360, 44
        g = [f'<rect x="{P}" y="12" width="{W - P - 12}" height="{H - P - 12}" class="frame"/>',
             f'<line x1="{(P + W - 12) / 2}" x2="{(P + W - 12) / 2}" y1="12" y2="{H - P}" class="grid"/><line x1="{P}" x2="{W - 12}" y1="{(H - P + 12) / 2}" y2="{(H - P + 12) / 2}" class="grid"/>',
             f'<text x="{(P + W) / 2}" y="{H - 12}" class="axl" text-anchor="middle">{esc(pm["x"])}</text>',
             f'<text x="14" y="{(H - P) / 2}" class="axl" text-anchor="middle" transform="rotate(-90 14 {(H - P) / 2})">{esc(pm["y"])}</text>',
             f'<text x="{W - 20}" y="34" class="wm" text-anchor="end">Judgment, not measurement</text>']
        for i, p in enumerate(pm["points"]):
            cx = P + (W - P - 12) * p["x"]; cy = 12 + (H - P - 12) * (1 - p["y"])
            cls = "s0" if self.D.comps_by(p["competitor"]).get("tier") == "baseline" else f"s{min(i + 1, 3)}"
            g.append(f'<circle class="dot {cls}" cx="{cx:.1f}" cy="{cy:.1f}" r="7" data-src="analysis:/positioning_map/points/{i}/x" data-value="{p["x"]}"><title>{esc(p["competitor"])}</title></circle>'
                     f'<text x="{cx + 11:.1f}" y="{cy + 4:.1f}" class="dl">{esc(p["competitor"])}</text>')
        cites = "".join(f'<li>{esc(p["competitor"])}: placed from {self.cite(p["claims"])}</li>' for p in pm["points"])
        return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Positioning map">{"".join(g)}</svg><ul class="muted small">{cites}</ul>'

    def history(self):
        rows = []
        for c in self.ordered():
            hs = self.D.comps_by(c).get("history", [])
            if not hs: continue
            items = []
            for h in hs:
                hl = [f"{h}#{x.get('id')}" for x in load(self.D.root / h)[1] if x.get("kind") == "headline" and x.get("evidence_type") != "screenshot"]
                q = f'<q class="q" data-src="claim:{esc(hl[0])}:evidence">{esc(self.D.resolve(f"claim:{hl[0]}:evidence"))}</q>' if hl else '<span class="muted">no headline captured</span>'
                items.append(f'<li><span class="when">{self.val(f"history:{h}:captured_at")}</span>{q}</li>')
            rows.append(f'<div class="tl"><h3>{esc(c)} <span class="muted">· {self.val(f"calc:snapshots:{c}")} dated captures</span></h3><ol>{"".join(items)}</ol></div>')
        return "".join(rows)

    def themes(self):
        rows = []
        for r, x in sorted(self.D.claims.items()):
            if "#" in r or x.get("kind") != "theme": continue
            lo, hi = wilson(x["k"], x["n"]); share = 100 * x["k"] / x["n"]
            weighted = x.get("sampling") != "stratified"
            band = (f'<span class="ci" style="--l:{lo:.1f}%;--r:{100 - hi:.1f}%"></span><span class="pt" style="--x:{share:.1f}%"></span>' if weighted else "")
            rows.append(f'<li><p><b>{esc(x["theme"].replace("_", " "))}</b> · {esc(r.split("/")[0])}: {self.val(f"claim:{r}:k")} of {self.val(f"claim:{r}:n")} reviews'
                        + (f', <span class="n">95%</span> interval {self.val(f"calc:ci_lo:{r}")} to {self.val(f"calc:ci_hi:{r}")} percent' if weighted and not x.get("anecdotal") else "")
                        + f' · coder agreement κ {self.val(f"claim:{r}:kappa")}' + (' · <span class="chip">anecdotal</span>' if x.get("anecdotal") else "")
                        + (' · <span class="chip">stratified sample: counts, not prevalence</span>' if not weighted else "") + "</p>"
                        + (f'<div class="track">{band}</div>' if band and not x.get("anecdotal") else "")
                        + f'<p class="small">{self.quote(r, "quote")}</p></li>')
        return f'<ul class="themes">{"".join(rows)}</ul>' if rows else ""

    def opportunities(self):
        out = []
        for oi, o in enumerate(self.D.A.get("opportunities", [])):
            comp = "".join(f'<li>{self.quote(r, "quote")}<span class="muted small"> ({self.val(f"claim:{r}:k")} of {self.val(f"claim:{r}:n")})</span></li>' for r in o["complaint_claims"])
            ab = "".join(f'<li><b>{esc(a["competitor"])}</b>: ' + "; ".join(self.absence(r) for r in a["claims"]) + "</li>" for a in o["absence"])
            out.append(f'<article class="opp"><h3>{self.prose(o["statement"])}</h3><div class="two"><div><p class="label">Customers say</p><ul>{comp}</ul></div><div><p class="label">No rival answers it</p><ul>{ab}</ul></div></div></article>')
        return "".join(out)

    def absence(self, r):
        x = self.D.claims[r]
        if x.get("kind") == "absence":
            return f'never says “{self.val(f"claim:{r}:terms", "t")}” on the pages checked{self.cite([r])}'
        if x.get("status") == "unknown":
            return f'{self.val(f"claim:{r}:feature", "t")}: {self.val(f"claim:{r}:status")}, not found on the pages checked{self.cite([r])}'
        return f'{self.val(f"claim:{r}:feature", "t")}: {self.val(f"claim:{r}:status")} {self.quote(r)}'

    def predictions(self):
        P = self.D.A.get("predictions", [])
        if not P: return ""
        rows = "".join(f'<tr><td>{self.prose(p["statement"])}{self.cite(p.get("basis", []))}</td><td>{self.val(f"analysis:/predictions/{i}/by")}</td><td>{esc(p.get("outcome") or "open")}</td></tr>' for i, p in enumerate(P))
        return f'<div class="scroll"><table class="stack"><thead><tr><th>We expect</th><th>By</th><th>Outcome</th></tr></thead><tbody>{rows}</tbody></table></div><p class="sub">Scored at the next monitoring run. The hit rate is how this analysis earns trust.</p>'

    def methods(self):
        rows = []
        for c in self.ordered():
            C, _ = self.D.caps[c]
            rows.append(f'<tr><td>{esc(c)}</td><td>{self.val(f"capture:{c}:captured_at")}</td><td>{self.val(f"capture:{c}:method")}</td><td class="num">{self.val(f"capture:{c}:steps")}</td></tr>')
        gaps = []
        for c in self.ordered():
            C, _ = self.D.caps[c]
            for p in self.gap_ptrs(C): gaps.append(f'<li>{esc(c)}: {self.val(f"cap:{c}:{p}/state", "t")}. {self.val(f"cap:{c}:{p}/reason", "t")}</li>')
            for i, s in enumerate(C.get("steps", [])):
                if s.get("stopped"): gaps.append(f'<li>{esc(c)}: stopped at {self.val(f"cap:{c}:/steps/{i}/url", "t")}: {self.val(f"cap:{c}:/steps/{i}/stopped", "t")}</li>')
        subs = [c["name"] for c in self.D.comps if c.get("tier") == "substitute"]
        if subs: gaps.append(f'<li>Substitutes with no capture: {esc(", ".join(subs))}.</li>')
        interp = [r for r, x in self.D.claims.items() if "#" not in r and (x.get("kind") == "interpretation" or x.get("interpretation") is True)]
        shots = [r for r, x in self.D.claims.items() if "#" not in r and x.get("evidence_type") == "screenshot"]
        return (f'<div class="scroll"><table class="stack"><thead><tr><th>Product</th><th>Captured</th><th>Method</th><th>Pages</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                '<h3>How confident each answer is</h3><p>Every claim carries an Admiralty grade: how reliable its source is (A to F) and how credible the information is (<span class="n">1 to 6</span>). An answer is only as strong as its weakest claim, and the words follow the US intelligence community’s standard (<span class="n">ICD 203</span>): very likely (confirmed by independent sources), likely (probably true), roughly even chance (possibly true, or resting on anecdotal reviews), unlikely. “First-party evidence only” marks answers that rest only on what a company says about itself.</p>'
                '<h3>How claims were checked</h3><p>Pages were saved byte for byte with a date and a hash. A script checked every quote against the saved page and refused any “no” without a quote naming the feature. It also refused review themes where two independent coders disagreed, and percentages too uncertain to state. This report is generated from those checked files, and a second script confirms each number and quote in it matches its source.</p>'
                + (f'<h3>What we could not capture</h3><ul>{"".join(gaps)}</ul>' if gaps else "")
                + (f'<h3>Judgment, labelled</h3><ul>{"".join(f"<li>{self.prose(self.D.claims[r].get('claim', ''))}{self.cite([r])}</li>" for r in interp)}</ul>' if interp else "")
                + (f'<p class="small muted">Visual-only evidence (described from screenshots, not checked by script): {self.cite(shots)}</p>' if shots else ""))

    def crop(self, r):
        if not self.crops: return ""
        x = self.D.claims[r]; comp = r.split("/")[0]
        if comp not in self.D.caps or not x.get("step") or x.get("evidence_type") == "screenshot": return ""
        C, d = self.D.caps[comp]
        st = next((s for s in C.get("steps", []) if s["n"] == x["step"]), None)
        if not st or not st.get("screenshot") or not st.get("markdown") or not (d / st["screenshot"]).exists(): return ""
        crops = json.loads((d / "crops.json").read_text()) if (d / "crops.json").exists() else {}
        return crop_image(d / st["markdown"], d / st["screenshot"], x.get("evidence", ""), crops.get(x.get("id")))

    def evidence(self):
        items, pops = [], []
        for i, r in enumerate(self.ev, 1):
            x = self.D.claims.get(r, {}); comp = r.split("/")[0]
            if x.get("kind") == "interpretation": body = f'<p>Judgment: {esc(x.get("claim", ""))}</p><p class="small">Rests on {self.cite([f"{comp}/{b}" for b in x.get("basis", [])])}</p>'
            elif x.get("kind") == "absence": body = f'<p>Searched for “{self.val(f"claim:{r}:terms", "t")}”: not found on the pages checked.</p>'
            elif x.get("kind") == "feature" and x.get("status") == "unknown": body = f'<p>{self.val(f"claim:{r}:feature", "t")}: not found on the pages checked.</p>'
            elif x.get("kind") == "theme": body = f'<p><q class="q" data-src="claim:{esc(r)}:quote">{esc(self.D.resolve(f"claim:{r}:quote"))}</q></p><p class="small">{esc(", ".join(x.get("sources", [])))} · {self.val(f"claim:{r}:date_range")}</p>'
            elif x.get("evidence_type") == "screenshot": body = f'<p>From a screenshot: {esc(x.get("evidence", ""))}</p>'
            else: body = f'<p><q class="q" data-src="claim:{esc(r)}:evidence">{esc(x.get("evidence", ""))}</q></p>'
            meta = (f'<p class="small muted">{esc(comp)} · {esc(x.get("source_type", "").replace("_", "-"))} · grade {self.val(f"claim:{r}:reliability") if x.get("reliability") else "n/a"}'
                    + (f' · captured {self.val(f"capture:{comp}:captured_at")}' if comp in self.D.caps else "") + "</p>")
            img = self.crop(r)
            entry = f'{body}{img}{meta}'
            if self.mode == "popover": pops.append(f'<div popover id="pv{i}" class="pop"><p class="label">Evidence <span class="n">{i}</span></p>{entry}</div>')
            items.append(f'<li id="ev{i}" data-claim="{esc(r)}">{body}{meta if self.mode == "popover" else img + meta}</li>')
        if self.mode == "popover":  # crops live in the popovers only; the printed appendix is text, so images aren't embedded twice
            return "".join(pops) + f'<aside class="band printonly" id="evidence" aria-label="Evidence"><h2>Evidence</h2><ol class="ev">{"".join(items)}</ol></aside>'
        cls = "drawer" if self.mode == "drawer" else ""
        return f'<aside class="band {cls}" id="evidence" aria-label="Evidence"><h2>Evidence</h2><p class="sub">Each number in the report links here: the exact words captured, where they came from, and how reliable the source is.</p><ol class="ev">{"".join(items)}</ol></aside>'

    def render(self):
        A = self.D.A
        secs, body = [], []
        def add(sid, key, fallback, html_, note=""):
            if html_: secs.append((sid, fallback)); body.append(self.section(sid, self.title(key, fallback), html_, note))
        top = self.header()
        if self.length == "full":
            add("profiles", "profiles", "Competitors", self.profiles())
            add("opportunities", "opportunities", "Opportunities", self.opportunities(), "Each one starts from something customers say, and shows checked evidence that no rival answers it.")
            add("features", "features", "Features", self.features())
            add("pricing", "pricing", "Pricing", self.pricing())
            add("scorecard", "scorecard", "Scorecard", self.scorecard())
            add("canvas", "canvas", "Strategy canvas", self.canvas())
            add("kano", "kano", "Table stakes and differentiators", self.kano())
            add("map", "map", "Positioning", self.posmap())
            add("history", "history", "How the messaging moved", self.history())
            add("themes", "themes", "What customers say", self.themes())
            add("predictions", "predictions", "Predictions", self.predictions())
            add("methods", "methods", "Methods and gaps", self.methods())
        ev = self.evidence()
        t = esc(A.get("doc_title") or "Competitive analysis")
        return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{t}</title>'
                f'<meta name="claude:search" content="A competitive analysis report for leadership: a recommendation and decision up front, answers to each scoping question with confidence levels, then competitor profiles, feature heatmap, scorecard, strategy canvas, opportunities and predictions, with every number linked to its captured evidence. Steel, black and white with a red accent.">'
                f'<style>{CSS}</style></head><body class="ev-{self.mode}">{top}{self.nav(secs) if secs else ""}<main>{"".join(body)}</main>{ev}'
                f'<footer class="band small muted"><p>Generated by the competitive-analysis skill from verified captures. Every number and quote links to its source.</p></footer></body></html>\n')

_crop_cache = {}
def crop_image(md_path, png_path, quote, box=None):
    """Crop the band of a full-page screenshot that locate_quotes.py found and confirmed for this quote.
    No box, no crop: placing crops by the quote's position in the page text was wrong 5 times in 7."""
    if not box: return ""
    key = (str(png_path), box["y"], box["h"])
    if key in _crop_cache: return _crop_cache[key]
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(png_path), "-vf", f"crop=iw:{box['h']}:0:{box['y']},scale=720:-2", "-frames:v", "1", "-c:v", "mjpeg", "-q:v", "6",
                        "-f", "image2pipe", "-fflags", "+bitexact", "-flags", "+bitexact", "-"], capture_output=True)
    out = f'<img class="crop" alt="Screenshot of the part of the page this quote comes from" src="data:image/jpeg;base64,{base64.b64encode(r.stdout).decode()}">' if r.returncode == 0 and r.stdout else ""
    _crop_cache[key] = out
    return out

CSS = """
.nw{white-space:nowrap}
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#16191c);--ink:light-dark(#0c0d0e,#eef0f2);--mut:light-dark(#525a61,#a3abb3);--panel:light-dark(#d5dbe0,#22272c);--line:light-dark(#c3cad0,#343b42);--red:light-dark(#a3160d,#ff5a4f);
--s0:light-dark(#0c0d0e,#eef0f2);--s1:light-dark(#257de0,#338ced);--s2:light-dark(#f47230,#e76624);--s3:light-dark(#00b894,#00a888);
--yes:light-dark(#1f6cc4,#1d5fae);--partial:light-dark(#9cc3ef,#1f4f86);--no:light-dark(#0c0d0e,#eef0f2)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,"Helvetica Neue",Arial,system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:"Inter Tight",Inter,"Helvetica Neue",Arial,sans-serif;font-weight:600;line-height:1.1;margin:0 0 .5em}
h1{font-size:clamp(32px,5vw,52px);line-height:1.05;max-width:22ch}h2{font-size:clamp(22px,3vw,30px);max-width:40ch}h3{font-size:18px}
.band{padding-block:clamp(28px,4vw,56px);padding-inline:max(5vw,16px)}
main>section:nth-child(even){background:color-mix(in srgb,var(--panel) 45%,var(--bg))}
.top{background:var(--panel)}
.notice{display:inline-block;margin:0 .5em .8em 0;padding:4px 10px;border:1.5px solid var(--red);color:var(--red);font-weight:600;font-size:14px}
.meta,.label{font-size:14px;color:var(--mut);margin:0 0 .4em}.label{font-weight:600;color:var(--ink)}
.lead{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:clamp(20px,3vw,48px);align-items:start;max-width:1240px}
@media(max-width:860px){.lead{grid-template-columns:minmax(0,1fr)}}
.readout{background:var(--bg);padding:clamp(18px,2.5vw,28px)}
.rec{font-family:"Inter Tight",Inter,sans-serif;font-size:clamp(22px,2.6vw,30px);line-height:1.2;font-weight:600;margin:0 0 1em}
.decision{border-left:4px solid var(--red);padding:2px 0 2px 14px;margin-bottom:1em}.decision p{margin:0}
.scqa p{margin:.3em 0;font-size:15px}
.kits{list-style:none;padding:0;margin:0 0 18px;display:grid;gap:10px}
.kits li{background:var(--bg);padding:12px 16px}.kq{font-weight:600;margin:0}.ka{margin:.2em 0}.kc{margin:0;font-size:14px;color:var(--mut)}
.conf{font-weight:700;color:var(--ink)}.c-almost,.c-very{color:var(--ink)}.c-roughly,.c-unlikely,.c-cannot{color:var(--red)}
.kd{display:block}
.chip{display:inline-block;font-size:13px;padding:0 6px;border:1px solid var(--line);color:var(--mut);white-space:nowrap}
.pic{margin:0;background:var(--bg);padding:12px}.pic figcaption,.sub,.small{font-size:14px;color:var(--mut)}
.secnav{display:flex;gap:4px 18px;padding:12px max(5vw,16px);border-bottom:1px solid var(--line);font-size:15px;white-space:nowrap}
.secnav a{color:var(--ink);text-decoration:none;flex:none}.secnav a:hover{text-decoration:underline}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
thead th{font-weight:600;border-bottom:2px solid var(--ink)}.num{text-align:right;white-space:nowrap}
.heat td{text-align:center;font-weight:600}.heat .tiern{display:block;font-weight:400;font-size:13px}
.st-yes{background:var(--yes);color:#fff}.st-partial{background:var(--partial)}.st-no{background:var(--no);color:var(--bg)}
.st-unknown{background:repeating-linear-gradient(135deg,transparent 0 6px,var(--line) 6px 8px);color:var(--ink)}.st-none{color:var(--mut);font-weight:400}
.heat td .evl,.heat td .evb{background:transparent;color:inherit;border-color:currentColor}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:14px;margin:0 0 10px}.sw{padding:2px 8px}
.lg i{display:inline-block;width:14px;height:3px;margin-right:6px;vertical-align:middle;background:currentColor}
.lg i.s0{background:var(--s0)}.lg i.s1{background:var(--s1)}.lg i.s2{background:var(--s2)}.lg i.s3{background:var(--s3)}
svg{width:100%;height:auto;display:block;max-width:760px}
.grid{stroke:var(--line);stroke-width:1}.frame{fill:none;stroke:var(--line)}.tick,.axl,.dl{fill:var(--mut);font-size:13px}.dl{fill:var(--ink)}
.wm{fill:var(--red);font-size:14px;font-weight:600}
.ln{fill:none;stroke-width:2}.ln.s0{stroke:var(--s0);stroke-width:3}.ln.s1{stroke:var(--s1)}.ln.s2{stroke:var(--s2)}.ln.s3{stroke:var(--s3)}
.dot{stroke:var(--bg);stroke-width:2}.dot.s0{fill:var(--s0)}.dot.s1{fill:var(--s1)}.dot.s2{fill:var(--s2)}.dot.s3{fill:var(--s3)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px;max-width:1240px}
.card{background:var(--bg);padding:18px;border:1px solid var(--line)}.card.base{border:2px solid var(--ink)}
.tier{font-size:14px;color:var(--mut);margin:-.3em 0 .8em}.card dl{margin:0}.card dt{font-weight:600;font-size:14px;margin-top:.6em}.card dd{margin:0}
.muted{color:var(--mut)}
q{quotes:"\\201C" "\\201D"}q.q{font-style:normal}
sup.cites{font-size:11px;line-height:0;margin-left:1px}
.evl,.evb{display:inline-block;min-width:18px;padding:0 3px;margin-left:2px;border:1px solid var(--line);color:var(--ink);text-decoration:none;font:600 11px/16px Inter,system-ui,sans-serif;text-align:center;background:var(--bg);cursor:pointer}
.evl:focus-visible,.evb:focus-visible,a:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.pop{max-width:min(520px,92vw);padding:16px;border:1px solid var(--ink);background:var(--bg);color:var(--ink)}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px}@media(max-width:700px){.two{grid-template-columns:minmax(0,1fr)}}
.opp{background:var(--bg);border-top:3px solid var(--red);padding:16px 18px;margin-bottom:16px;max-width:1240px}.opp ul{padding-left:1.1em;margin:.3em 0}
.errc{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:12px;margin-top:16px;max-width:1240px}.errc>div{background:var(--bg);padding:12px 14px;border:1px solid var(--line)}.errc ul{margin:0;padding-left:1.1em}
.errc-raise,.errc-create{border-color:var(--ink)!important}
.tl ol{list-style:none;padding:0;margin:0 0 18px;border-left:2px solid var(--ink)}.tl li{padding:4px 0 10px 16px;position:relative}
.tl li::before{content:"";position:absolute;left:-6px;top:11px;width:10px;height:10px;background:var(--ink);border-radius:50%}
.when{display:block;font-size:14px;color:var(--mut)}
.themes{list-style:none;padding:0;max-width:900px}.themes li{margin-bottom:16px}.themes p{margin:.2em 0}
.track{position:relative;height:16px;background:color-mix(in srgb,var(--line) 50%,transparent);max-width:520px}
.ci{position:absolute;top:6px;height:4px;left:var(--l);right:var(--r);background:var(--s1)}.pt{position:absolute;top:2px;width:12px;height:12px;border-radius:50%;left:calc(var(--x) - 6px);background:var(--s1);border:2px solid var(--bg)}
.bar{display:block;height:4px;width:var(--w);background:var(--s1);margin:0 0 4px auto;border-radius:0 2px 2px 0}
.tot th,.tot td{border-top:2px solid var(--ink);font-weight:700}
.ev{padding-left:1.4em;max-width:900px}.ev li{margin-bottom:14px}.ev li:target{outline:2px solid var(--red);outline-offset:4px}.ev p{margin:.2em 0}
.crop{display:block;max-width:min(100%,520px);border:1px solid var(--line);margin:.4em 0}
details.tv{margin:10px 0}summary{cursor:pointer;color:var(--mut);font-size:14px}
.printonly{display:none}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.ev-drawer #evidence{position:fixed;top:0;right:0;bottom:0;width:min(440px,92vw);overflow:auto;background:var(--bg);border-left:2px solid var(--ink);transform:translateX(105%);transition:transform .2s;z-index:5;padding:24px}
.ev-drawer #evidence:has(li:target){transform:none}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 0}}
@media print{@page{margin:14mm}body{font-size:10pt}h1{font-size:21pt;max-width:none}.kits li{font-size:9.5pt;line-height:1.35}.kd{display:inline;margin-left:6pt}.rec{font-size:14pt;margin:0 0 6pt}.pic{display:none}.kits{gap:4pt;margin:0}.kits li{padding:2pt 0}.scqa p{font-size:9.5pt}.band{padding:10pt 0}.secnav{display:none}.top{background:none;break-after:page}
.lead{grid-template-columns:minmax(0,1fr)}.readout,.kits li,.pic{padding:4pt 0}main>section{background:none!important}
.card,.opp,.ev li,svg,tr,.kits li{break-inside:avoid}.printonly{display:block}[popover]{display:none}
.ev-drawer #evidence{position:static;transform:none;width:auto;border:0;padding:10pt 0}details.tv{display:none}a{color:inherit}.crop{max-width:60%}}
"""

def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--") or a[i - 1] == "--no-charts")]
    if len(pos) != 2: sys.exit(__doc__)
    r = subprocess.run([sys.executable, str(HERE / "verify_analysis.py"), pos[0]], capture_output=True, text=True)
    if r.returncode != 0: print(r.stdout + r.stderr); sys.exit("refusing to render: verify_analysis.py failed")
    rep = Report(Data(pos[0]), opt("--evidence", "popover"), opt("--crops", "on"), opt("--length", "full"), "--no-charts" not in a)
    out = rep.render()
    pathlib.Path(pos[1]).write_text(out, encoding="utf-8")
    print(f"wrote {pos[1]} ({len(out.encode()) // 1024} KB, {len(rep.ev)} evidence items)")

if __name__ == "__main__":
    main()
