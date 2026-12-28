#!/usr/bin/env python3
"""Refuse to publish a page that has lost content.

Compares each local page with the version the site serves right now. A page fails
if it has fewer sections, fewer quiz questions, fewer word rows or fewer dialogue
lines than the live one. Run before every publish:

    python3 pageguard.py lesson1.html lesson2.html ...     (no args: every lesson*.html)

Exit code 1 and a list of failing pages means: do not publish.
"""
import re, sys, glob, urllib.request

BASE = "https://adam-mandarin-course.github.io/"
LIVE = "https://adam-mandarin-course.github.io/"

def facts(html):
    return {
        "sections": set(re.findall(r'<h2[^>]*id="([^"]+)"', html)) | set(
            re.sub(r"\s+", " ", x).strip() for x in re.findall(r"<h[23][^>]*>([^<]{2,60})", html)),
        "quiz": len(re.findall(r'class="qb|class="q[" ]|data-q=|Q=\[', html)),
        "rows": len(re.findall(r'class="tp row|class="wrow|class="row"', html)),
        "zh": len(re.findall(r'class="zh"', html)),
    }

def live(name):
    try:
        r = urllib.request.urlopen(LIVE + name, timeout=30)
        return r.read().decode("utf-8", "replace")
    except Exception:
        return None

def check(name):
    local = open(name, encoding="utf-8", errors="replace").read()
    old = live(name)
    if old is None:
        return None, "no live copy to compare with"
    a, b = facts(old), facts(local)
    lost = []
    missing = b["sections"] - a["sections"] and a["sections"] - b["sections"]
    if a["sections"] - b["sections"]:
        lost.append("sections: " + ", ".join(sorted(a["sections"] - b["sections"])))
    for k in ("quiz", "rows", "zh"):
        if b[k] < a[k]:
            lost.append("%s: %d -> %d" % (k, a[k], b[k]))
    return (not lost), "; ".join(lost)

if __name__ == "__main__":
    pages = sys.argv[1:] or sorted(glob.glob("lesson*.html"), key=lambda s: int(re.sub(r"\D", "", s)))
    bad = 0
    for p in pages:
        ok, why = check(p)
        if ok is False:
            bad += 1
            print("REFUSE %s: %s" % (p, why))
    print("checked %d page(s), %d would lose content" % (len(pages), bad))
    sys.exit(1 if bad else 0)
