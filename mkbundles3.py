#!/usr/bin/env python3
"""Pack the course media append-only: an existing pack is never rebuilt or renamed.

mkbundles2.py re-slices the 8 MB chunks over the whole file list on every release, so adding
one lesson renamed 56 shared packs and made the app re-download 579 MB for 4 MB of new audio.
This version keeps every pack in the previous index exactly as it is and packs only the files
that index does not already cover, so a lesson release adds one or two packs and renames none.
"""
import json, os, re, sys, zipfile, hashlib, subprocess, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
REPO = "adam-mandarin-course/adam-mandarin-course.github.io"
TAG = "packs"
BASE = "https://github.com/%s/releases/download/%s/" % (REPO, TAG)
CHUNK = 8 * 1024 * 1024

sizes = json.load(open('sizes.json'))
if 'files' in sizes:
    sizes = sizes['files']
les = json.load(open('lessons.json'))
prev = json.load(open('bundles.json', encoding='utf-8'))
prev_packs = prev.get('bundles') or []

def lesson_of(name):
    m = re.match(r'lesson(\d+)-s[23]\.mp4$', name) or re.match(r'l(\d+)_s\d+_r\d+\.mp3$', name) \
        or re.match(r'qz(\d+)[a-z]*_[pl]\d+[^/]*\.(mp3|webp)$', name) or re.match(r'qz(\d+)[a-z]*_w\d+[^/]*\.mp3$', name)
    if m:
        return int(m.group(1))
    if re.match(r'lesson\d+\.html$', name):
        return int(re.match(r'lesson(\d+)\.html$', name).group(1))
    m = re.match(r'b(\d)-(\d+)\.html$', name) or re.match(r'bk(\d)-(\d+)-', name)
    if m:
        return int(m.group(1)) * 100 + int(m.group(2))
    return None

def wanted(name):
    if name.startswith(('updates/', 'voice/')):
        return False
    if name in ('bundles.json', 'sizes.json', 'lessons.json',
                'REMOVED-RENDERS.txt', 'BUILD.md', 'README.md'):
        return False
    return os.path.isfile(name)

all_files = sorted(n for n in sizes if wanted(n))
allset = set(all_files)

# Keep every previous pack, untouched, unless a file it holds that the manifest still needs
# has gone. A pack is a zip: if a member was deleted from the site and nothing references it
# any more, the pack's old bytes still contain it and the name still resolves, so the pack is
# not stale. Rebuilding it would rename it and cost the phone a full re-download for nothing.
referenced = set()
for _k in ('pages', 'videos', 'assets'):
    for _n in les.get(_k, []):
        referenced.add(_n.lstrip('/'))

kept = []
covered = set()
out = os.path.join(ROOT, 'packs')
os.makedirs(out, exist_ok=True)
for p in prev_packs:
    files = p.get('files') or []
    if not files:
        continue
    gone = [f for f in files if f not in allset]
    if any(f in referenced for f in gone):
        continue                      # the manifest still needs a file it holds and it is gone
    path = os.path.join(out, p['f'])
    if os.path.exists(path):
        kept.append(p); covered.update(files); continue
    if gone:
        # the pack is not here to verify and cannot be rebuilt byte for byte: keep the record
        kept.append(p); covered.update(files); continue
    # Pack file missing locally: rebuild it from the recorded file list and keep the name only
    # if the bytes still hash to the recorded value, so no live pack name ever changes silently.
    tmp = os.path.join(out, '_verify.zip')
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as z:
        for n in files:
            z.write(n, n)
    if hashlib.sha256(open(tmp, 'rb').read()).hexdigest() == p.get('h'):
        os.replace(tmp, path); kept.append(p); covered.update(files)
    else:
        os.remove(tmp)

uncovered = [f for f in all_files if f not in covered]

def pack(chunk, tag):
    tmp = os.path.join(out, '_tmp.zip')
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as z:
        for n in chunk:
            z.write(n, n)
    h = hashlib.sha256(open(tmp, 'rb').read()).hexdigest()
    idx = 1
    while True:
        fname = 'b-%s-%d-%s.zip' % (tag, idx, h[:8])
        if not any(b['f'] == fname for b in kept + new_packs):
            break
        idx += 1
    os.replace(tmp, os.path.join(out, fname))
    return {'f': fname, 'n': os.path.getsize(os.path.join(out, fname)), 'h': h, 'files': chunk}

new_packs = []
groups = {}
for f in uncovered:
    L = lesson_of(f)
    groups.setdefault(L if L else 0, []).append(f)
for key in sorted(groups):
    tag = 'lesson%02d' % key if key else 'shared'
    cur, cursz = [], 0
    for f in groups[key]:
        s = os.path.getsize(f)
        if s > CHUNK:
            if cur:
                new_packs.append(pack(cur, tag)); cur, cursz = [], 0
            new_packs.append(pack([f], tag)); continue
        if cursz + s > CHUNK:
            new_packs.append(pack(cur, tag)); cur, cursz = [], 0
        cur.append(f); cursz += s
    if cur:
        new_packs.append(pack(cur, tag))

bundles = kept + new_packs
index = {'v': les['v'], 'base': BASE, 'bundles': bundles}
json.dump(index, open('bundles.json', 'w'), separators=(',', ':'))
tot = sum(b['n'] for b in bundles)
print('%d packs (%d kept, %d new), %.1f MB, %d files, index %.0f KB' % (
    len(bundles), len(kept), len(new_packs), tot / 1e6, sum(len(b['files']) for b in bundles),
    os.path.getsize('bundles.json') / 1e3))
print('new packs:', [(b['f'], round(b['n'] / 1e6, 2), len(b['files'])) for b in new_packs])
