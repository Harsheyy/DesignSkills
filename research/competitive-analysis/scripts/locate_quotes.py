#!/usr/bin/env python3
"""Find where each quoted claim sits in its step's full-page screenshot, so the report can show the right crop.

Usage: locate_quotes.py <capture_dir>      (macOS only: uses the Vision framework through scripts/ocr_lines.swift)
Writes <capture_dir>/crops.json: {claim_id: {"step", "y", "h", "coverage", "reocr"}}. A crop is kept only if the
quote's words are found in a few consecutive OCR lines (coverage >= 70%) AND a second OCR pass on the cropped
band finds them again (reocr >= 70%). Otherwise the claim gets no crop: a wrong picture is worse than none.

Measured on a live notion.com capture: 7 of 7 quotes located and confirmed this way. Placing crops by the quote's
position in the page text instead showed the quote in only 2 of 7.
"""
import json, pathlib, re, subprocess, sys, tempfile, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verify_evidence import load

HERE = pathlib.Path(__file__).resolve().parent
BAND = 360

def ocr_bin():
    cache = pathlib.Path.home() / ".cache" / "competitive-analysis"; cache.mkdir(parents=True, exist_ok=True)
    out = cache / "ocr_lines"; src = HERE / "ocr_lines.swift"
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        if not shutil.which("swiftc"): sys.exit("needs swiftc (macOS with Xcode command line tools)")
        subprocess.run(["swiftc", "-O", str(src), "-o", str(out)], check=True)
    return str(out)

def words(s): return [x for x in re.findall(r"[a-z0-9£$€]+(?:\.[0-9]+)?", s.lower()) if len(x) > 1]

def lines(binp, png):
    r = subprocess.run([binp, str(png)], capture_output=True, text=True, check=True).stdout
    return sorted((int(a), int(b), c) for a, b, c in (l.split("\t", 2) for l in r.splitlines() if l.count("\t") >= 2))

def main(cdir):
    d = pathlib.Path(cdir); C, claims = load(d); binp = ocr_bin()
    steps = {s["n"]: s for s in C.get("steps", [])}; cache, out = {}, {}
    for c in claims:
        st = steps.get(c.get("step"))
        if not st or not st.get("screenshot") or not c.get("evidence") or c.get("evidence_type") == "screenshot": continue
        png = d / st["screenshot"]
        if png not in cache: cache[png] = lines(binp, png)
        rows, qw = cache[png], words(c["evidence"])
        if not qw: continue
        best = (0, None, 0)
        for i in range(len(rows)):
            for k in range(1, 6):
                win = rows[i:i + k]
                if win[-1][0] - win[0][0] > 220: break
                ww = set(words(" ".join(r[2] for r in win)))
                cov = sum(x in ww for x in qw) / len(qw)
                if cov - 0.01 * k > best[0]: best = (cov - 0.01 * k, win, cov)
        _, win, cov = best
        if not win or cov < 0.7: print(f'{c.get("id")}: not found in the screenshot (coverage {cov:.0%}); no crop'); continue
        y = max(0, win[0][0] - 120)
        with tempfile.TemporaryDirectory() as t:
            band = pathlib.Path(t) / "band.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-vf", f"crop=iw:{BAND}:0:{y}", "-frames:v", "1", str(band)], check=True)
            ow = set(words(" ".join(r[2] for r in lines(binp, band))))
        re_ = sum(x in ow for x in qw) / len(qw)
        if re_ < 0.7: print(f'{c.get("id")}: crop didn\'t confirm (re-OCR {re_:.0%}); no crop'); continue
        out[c["id"]] = {"step": st["n"], "y": y, "h": BAND, "coverage": round(cov, 2), "reocr": round(re_, 2)}
        print(f'{c.get("id")}: crop at y={y} (coverage {cov:.0%}, re-OCR {re_:.0%})')
    (d / "crops.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"{len(out)} crops located -> {d / 'crops.json'}")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
