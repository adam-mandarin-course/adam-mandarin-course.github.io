#!/usr/bin/env python3
"""Regenerate sizes.json for the Taiyang course site.

The app sizes every file it is about to download from sizes.json. A file that is
missing from sizes.json is counted at 500 KB, so a stale sizes.json makes the
Update screen show a download many times its real size (that is what produced
"1 GB" for a 306 MB update).

Run this after every publish that changes lessons.json, and commit the result:

    python3 gen-sizes.py            # writes ./sizes.json
    git add sizes.json && git commit -m "sizes.json: regenerated for vNNN"

It reads the public GitHub trees of both repos, so it needs no token and no
checkout. The media repo is served under /adam-mandarin-media/ on the same host,
so its files are keyed with that prefix.
"""
import json
import sys
import urllib.request

OWNER = "adam-mandarin-course"
SITE_REPO = "adam-mandarin-course.github.io"
MEDIA_REPO = "adam-mandarin-media"
MEDIA_PREFIX = "adam-mandarin-media/"
BRANCH = "main"
OUT = "sizes.json"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "taiyang-sizes"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def tree(repo):
    url = "https://api.github.com/repos/%s/%s/git/trees/%s?recursive=1" % (OWNER, repo, BRANCH)
    d = get_json(url)
    if d.get("truncated"):
        sys.exit("tree listing for %s was truncated; refusing to write a partial sizes.json" % repo)
    return {t["path"]: t["size"] for t in d["tree"] if t.get("type") == "blob" and t.get("size", 0) > 0}


def main():
    sizes = dict(tree(SITE_REPO))
    for path, size in tree(MEDIA_REPO).items():
        sizes[MEDIA_PREFIX + path] = size

    manifest = get_json("https://%s.github.io/lessons.json" % OWNER)
    names = []
    for key in ("videos", "assets"):
        for p in manifest.get(key) or []:
            names.append(p[1:])  # the app strips the leading slash before looking a name up
    for p in manifest.get("pages") or []:
        names.append("index.html" if p == "/" else p[1:])

    # A name that still starts with "/" after the strip (a "//x.html" entry) is
    # looked up verbatim, so give it its own key.
    for name in list(names):
        if name.startswith("/") and name not in sizes and name.lstrip("/") in sizes:
            sizes[name] = sizes[name.lstrip("/")]

    missing = sorted({n for n in names if n not in sizes})
    with open(OUT, "w") as f:
        json.dump(sizes, f, separators=(",", ":"), sort_keys=True)

    print("v%s: %d entries, %.1f MB total" % (manifest.get("v"), len(sizes), sum(sizes.values()) / 1e6))
    if missing:
        print("MANIFEST NAMES WITH NO SIZE (%d): %s" % (len(missing), ", ".join(missing[:20])), file=sys.stderr)
        return 1
    print("every manifest name sized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
