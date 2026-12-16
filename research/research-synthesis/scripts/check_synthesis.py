#!/usr/bin/env python3
"""Check a whole synthesis, not just its quotes. Exits 1 on any failure.

Usage:
  check_synthesis.py <transcripts_dir> <synthesis.json>                 # before building the board
  check_synthesis.py <transcripts_dir> <synthesis.json> --board <b.json> # after: board read back from FigJam

synthesis.json:
{
  "questions": [{"id": "RQ1", "text": "..."}],
  "quotes": [{"id": "q1", "file": "p1.txt", "participant": "P1", "timestamp": "00:01:10", "quote": "...", "display": "..."}],
  "observations": [{"id": "o1", "text": "...", "quotes": ["q1", "q4"], "label": "n=1"?}],
  "insights": [{"id": "i1", "question": "RQ1", "text": "...", "observations": ["o1"], "counter": ["q9"], "status": "finding"|"signal"}]
}
board.json (read back from FigJam): {"stickies": [{"name": "<layer name>", "text": "<sticky or heading text>"}]}
  Layer names identify what each node stands for (the skill's build step sets them):
  quote:<qid>  counter:<qid>  parking:<qid>  obs:<oid>  insight:<iid> (the heading text)  unanswered:<RQ id>
  label:<anything> for titles and legends (ignored). Optional "connectors": [{"start": "<layer name>", "end": "<layer name>"}]
  are checked when present: each supporting quote -> its observation(s), each observation -> its insight heading.

Rules (all enforced):
- every quote verifies (verify_quotes.py rules: verbatim, attributed, not the interviewer)
- display == redact(quote): emails, phone numbers and URLs replaced with [redacted], and optionally
  capitalised names replaced with [name]; nothing else changes
- observation: >=1 quote; label "n=1" if and only if all its quotes come from one participant
- insight: answers a listed question; status "finding" iff its observations cite >=3 distinct participants, else "signal"
- counter quotes (evidence against the insight) must exist and must not also support it
- display that still contains a capitalised name mid-sentence (e.g. "Marcus Bell") fails unless the quote
  has "names_checked": true (the checker can't tell names from products; a person must decide)
- with --board: every supporting quote has a quote:<id> sticky with its display text AND attribution line
  "P3 · 00:12:31 · p3.txt"; every counter quote a counter:<id> sticky; every orphan a parking:<id> sticky;
  every observation an obs:<id> sticky; every insight an insight:<id> heading stating its status and
  participant count, exactly "<insight text> · finding · 4 participants" (or "· signal · 1 participant");
  observation stickies must contain the observation text (and "n=1" when labelled), unanswered stickies the question; every unanswered question an unanswered:<id> sticky;
  and nothing on the board that the synthesis doesn't contain
"""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from verify_quotes import verify, norm, WARNINGS

PII = [re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), re.compile(r"https?://\S+"), re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{6,}\d)(?!\d)")]
def redact(s: str) -> str:
    for p in PII: s = p.sub("[redacted]", s)
    return s

