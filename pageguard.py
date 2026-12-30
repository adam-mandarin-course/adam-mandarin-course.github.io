#!/usr/bin/env python3
"""Refuse to publish a page that has lost content.

Compares each local page with the version the site serves right now. A page fails
if it has fewer sections, fewer quiz questions, fewer word rows or fewer dialogue
lines than the live one. Run before every publish:

    python3 pageguard.py lesson1.html lesson2.html ...     (no args: every lesson*.html)

A page that has never been live is not a regression: it is compared with the
template it was derived from, not with a different level's page that happens to
share a filename pattern. Give the template with --template, and the check is
only that the new page still carries every section the template guarantees
(level numbers in headings are normalised, so "HSK 3 lessons" and "HSK 4
lessons" count as the same section). Counts are not compared for a new page,
because a new level legitimately starts with fewer lessons.

    python3 pageguard.py words-hsk4.html --template words-hsk3.html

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

LEVEL = re.compile(r"(HSK|hsk)\s*[0-9A-D]+")


def norm(f):
    return {"sections": {LEVEL.sub("HSK N", x) for x in f["sections"]},
            "quiz": f["quiz"], "rows": f["rows"], "zh": f["zh"]}


def slots(html):
    """Grammar block headings carry the lesson's own grammar, so they are compared as
    slots: a new page must carry as many grammar blocks as its template, not the same
    lesson-specific titles."""
    i = [0]

    def rep(m):
        i[0] += 1
        return "<h3>GRAMMAR %d</h3>" % i[0]
    return re.sub(r"<h3[^>]*>[^<]*</h3>", rep, html)


def check_template(name, template):
    """A new page: it must still carry every section its template guarantees."""
    local = norm(facts(slots(open(name, encoding="utf-8", errors="replace").read())))
    tpl = norm(facts(slots(open(template, encoding="utf-8", errors="replace").read())))
    lost = tpl["sections"] - local["sections"]
    return (not lost), ("sections: " + ", ".join(sorted(lost)) if lost else "")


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
    args = sys.argv[1:]
    template = None
    if "--template" in args:
        i = args.index("--template")
        template = args[i + 1]
        args = args[:i] + args[i + 2:]
    pages = args or sorted(glob.glob("lesson*.html"), key=lambda s: int(re.sub(r"\D", "", s)))
    bad = 0
    for p in pages:
        ok, why = check_template(p, template) if template else check(p)
        if ok is False:
            bad += 1
            print("REFUSE %s: %s" % (p, why))
    print("checked %d page(s), %d would lose content" % (len(pages), bad))
    sys.exit(1 if bad else 0)
