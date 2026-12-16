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
  "labels": {"wait_eta": "Wait times and ETAs"}  human names for review-theme codes (default: the code, spaced),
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
            if what == "share":  # a theme's share of its sample, whole percent
                c = self.claims[args]; return str(round(100 * c["k"] / c["n"]))
            if what == "day":  # a claim's date or timestamp, as the day
                return str(self.claims[args]["date"])[:10]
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

    def label(self, theme):
        """Human name for a theme or dimension code: analysis.json "labels" wins, else the code, spaced."""
        return self.D.A.get("labels", {}).get(theme) or theme.replace("_", " ").capitalize()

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
        meta = f'Competitive analysis <i aria-hidden="true">·</i> {self.val("analysis:/date")} <i aria-hidden="true">·</i> depth: {esc(A.get("depth", ""))}' + (f' <i aria-hidden="true">·</i> {esc(A["author"])}' if A.get("author") else "")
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
        P = A.get("predictions", [])
        watch = "".join(f'<li>{self.prose(p["statement"])}{self.cite(p.get("basis", []))} <span class="by">by {self.val(f"analysis:/predictions/{i}/by")} <i aria-hidden="true">·</i> {esc(p.get("outcome") or "open")}</span></li>' for i, p in enumerate(P))
        watch = (f'<section class="watch" aria-labelledby="watch-h"><h2 id="watch-h" class="eyebrow">What to watch next</h2><ul>{watch}</ul>'
                 '<p class="small muted">Scored at the next monitoring run. The hit rate is how this analysis earns trust.</p></section>') if P else ""
        return f'''<header class="brief" id="briefing"><div class="wrap">{"".join(notes)}<p class="meta">{meta}</p>
<h1>{esc(A.get("title", "Competitive analysis"))}</h1>
<div class="lead"><div class="readout">{f'<p class="eyebrow">{"Finding" if A.get("scoped") is False else "Recommendation"}</p><p class="rec">{self.prose(rec)}</p>' if rec else ""}
{f'<div class="decision"><p class="eyebrow">Decision requested</p><p>{self.prose(s["decision"])}</p></div>' if s.get("decision") else ""}
{f'<div class="scqa">{scqa}</div>' if scqa else ""}{watch}</div>
<div class="strips">{f'<h2 class="eyebrow">Key questions</h2><ol class="kits">{"".join(kits)}</ol>' if kits else ""}{f'<figure class="pic">{pic}<figcaption>Strategy canvas: where each product invests, <span class="n">0 to 5</span>. Lines that overlap show where everyone competes on the same thing.</figcaption></figure>' if pic else ""}</div></div></div></header>'''

    def nav(self, secs):
        return ('<nav class="secnav" aria-label="Sections"><div class="wrap"><a href="#briefing" class="nb">Briefing</a><span class="nsep" aria-hidden="true"></span>'
                + "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t in secs) + "</div></nav>")

    def section(self, sid, title, body, note="", eyebrow=""):
        return (f'<section class="sec" id="{sid}" aria-labelledby="{sid}-h"><div class="wrap">{f'<p class="eyebrow" aria-hidden="true">{esc(eyebrow)}</p>' if eyebrow else ""}'
                f'<h2 id="{sid}-h">{title}</h2>{f"<p class=sub>{note}</p>" if note else ""}{body}</div></section>')

    def profiles(self):
        cards = []
        for c in sorted(self.D.comps, key=lambda c: (c.get("tier") != "baseline", ["baseline", "direct", "indirect", "substitute"].index(c.get("tier", "substitute")))):
            n = c["name"]
            if n not in self.D.caps:
                cards.append(f'<article class="card sub-card"><h3>{esc(n)}</h3><p class="tier">{esc(c.get("tier"))}</p><p class="muted">No capture: a substitute for the job, listed so the comparison isn\'t only between products.</p></article>'); continue
            C, _ = self.D.caps[n]
            cl = [(r, x) for r, x in self.D.claims.items() if r.startswith(n + "/")]
            rows = []
            hl = [r for r, x in cl if x.get("kind") == "headline" and x.get("evidence_type") != "screenshot"]
            says = f'<p class="says">{self.quote(hl[0])}</p>' if hl else ""
            plans = [(r, x) for r, x in cl if x.get("kind") == "plan"]
            if plans: rows.append('<dt>Price</dt><dd><ul class="kv">' + "".join(f'<li><span>{esc(x.get("name"))}</span><span class="num">{self.val(f"claim:{r}:price")}{self.cite([r])}</span></li>' for r, x in plans) + "</ul></dd>")
            trust = [(r, x) for r, x in cl if x.get("kind") == "feature" and x.get("dimension") == "trust"]
            if trust: rows.append('<dt>Trust and safety</dt><dd><ul class="kv">' + "".join(f'<li><span>{self.val(f"claim:{r}:feature", "t")}</span><span class="st-{esc(x["status"])} pill">{self.val(f"claim:{r}:status")}</span>' + (f' <span class="muted">{self.val(f"claim:{r}:tier")}</span>' if x.get("tier") else "") + f'{self.cite([r])}</li>' for r, x in trust) + "</ul></dd>")
            th = sorted([(r, x) for r, x in cl if x.get("kind") == "theme"], key=lambda t: (-t[1]["k"], t[0]))[:3]
            if th: rows.append('<dt>Most-raised in reviews</dt><dd><ul class="kv">' + "".join(f'<li><span>{esc(self.label(x["theme"]))}</span><span class="num">{self.val(f"claim:{r}:k")} of {self.val(f"claim:{r}:n")}{self.cite([r])}</span></li>' for r, x in th) + "</ul></dd>")
            ch = sorted([(r, x) for r, x in cl if x.get("kind") == "changelog"], key=lambda t: t[1].get("date", ""), reverse=True)
            if ch: rows.append(f'<dt>Latest release</dt><dd>{self.val(f"calc:day:{ch[0][0]}")}{self.cite([ch[0][0]])}</dd>')
            gaps = [f'<li>{self.val(f"cap:{n}:{p}/reason", "t")}</li>' for p in self.gap_ptrs(C)] + \
                   [f'<li>Stopped at <span class="url">{self.val(f"cap:{n}:/steps/{i}/url", "t")}</span>: {self.val(f"cap:{n}:/steps/{i}/stopped", "t")}</li>' for i, s in enumerate(C.get("steps", [])) if s.get("stopped")]
            gap = f'<details class="gaps"><summary>Not captured</summary><ul>{"".join(gaps)}</ul></details>' if gaps else ""
            cards.append(f'<article class="card{" base" if c.get("tier") == "baseline" else ""}"><header><h3>{esc(n)}</h3><p class="tier">{esc(c.get("tier"))} <i aria-hidden="true">·</i> captured {self.val(f"capture:{n}:captured_at")}</p></header>{says}<dl>{"".join(rows)}</dl>{gap}</article>')
        return f'<div class="cards">{"".join(cards)}</div>'

    def ordered(self):
        tier = {"baseline": 0, "direct": 1, "indirect": 2}
        return [c["name"] for c in sorted(self.D.comps, key=lambda c: tier.get(c.get("tier"), 3)) if c["name"] in self.D.caps]

    def features(self):
        comps = self.ordered()
        feats = {}
        for r, x in self.D.claims.items():
            if "#" in r or x.get("kind") != "feature": continue
            k = x["feature"].lower()
            feats.setdefault(k, {"name": x["feature"], "ref": r, "dim": x.get("dimension") or "other"})[r.split("/")[0]] = r
        if not feats: return ""
        head = "".join(f"<th scope=col>{esc(c)}</th>" for c in comps)
        groups = {}
        for k in sorted(feats): groups.setdefault(feats[k]["dim"], []).append(k)
        body = []
        for dim in sorted(groups, key=lambda d: (d == "other", d != "trust", d)):
            if len(groups) > 1: body.append(f'<tr class="grp"><th scope=rowgroup colspan="{len(comps) + 1}">{esc(self.label(dim))}</th></tr>')
            for k in groups[dim]:
                cells = []
                for c in comps:
                    r = feats[k].get(c)
                    if not r: cells.append('<td class="st-none"><span aria-hidden="true">–</span><span class="vh">not assessed</span></td>'); continue
                    x = self.D.claims[r]
                    cells.append(f'<td><span class="pill st-{esc(x["status"])}">{self.val(f"claim:{r}:status", "stv")}</span>'
                                 + (f'<span class="tiern">{self.val(f"claim:{r}:tier")}</span>' if x.get("tier") else "") + self.cite([r]) + "</td>")
                body.append(f'<tr><th scope=row>{self.val(f'claim:{feats[k]["ref"]}:feature', "t")}</th>{"".join(cells)}</tr>')
        key = ('<p class="legend"><span><span class="pill st-yes">yes</span> offered</span><span><span class="pill st-partial">partial</span> limited</span>'
               '<span><span class="pill st-no">no</span> stated as not offered</span><span><span class="pill st-unknown">unknown</span> not found on the pages checked</span><span>– not assessed</span></p>')
        return f'{key}<div class="scroll"><table class="heat"><thead><tr><th scope=col><span class="vh">Feature</span></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>{self.kano()}'

    def pricing(self):
        rows = []
        for c in self.ordered():
            for r, x in self.D.claims.items():
                if r.startswith(c + "/") and x.get("kind") == "plan":
                    rows.append(f'<tr><td>{esc(c)}</td><td>{esc(x.get("name"))}</td><td class="num">{self.val(f"claim:{r}:price")}{self.cite([r])}</td><td>{self.val(f"claim:{r}:period")}</td></tr>')
        if len(rows) < 2: return ""  # a single plan already shows on its competitor's card
        return f'<div class="scroll"><table class="stack"><thead><tr><th>Product</th><th>Plan</th><th class="num">Price</th><th>Period</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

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
        mean = {"must-be": "Expected: missing it costs customers, having it wins none", "performance": "More is better, less is worse", "attractive": "Delights when present, not missed when absent", "indifferent": "Customers don’t mention it", "reverse": "Some customers actively dislike it"}
        cats = {}
        for x in k: cats.setdefault(x["category"], []).append(x)
        items = "".join(f'<li><p class="eyebrow">{esc(c)}</p><p class="small muted">{esc(mean.get(c, ""))}</p><ul>{"".join(f"<li>{esc(x['factor'])}{self.cite(x['claims'])}</li>" for x in xs)}</ul></li>' for c, xs in cats.items())
        return f'<div class="kano"><h3>{self.title("kano", "Table stakes and differentiators")}</h3><ul class="kgrid">{items}</ul></div>'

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
        T, comps = {}, []
        for r, x in sorted(self.D.claims.items()):
            if "#" in r or x.get("kind") != "theme": continue
            c = r.split("/")[0]; T.setdefault(x["theme"], {})[c] = r
            if c not in comps: comps.append(c)
        if not T: return ""
        comps = [c for c in self.ordered() if c in comps]
        share = lambda r: 100 * self.D.claims[r]["k"] / self.D.claims[r]["n"]
        prev = lambda r: self.D.claims[r].get("sampling") != "stratified" and not self.D.claims[r].get("anecdotal")
        order = sorted(T, key=lambda t: (-max(share(r) for r in T[t].values()), t))
        top = max([wilson(self.D.claims[r]["k"], self.D.claims[r]["n"])[1] for t in T for r in T[t].values() if prev(r)] or [10])
        top = max(10, math.ceil(top / 10) * 10)
        W, H = 220, 12 + 9 * len(comps)
        sx = lambda v: 6 + (W - 12) * v / top
        cls = {c: f"s{min(i + 1, 3)}" for i, c in enumerate(comps)}
        rows = []
        for t in order:
            cells, marks = [], [f'<line x1="{sx(0):.1f}" x2="{sx(top):.1f}" y1="{H - 3}" y2="{H - 3}" class="grid"/>']
            for j, c in enumerate(comps):
                r = T[t].get(c)
                if not r: cells.append('<td class="num st-none"><span aria-hidden="true">–</span><span class="vh">not coded</span></td>'); continue
                x = self.D.claims[r]
                if prev(r):
                    lo, hi = wilson(x["k"], x["n"]); y = 8 + 9 * j
                    marks.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y}" y2="{y}" class="wh {cls[c]}"/><circle cx="{sx(share(r)):.1f}" cy="{y}" r="4" class="dot {cls[c]}"/>')
                    cells.append(f'<td class="num"><span class="big">{self.val(f"calc:share:{r}")}<span class="pc">%</span></span>{self.cite([r])}'
                                 f'<span class="ci-t">{self.val(f"claim:{r}:k")} of {self.val(f"claim:{r}:n")} <i aria-hidden="true">·</i> {self.val(f"calc:ci_lo:{r}")}–{self.val(f"calc:ci_hi:{r}")}%</span></td>')
                else:
                    cells.append(f'<td class="num">{self.val(f"claim:{r}:k")} of {self.val(f"claim:{r}:n")}{self.cite([r])}<span class="ci-t">{"anecdotal" if x.get("anecdotal") else "counts, not prevalence"}</span></td>')
            rows.append(f'<tr><th scope=row>{esc(self.label(t))}</th>{"".join(cells)}<td class="plot"><svg viewBox="0 0 {W} {H}" aria-hidden="true" focusable="false">{"".join(marks)}</svg></td></tr>')
        ticks = "".join(f'<span class="n" style="left:{100 * sx(v) / W:.2f}%">{v}%</span>' for v in (0, top // 2, top))
        leg = "".join(f'<span class="lg"><i class="{cls[c]}"></i>{esc(c)}</span>' for c in comps)
        allr = [r for t in T for r in T[t].values()]
        kl = min(allr, key=lambda r: (self.D.claims[r].get("kappa", 1), r)); kh = max(allr, key=lambda r: (self.D.claims[r].get("kappa", 0), r))
        samp = "; ".join(f'{esc(c)}: {self.val(f"claim:{T[t][c]}:n")} reviews, {self.val(f"claim:{T[t][c]}:date_range")}' for c in comps for t in [next(t for t in order if c in T[t])])
        quotes = "".join(f'<li><p class="eyebrow">{esc(self.label(t))}</p><ul>' + "".join(f'<li><b>{esc(c)}</b> {self.quote(T[t][c], "quote")}</li>' for c in comps if c in T[t]) + "</ul></li>" for t in order)
        return (f'<div class="legend">{leg}</div><div class="scroll"><table class="sof"><thead><tr><th scope=col>Theme</th>'
                + "".join(f'<th scope=col class="num">{esc(c)}</th>' for c in comps)
                + f'<th scope=col class="plot"><span class="vh">Share with interval, chart</span><span class="axis" aria-hidden="true">{ticks}</span></th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                + f'<p class="sub">Share of each app’s sampled reviews that raise the theme. Lines show the <span class="n">95%</span> interval. Two independent coders agreed on every theme (κ from {self.val(f"claim:{kl}:kappa")} to {self.val(f"claim:{kh}:kappa")}). Samples: {samp}.</p>'
                + f'<details class="quotes"><summary>What reviewers wrote</summary><ul class="qgrid">{quotes}</ul></details>')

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
        return ""  # shown in the briefing as "what to watch next"

    def methods(self):
        rows = []
        for c in self.ordered():
            C, _ = self.D.caps[c]
            rows.append(f'<tr><td>{esc(c)}</td><td>{self.val(f"capture:{c}:captured_at")}</td><td>{self.val(f"capture:{c}:method")}</td><td class="num">{self.val(f"capture:{c}:steps")}</td></tr>')
        gaps = []
        for c in self.ordered():
            C, _ = self.D.caps[c]
            for p in self.gap_ptrs(C): gaps.append(f'<li><b>{esc(c)}</b>: {self.val(f"cap:{c}:{p}/reason", "t")}</li>')
            for i, s in enumerate(C.get("steps", [])):
                if s.get("stopped"): gaps.append(f'<li><b>{esc(c)}</b>: stopped at <span class="url">{self.val(f"cap:{c}:/steps/{i}/url", "t")}</span>: {self.val(f"cap:{c}:/steps/{i}/stopped", "t")}</li>')
        subs = [c["name"] for c in self.D.comps if c.get("tier") == "substitute"]
        if subs: gaps.append(f'<li>Substitutes with no capture: {esc(", ".join(subs))}.</li>')
        interp = [r for r, x in self.D.claims.items() if "#" not in r and (x.get("kind") == "interpretation" or x.get("interpretation") is True)]
        shots = [r for r, x in self.D.claims.items() if "#" not in r and x.get("evidence_type") == "screenshot"]
        return ('<div class="mgrid"><div>'
                '<h3>How confident each answer is</h3><p>Every claim carries an Admiralty grade: how reliable its source is (A to F) and how credible the information is (<span class="n">1 to 6</span>). An answer is only as strong as its weakest claim, and the words follow the US intelligence community’s standard (<span class="n">ICD 203</span>): very likely (confirmed by independent sources), likely (probably true), roughly even chance (possibly true, or resting on anecdotal reviews), unlikely. “First-party evidence only” marks answers that rest only on what a company says about itself.</p>'
                '<h3>How claims were checked</h3><p>Pages were saved byte for byte with a date and a hash. A script checked every quote against the saved page and refused any “no” without a quote naming the feature. It also refused review themes where two independent coders disagreed, and percentages too uncertain to state. This report is generated from those checked files, and a second script confirms each number and quote in it matches its source.</p></div><div>'
                f'<h3>Captures</h3><div class="scroll"><table class="stack"><thead><tr><th>Product</th><th>Captured</th><th>Tool</th><th class="num">Pages</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                + (f'<h3>What we could not capture</h3><ul class="gl">{"".join(gaps)}</ul>' if gaps else "")
                + (f'<h3>Judgment, labelled</h3><ul>{"".join(f"<li>{self.prose(self.D.claims[r].get('claim', ''))}{self.cite([r])}</li>" for r in interp)}</ul>' if interp else "")
                + (f'<p class="small muted">Visual-only evidence (described from screenshots, not checked by script): {self.cite(shots)}</p>' if shots else "")
                + "</div></div>")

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
            return "".join(pops) + f'<aside class="sec printonly" id="evidence" aria-label="Evidence"><div class="wrap"><h2>Evidence</h2><ol class="ev">{"".join(items)}</ol></div></aside>'
        cls = "drawer" if self.mode == "drawer" else ""
        return f'<aside class="sec {cls}" id="evidence" aria-label="Evidence"><div class="wrap"><h2>Evidence</h2><p class="sub">Each number in the report links here: the exact words captured, where they came from, and how reliable the source is.</p><ol class="ev">{"".join(items)}</ol></div></aside>'

    def render(self):
        A = self.D.A
        secs, body = [], []
        def add(sid, key, fallback, html_, note=""):
            if html_:
                t = self.title(key, fallback)
                secs.append((sid, fallback)); body.append(self.section(sid, t, html_, note, "" if t == esc(fallback) else fallback))
        top = self.header()
        if self.length == "full":
            add("profiles", "profiles", "Competitors", self.profiles())
            add("opportunities", "opportunities", "Opportunities", self.opportunities(), "Each one starts from something customers say, and shows checked evidence that no rival answers it.")
            feats = self.features()
            add("features", "features", "Features", feats)
            if not feats: add("kano", "kano", "Table stakes", self.kano())
            add("pricing", "pricing", "Pricing", self.pricing())
            add("scorecard", "scorecard", "Scorecard", self.scorecard())
            add("canvas", "canvas", "Strategy canvas", self.canvas())
            add("map", "map", "Positioning", self.posmap())
            add("history", "history", "Messaging over time", self.history())
            add("themes", "themes", "Reviews", self.themes())
            add("methods", "methods", "How this was made", self.methods())
        ev = self.evidence()
        t = esc(A.get("doc_title") or "Competitive analysis")
        part = ('<div class="part"><div class="wrap"><p class="eyebrow">The evidence</p><p class="part-t">Everything below supports the briefing above. '
                'Each small number opens the exact words captured, where they came from and how reliable the source is.</p></div></div>') if body else ""
        return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{t}</title>'
                f'<meta name="claude:search" content="A competitive analysis report for leadership in two layers: a one-page briefing (recommendation, decision, answers with confidence levels, what to watch) then the evidence: competitor cards, feature matrix, review themes table with intervals, and methods, with every number linked to its captured evidence.">'
                f'<style>{CSS}</style></head><body class="ev-{self.mode}">{top}{self.nav(secs) if secs else ""}<main>{part}{"".join(body)}</main>{ev}'
                f'<footer class="foot"><div class="wrap small muted"><p>Generated by the competitive-analysis skill from verified captures. Every number and quote links to its source.</p></div></footer></body></html>\n')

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
:root{color-scheme:light dark;
--bg:light-dark(#ffffff,#121417);--paper:light-dark(#f3f4f6,#191c20);--ink:light-dark(#0f1115,#eef0f2);--body:light-dark(#2a2e35,#cdd3da);--mut:light-dark(#566069,#9aa4ae);
--line:light-dark(#e2e5e9,#2a2f36);--line2:light-dark(#c9ced4,#3b414a);--red:light-dark(#a3160d,#ff6b61);--link:light-dark(#1a56b8,#7fb0ff);
--s0:light-dark(#0f1115,#eef0f2);--s1:light-dark(#257de0,#338ced);--s2:light-dark(#f47230,#e76624);--s3:light-dark(#00b894,#00a888);
--yes-bg:light-dark(#d9e7fb,#1c3354);--yes-fg:light-dark(#0b3570,#d4e4fb);--par-bg:light-dark(#eef3fa,#18222f);--par-fg:light-dark(#284a7c,#b3c9e8);--no-bg:light-dark(#0f1115,#eef0f2);--no-fg:light-dark(#ffffff,#121417);
--t-xs:12.5px;--t-sm:14px;--t-base:16px;--t-lg:20px;--t-xl:25px;--t-2xl:31px;--t-3xl:clamp(32px,4.6vw,44px);
--sp1:4px;--sp2:8px;--sp3:12px;--sp4:16px;--sp5:24px;--sp6:32px;--sp7:48px;--sp8:72px;--r:12px;--measure:68ch;
--font:Inter,"Helvetica Neue",Arial,system-ui,sans-serif;--font-d:"Inter Tight",Inter,"Helvetica Neue",Arial,sans-serif}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--body);font:var(--t-base)/1.6 var(--font);font-feature-settings:"cv11","ss01";-webkit-font-smoothing:antialiased;overflow-x:clip}
.v,.num,td,.n,.by,.when,.meta{font-variant-numeric:tabular-nums}
h1,h2,h3{font-family:var(--font-d);color:var(--ink);font-weight:650;margin:0;text-wrap:balance}
h1{font-size:var(--t-3xl);line-height:1.08;letter-spacing:-.025em;max-width:24ch;margin-bottom:var(--sp6)}
.sec h2{font-size:clamp(22px,2.6vw,var(--t-2xl));line-height:1.2;letter-spacing:-.018em;max-width:32ch;margin-bottom:var(--sp5)}
h3{font-size:var(--t-lg);line-height:1.3;letter-spacing:-.01em}
p{margin:0 0 var(--sp3);max-width:var(--measure)}
.nw{white-space:nowrap}.muted{color:var(--mut)}.small{font-size:var(--t-sm)}
.wrap{max-width:1180px;margin:0 auto;padding-inline:clamp(16px,4vw,40px)}
.eyebrow{font:600 var(--t-xs)/1.4 var(--font);letter-spacing:.07em;text-transform:uppercase;color:var(--mut);margin:0 0 var(--sp2)}
.notice{display:inline-block;margin:0 var(--sp2) var(--sp4) 0;padding:3px 10px;border:1px solid var(--red);border-radius:999px;color:var(--red);font-weight:600;font-size:var(--t-sm)}
.meta{font-size:var(--t-sm);color:var(--mut);margin-bottom:var(--sp3)}.meta i{font-style:normal;padding-inline:2px}
/* briefing */
.brief{background:var(--paper);padding-block:var(--sp7) var(--sp8)}
.lead{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:var(--sp6);align-items:start}
@media(max-width:900px){.lead{grid-template-columns:minmax(0,1fr)}}
.readout{background:var(--bg);border-radius:var(--r);padding:clamp(20px,2.6vw,32px);box-shadow:0 1px 2px rgb(0 0 0/.05),0 6px 24px rgb(0 0 0/.05)}
.rec{font:650 clamp(21px,2.2vw,var(--t-xl))/1.25 var(--font-d);letter-spacing:-.015em;color:var(--ink);margin-bottom:var(--sp5)}
.decision{border-left:3px solid var(--red);padding:2px 0 2px var(--sp4);margin-bottom:var(--sp5)}.decision p:last-child{margin:0;color:var(--ink)}
.scqa{border-top:1px solid var(--line);padding-top:var(--sp4)}.scqa p{font-size:var(--t-sm);margin-bottom:var(--sp2)}.scqa b{color:var(--ink)}
.watch{border-top:1px solid var(--line);margin-top:var(--sp4);padding-top:var(--sp4)}.watch h2{font-size:var(--t-xs)}.watch ul{margin:0 0 var(--sp2);padding-left:1.1em}.watch li{color:var(--ink)}
.by{display:inline-block;font-size:var(--t-sm);color:var(--mut)}.by i{font-style:normal}
.kits{list-style:none;padding:0;margin:0;display:grid;gap:var(--sp3)}
.kits li{background:var(--bg);border-radius:var(--r);padding:var(--sp4) var(--sp5);border:1px solid var(--line)}
.kq{font-weight:600;color:var(--ink);margin-bottom:var(--sp1)}.ka{margin-bottom:var(--sp3)}
.kc{margin:0;font-size:var(--t-sm);color:var(--mut);display:flex;flex-wrap:wrap;gap:var(--sp1) var(--sp3);align-items:baseline}
.conf{font-weight:650;font-size:var(--t-xs);padding:2px 9px;border-radius:999px;background:var(--yes-bg);color:var(--yes-fg)}
.c-roughly,.c-unlikely,.c-cannot{background:light-dark(#fbe3e1,#3a1714);color:light-dark(#8a130b,#ffc2bd)}
.kd{flex-basis:100%}
.chip{display:inline-block;font-size:var(--t-xs);padding:1px 8px;border:1px solid var(--line2);border-radius:999px;color:var(--mut);white-space:nowrap}
.pic{margin:var(--sp4) 0 0;background:var(--bg);border-radius:var(--r);padding:var(--sp4);border:1px solid var(--line)}
.pic figcaption,.sub{font-size:var(--t-sm);color:var(--mut)}
/* navigation and parts */
.secnav{position:sticky;top:0;z-index:4;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.secnav .wrap{display:flex;gap:var(--sp5);align-items:center;overflow-x:auto;white-space:nowrap;font-size:var(--t-sm);padding-block:var(--sp3);scrollbar-width:none}
.secnav a{color:var(--mut);text-decoration:none;flex:none}.secnav a:hover{color:var(--ink)}.secnav .nb{color:var(--ink);font-weight:600}
.nsep{flex:none;width:1px;height:16px;background:var(--line2)}
.part{background:var(--ink);color:var(--bg);padding-block:var(--sp6)}.part .eyebrow{color:color-mix(in srgb,var(--bg) 75%,var(--ink))}.part-t{font-size:var(--t-lg);line-height:1.4;margin:0;color:var(--bg)}
.sec{padding-block:var(--sp8);border-top:1px solid var(--line);scroll-margin-top:48px}.part+.sec{border-top:0}
.sec .eyebrow{color:var(--link)}
/* citations */
sup.cites{line-height:0;margin-left:1px;vertical-align:.45em}
.evl,.evb{display:inline-block;min-width:18px;height:18px;padding:0 4px;margin-left:2px;border:0;border-radius:5px;background:color-mix(in srgb,var(--link) 11%,transparent);color:var(--link);text-decoration:none;font:600 11px/18px var(--font);text-align:center;cursor:pointer;font-variant-numeric:tabular-nums}
.evl:hover,.evb:hover{background:color-mix(in srgb,var(--link) 22%,transparent)}
.evl:focus-visible,.evb:focus-visible,a:focus-visible,summary:focus-visible,.secnav a:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.pop{max-width:min(520px,92vw);padding:var(--sp5);border:1px solid var(--line2);border-radius:var(--r);background:var(--bg);color:var(--body);box-shadow:0 12px 40px rgb(0 0 0/.18)}
.label{font-size:var(--t-sm);font-weight:600;color:var(--ink);margin:0 0 var(--sp2)}
q{quotes:"\\201C" "\\201D"}q.q{font-style:normal}
/* tables */
.scroll{overflow-x:auto;position:relative}
table{border-collapse:collapse;width:100%;font-size:var(--t-sm)}th,td{text-align:left;padding:var(--sp3) var(--sp3);border-bottom:1px solid var(--line);vertical-align:top}
thead th{font-size:var(--t-xs);font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--mut);border-bottom:1px solid var(--line2);vertical-align:bottom}
tbody th{font-weight:500;color:var(--ink)}.num{text-align:right;white-space:nowrap}
.pill{display:inline-block;padding:1px 9px;border-radius:999px;font-size:var(--t-xs);font-weight:600;line-height:1.6}
.st-yes{background:var(--yes-bg);color:var(--yes-fg)}.st-partial{background:var(--par-bg);color:var(--par-fg)}.st-no{background:var(--no-bg);color:var(--no-fg)}
.st-unknown{background:transparent;color:var(--mut);box-shadow:inset 0 0 0 1px var(--line2)}td.st-none{color:var(--mut)}
.heat td{text-align:center;vertical-align:middle}.heat thead th:not(:first-child){text-align:center}.heat .tiern{display:block;font-size:var(--t-xs);color:var(--mut)}
.heat tbody th::first-letter,.kv li>span:first-child::first-letter{text-transform:uppercase}.heat sup.cites{vertical-align:middle}
.grp th{background:var(--paper);font:600 var(--t-xs)/1.4 var(--font);letter-spacing:.07em;text-transform:uppercase;color:var(--mut);padding-block:var(--sp2)}
.legend{display:flex;flex-wrap:wrap;gap:var(--sp2) var(--sp5);font-size:var(--t-sm);color:var(--mut);margin:0 0 var(--sp4);max-width:none}.legend>span{display:inline-flex;gap:var(--sp2);align-items:center}
.lg{display:inline-flex;align-items:center;gap:6px;color:var(--ink)}.lg i{display:inline-block;width:10px;height:10px;border-radius:50%;background:currentColor}
.lg i.s0{background:var(--s0)}.lg i.s1{background:var(--s1)}.lg i.s2{background:var(--s2)}.lg i.s3{background:var(--s3)}
/* summary of findings */
.sof tbody th{font-weight:600;min-width:150px}.sof td.num{min-width:96px}
.big{font:650 var(--t-lg)/1.1 var(--font-d);color:var(--ink);font-variant-numeric:tabular-nums}.pc{font-size:var(--t-sm);color:var(--mut);margin-left:1px}
.ci-t{display:block;font-size:var(--t-xs);color:var(--mut);margin-top:2px}
.plot{width:244px;vertical-align:middle}.plot svg{width:220px;max-width:none}
.axis{position:relative;display:block;width:220px;height:16px;text-transform:none;letter-spacing:0}.axis span{position:absolute;bottom:0;transform:translateX(-50%);font-weight:500}
.wh{stroke-width:3;stroke-linecap:round;opacity:.45}.wh.s1{stroke:var(--s1)}.wh.s2{stroke:var(--s2)}.wh.s3{stroke:var(--s3)}
details.quotes{margin-top:var(--sp5)}
summary{cursor:pointer;color:var(--link);font-size:var(--t-sm);font-weight:600;width:fit-content}
.qgrid{list-style:none;padding:0;margin:var(--sp4) 0 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr));gap:var(--sp4)}
.qgrid>li{background:var(--paper);border-radius:var(--r);padding:var(--sp4)}.qgrid ul{list-style:none;padding:0;margin:0;font-size:var(--t-sm)}.qgrid ul li{margin-bottom:var(--sp2)}
/* competitor cards */
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr));gap:var(--sp4)}
.card{background:var(--bg);padding:var(--sp5);border:1px solid var(--line);border-radius:var(--r);display:flex;flex-direction:column}.card.base{border:2px solid var(--ink)}
.card header{margin-bottom:var(--sp4)}.tier{font-size:var(--t-xs);color:var(--mut);margin:var(--sp1) 0 0;text-transform:capitalize}.tier i{font-style:normal}
.sub-card{background:var(--paper);border-style:dashed}
.says{font:500 var(--t-base)/1.45 var(--font);color:var(--ink);padding:var(--sp3) var(--sp4);background:var(--paper);border-radius:8px;margin-bottom:var(--sp4)}
.card dl{margin:0}.card dt{font:600 var(--t-xs)/1.4 var(--font);letter-spacing:.07em;text-transform:uppercase;color:var(--mut);margin:var(--sp4) 0 var(--sp1)}.card dd{margin:0;font-size:var(--t-sm)}
.kv{list-style:none;padding:0;margin:0}.kv li{display:flex;justify-content:space-between;gap:var(--sp3);align-items:baseline;padding:5px 0;border-bottom:1px solid var(--line)}.kv li:last-child{border-bottom:0}
.kv li>span:first-child{flex:1}.kv .t{text-transform:none}
details.gaps{margin-top:auto;padding-top:var(--sp4)}details.gaps summary{color:var(--mut);font-weight:500;font-size:var(--t-xs)}details.gaps ul{font-size:var(--t-xs);color:var(--mut);padding-left:1.1em;margin:var(--sp2) 0 0}
.url{overflow-wrap:anywhere;font-size:.92em}
/* kano */
.kano{margin-top:var(--sp7)}.kano h3{margin-bottom:var(--sp4);max-width:40ch}
.kgrid{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:var(--sp4)}
.kgrid>li{background:var(--paper);border-radius:var(--r);padding:var(--sp4) var(--sp5)}.kgrid ul{margin:0;padding-left:1.1em;color:var(--ink);font-weight:500}
/* methods */
.mgrid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--sp7)}@media(max-width:860px){.mgrid{grid-template-columns:minmax(0,1fr)}}
.mgrid h3{font-size:var(--t-base);margin:var(--sp5) 0 var(--sp2)}.mgrid>div>h3:first-child{margin-top:0}.mgrid p,.gl{font-size:var(--t-sm)}.gl{padding-left:1.1em}.gl li{margin-bottom:var(--sp2)}
/* charts and other sections */
svg{width:100%;height:auto;display:block;max-width:760px}
.grid{stroke:var(--line2);stroke-width:1}.frame{fill:none;stroke:var(--line2)}.tick,.axl,.dl{fill:var(--mut);font-size:13px}.dl{fill:var(--ink)}
.wm{fill:var(--red);font-size:14px;font-weight:600}
.ln{fill:none;stroke-width:2}.ln.s0{stroke:var(--s0);stroke-width:3}.ln.s1{stroke:var(--s1)}.ln.s2{stroke:var(--s2)}.ln.s3{stroke:var(--s3)}
.dot{stroke:var(--bg);stroke-width:1.5}.dot.s0{fill:var(--s0)}.dot.s1{fill:var(--s1)}.dot.s2{fill:var(--s2)}.dot.s3{fill:var(--s3)}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--sp5)}@media(max-width:700px){.two{grid-template-columns:minmax(0,1fr)}}
.opp{background:var(--bg);border:1px solid var(--line);border-top:3px solid var(--red);border-radius:var(--r);padding:var(--sp5);margin-bottom:var(--sp4)}.opp h3{margin-bottom:var(--sp4)}.opp ul{padding-left:1.1em;margin:var(--sp1) 0}
.opp .label,.two .label{font:600 var(--t-xs)/1.4 var(--font);letter-spacing:.07em;text-transform:uppercase;color:var(--mut)}
.errc{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:var(--sp3);margin-top:var(--sp5)}.errc>div{background:var(--paper);padding:var(--sp4);border-radius:var(--r)}.errc h3{font-size:var(--t-base);margin-bottom:var(--sp2)}.errc ul{margin:0;padding-left:1.1em}
.errc-raise,.errc-create{box-shadow:inset 0 0 0 1.5px var(--ink)}
.tl{margin-bottom:var(--sp5)}.tl h3{margin-bottom:var(--sp3)}.tl ol{list-style:none;padding:0;margin:0;border-left:2px solid var(--line2)}.tl li{padding:4px 0 12px 18px;position:relative}
.tl li::before{content:"";position:absolute;left:-6px;top:11px;width:10px;height:10px;background:var(--ink);border-radius:50%}
.when{display:block;font-size:var(--t-sm);color:var(--mut)}
.bar{display:block;height:4px;width:var(--w);background:var(--s1);margin:0 0 4px auto;border-radius:2px}
.tot th,.tot td{border-top:2px solid var(--ink);font-weight:700;color:var(--ink)}
.ev{padding-left:1.4em;max-width:900px}.ev li{margin-bottom:var(--sp4)}.ev li:target{outline:2px solid var(--link);outline-offset:4px}.ev p{margin:0 0 var(--sp1)}
.crop{display:block;max-width:min(100%,520px);border:1px solid var(--line);border-radius:6px;margin:var(--sp2) 0}
details.tv{margin:var(--sp3) 0}
.foot{padding-block:var(--sp6);border-top:1px solid var(--line)}
.printonly{display:none}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.ev-drawer #evidence{position:fixed;top:0;right:0;bottom:0;width:min(440px,92vw);overflow:auto;background:var(--bg);border-left:1px solid var(--line2);transform:translateX(105%);transition:transform .2s;z-index:5;padding:var(--sp5)}
.ev-drawer #evidence:has(li:target){transform:none}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media(max-width:600px){.sec{padding-block:var(--sp7)}.stack thead{display:none}.stack tr{display:grid;padding-block:var(--sp2)}.stack td{display:flow-root;border:0;padding:2px 0}.stack td.num{text-align:left}}
@media print{@page{margin:14mm}body{font-size:9.5pt;color:#000;background:#fff}.wrap{max-width:none;padding:0}
h1{font-size:20pt;max-width:none;margin-bottom:8pt}.sec h2{font-size:14pt;margin-bottom:8pt}h3{font-size:11pt}
.brief{background:none;padding:0;break-after:page}.readout{box-shadow:none;padding:0;border-radius:0}.lead{grid-template-columns:minmax(0,1fr);gap:8pt}
.rec{font-size:13pt;margin:0 0 6pt}.decision{margin-bottom:6pt}.scqa{padding-top:4pt}.scqa p{font-size:9pt;margin:0 0 2pt}
.kits{grid-template-columns:repeat(2,minmax(0,1fr));gap:6pt 14pt}.kits li{border:0;padding:2pt 0;font-size:8.6pt;line-height:1.32}.kq{font-size:9pt}.ka{margin:0 0 2pt}.kd{flex-basis:auto}.watch{margin-top:6pt;padding-top:4pt}.watch .small{display:none}
.pic,.secnav{display:none}.part{background:none;color:#000;padding:0}.part .eyebrow,.part-t{color:#000}.part-t{font-size:10pt}
.sec{padding:10pt 0;border:0}.card,.opp,.ev li,svg,tr,.kits li,.kgrid>li{break-inside:avoid}.printonly{display:block}[popover]{display:none}
details.quotes,details.gaps{display:none}.ev-drawer #evidence{position:static;transform:none;width:auto;border:0;padding:10pt 0}details.tv{display:none}a{color:inherit}.crop{max-width:60%}
.evl,.evb{background:none;color:#444;min-width:0;height:auto;padding:0 1px;font-size:7pt}.cards{grid-template-columns:repeat(3,minmax(0,1fr));gap:8pt}.card{padding:8pt}}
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
