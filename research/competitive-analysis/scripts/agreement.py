#!/usr/bin/env python3
"""Inter-coder agreement for review themes: Cohen's kappa per theme from two independent coding passes.

Usage: agreement.py <coding_A.json> <coding_B.json> [--codebook codebook.md] [--json]
  Each coding file maps review id -> list of theme codes, e.g. {"123": ["crash_load"], "456": []}.
  The two passes must be made independently (separate agents or people, neither seeing the other's file),
  on the same reviews, with the same codebook.

Prints per theme: kappa, raw agreement, k for coder A and B, k_both (reviews BOTH coders tagged: the
conservative count to report as the theme's k), n, and the share with its 95% Wilson interval.
Themes with kappa < 0.6 are marked DROP: sharpen their codebook rule and recode, or leave them out.
Disagreements are listed so they can be read (and the codebook fixed), never silently resolved.
"""
import json, sys, math, re, pathlib

def wilson(k, n, z=1.96):
    if n == 0: return 0.0, 100.0
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * max(0.0, c - h), 100 * min(1.0, c + h)

def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po

def main(fa, fb, codebook=None, as_json=False):
    A, B = json.load(open(fa)), json.load(open(fb))
    ids = sorted(set(A) & set(B))
    missing = sorted(set(A) ^ set(B))
    codes = sorted({c for v in list(A.values()) + list(B.values()) for c in v})
    if codebook:
        cb = set(re.findall(r"^\|\s*([a-z_]+)\s*\|", pathlib.Path(codebook).read_text(), re.M)) - {"code"}
        unknown = sorted(set(codes) - cb)
        codes = sorted(cb)
    else: unknown = []
    rows = []
    for t in codes:
        a = [t in A[i] for i in ids]; b = [t in B[i] for i in ids]
        k_, po = kappa(a, b) if ids else (0, 0)
        both = sum(x and y for x, y in zip(a, b)); n = len(ids)
        lo, hi = wilson(both, n)
        rows.append({"theme": t, "kappa": round(k_, 2), "agreement": round(po, 2), "k_A": sum(a), "k_B": sum(b), "k_both": both, "n": n,
                     "share": round(100 * both / n) if n else 0, "ci95": [round(lo), round(hi)], "keep": k_ >= 0.6 and (sum(a) + sum(b)) > 0,
                     "disagreements": [i for i, x, y in zip(ids, a, b) if x != y]})
    if as_json: print(json.dumps({"n": len(ids), "missing_ids": missing, "unknown_codes": unknown, "themes": rows}, indent=2)); return 0
    print(f"n = {len(ids)} reviews coded by both" + (f"; {len(missing)} ids coded by only one: {missing[:8]}" if missing else ""))
    if unknown: print(f"codes not in the codebook (ignored): {unknown}")
    print(f'{"theme":18s} {"kappa":>6s} {"agree":>6s} {"kA":>4s} {"kB":>4s} {"both":>5s}  share (95% CI)')
    for r in sorted(rows, key=lambda r: -r["kappa"]):
        flag = "" if r["keep"] else ("  DROP (kappa < 0.6)" if r["k_A"] + r["k_B"] else "  (never coded)")
        print(f'{r["theme"]:18s} {r["kappa"]:6.2f} {r["agreement"]:6.2f} {r["k_A"]:4d} {r["k_B"]:4d} {r["k_both"]:5d}  {r["share"]}% ({r["ci95"][0]}-{r["ci95"][1]}%){flag}')
    return 0

if __name__ == "__main__":
    a = sys.argv[1:]
    cb = a[a.index("--codebook") + 1] if "--codebook" in a else None
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--codebook")]
    if len(pos) != 2: sys.exit(__doc__)
    sys.exit(main(pos[0], pos[1], cb, "--json" in a))