def main(argv):
    tdir, sfile = argv[0], argv[1]
    board = json.loads(pathlib.Path(argv[3]).read_text()) if len(argv) > 3 and argv[2] == "--board" else None
    S = json.loads(pathlib.Path(sfile).read_text(encoding="utf-8"))
    errs = []
    Q = {q["id"]: q for q in S["quotes"]}
    _, failures = verify(tdir, S["quotes"])
    for i, kind, detail in failures: errs.append(f'quote {S["quotes"][i]["id"]}: {kind}: {detail}')
    for q in S["quotes"]:
        want = norm(redact(q["quote"]))
        pat = re.escape(norm(q.get("display", q["quote"]))).replace(re.escape("[name]"), r"[A-Z][\w'-]*(?: [A-Z][\w'-]*)?")
        disp = q.get("display", q["quote"])
        if not q.get("names_checked") and re.search(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]+ [A-Z][a-z]+\b", disp):
            errs.append(f'quote {q["id"]}: display may contain a person\'s name ({re.search(r"[A-Z][a-z]+ [A-Z][a-z]+", disp).group(0)!r}); redact with [name], or set "names_checked": true')
        if not re.fullmatch(pat, want):
            errs.append(f'quote {q["id"]}: display must be the quote with only PII redacted (expected: {want[:70]!r})')
    O = {o["id"]: o for o in S["observations"]}
    who = lambda qids: {Q[x]["participant"] for x in qids if x in Q}
    for o in S["observations"]:
        missing = [x for x in o["quotes"] if x not in Q]
        if missing: errs.append(f'observation {o["id"]}: unknown quotes {missing}')
        if not o["quotes"]: errs.append(f'observation {o["id"]}: no quotes')
        single = len(who(o["quotes"])) == 1
        if single != (o.get("label") == "n=1"):
            errs.append(f'observation {o["id"]}: label must be "n=1" exactly when one participant supports it ({sorted(who(o["quotes"]))})')
    qids = {q["id"] for q in S.get("questions", [])}
    used = set()
    in_insight = {x for i in S["insights"] for x in i["observations"]}
    for o in S["observations"]:
        if o["id"] not in in_insight:
            errs.append(f'observation {o["id"]}: not used by any insight. Attach it to one, or drop it and let its quotes become parking-lot orphans')
    for ins in S["insights"]:
        if qids and ins.get("question") not in qids: errs.append(f'insight {ins["id"]}: question {ins.get("question")!r} not in questions')
        obs = [O[x] for x in ins["observations"] if x in O]
        if len(obs) != len(ins["observations"]): errs.append(f'insight {ins["id"]}: unknown observations')
        support = set().union(*[set(o["quotes"]) for o in obs]) if obs else set()
        used |= support
        n = len(who(support))
        want = "finding" if n >= 3 else "signal"
        if ins.get("status") != want: errs.append(f'insight {ins["id"]}: status must be {want!r} ({n} participants)')
        for c in ins.get("counter", []):
            if c not in Q: errs.append(f'insight {ins["id"]}: unknown counter quote {c}')
            elif c in support: errs.append(f'insight {ins["id"]}: {c} is both support and counter-evidence')
            used.add(c)
        ins["_participants"] = n
    orphans = [q for q in Q if q not in used and not any(q in o["quotes"] for o in S["observations"])]
    unanswered = [x["id"] for x in S.get("questions", []) if x["id"] not in {i.get("question") for i in S["insights"]}]
    if board is not None:
        nodes = {}
        for st in board["stickies"]:
            name = st.get("name", "")
            if name.startswith("label:"): continue
            if ":" not in name: errs.append(f"board: node without an id-bearing layer name: {st.get('text','')[:50]!r}"); continue
            nodes.setdefault(name, []).append(norm(st.get("text", "")))
        supporting = {x for o in S["observations"] for x in o["quotes"]}
        counters = {c for i in S["insights"] for c in i.get("counter", [])}
        expect = {}
        for qid in supporting: expect[f"quote:{qid}"] = qid
        for qid in counters: expect[f"counter:{qid}"] = qid
        for qid in orphans: expect[f"parking:{qid}"] = qid
        for name, qid in expect.items():
            q = Q[qid]; d = norm(q.get("display", q["quote"]))
            attr = norm(" · ".join(x for x in (q["participant"], q.get("timestamp"), q["file"]) if x))
            got = nodes.get(name)
            if not got: errs.append(f"board: {name} missing"); continue
            if not any(d in t for t in got): errs.append(f"board: {name} text differs from its display")
            if not any(attr in t for t in got): errs.append(f"board: {name} lacks the attribution line {attr!r}")
        for o in S["observations"]:
            got = nodes.get(f'obs:{o["id"]}')
            if not got: errs.append(f'board: obs:{o["id"]} missing'); continue
            if not any(norm(o["text"]) in t for t in got): errs.append(f'board: obs:{o["id"]} text differs from the synthesis')
            if o.get("label") == "n=1" and not any("n=1" in t for t in got): errs.append(f'board: obs:{o["id"]} must show n=1')
        for ins in S["insights"]:
            got = nodes.get(f'insight:{ins["id"]}')
            n = ins["_participants"]
            want = norm(f'{ins["text"]} · {ins.get("status")} · {n} participant' + ("" if n == 1 else "s"))
            if not got: errs.append(f'board: insight:{ins["id"]} heading missing')
            elif not any(want in t for t in got): errs.append(f'board: insight:{ins["id"]} heading must read {want!r}')
        qtext = {x["id"]: norm(x["text"]) for x in S.get("questions", [])}
        for rq in unanswered:
            got = nodes.get(f"unanswered:{rq}")
            if not got: errs.append(f"board: unanswered:{rq} missing")
            elif qtext.get(rq) and not any(qtext[rq] in t for t in got): errs.append(f"board: unanswered:{rq} must show the question")
        if "connectors" in board:
            links = {(c.get("start"), c.get("end")) for c in board["connectors"]}
            for o in S["observations"]:
                for qid in o["quotes"]:
                    if (f"quote:{qid}", f'obs:{o["id"]}') not in links: errs.append(f'board: no connector quote:{qid} -> obs:{o["id"]}')
            for ins in S["insights"]:
                for oid in ins["observations"]:
                    if (f"obs:{oid}", f'insight:{ins["id"]}') not in links: errs.append(f'board: no connector obs:{oid} -> insight:{ins["id"]}')
        known = set(expect) | {f'obs:{o["id"]}' for o in S["observations"]} | {f'insight:{i["id"]}' for i in S["insights"]} | {f"unanswered:{r}" for r in unanswered}
        for name in nodes:
            if name not in known: errs.append(f"board: {name} is not in the synthesis (or has the wrong kind)")
    print(f'{len(S["quotes"])} quotes, {len(S["observations"])} observations, {len(S["insights"])} insights '
          f'({sum(1 for i in S["insights"] if i.get("status") == "finding")} findings), {len(orphans)} orphan quotes, unanswered: {unanswered or "none"}')
    for w in WARNINGS: print("WARN", w)
    for e in errs: print("FAIL", e)
    if not errs: print("OK")
    return 1 if errs else 0

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
