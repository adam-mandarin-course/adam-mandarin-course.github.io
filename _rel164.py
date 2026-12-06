#!/usr/bin/env python3
"""Rewire the course for v164: pair clips, rebuilt videos, new manifests."""
import re, os, json, glob, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                 '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip() or 0)

PAGES = sorted(glob.glob('lesson*.html')) + ['index.html']
STORY = re.compile(r'^l\d+_s\d+_r\d+\.mp3$')
WORD = re.compile(r'^(ttw_[\w\-]+?(?:_r\d+)?|tt_\d+)\.mp3$')

def newname(n):
    if re.search(r'_r\d+\.mp3$', n):
        return re.sub(r'_r\d+\.mp3$', '_r164.mp3', n)
    return n[:-4] + '_r164.mp3'

# 1. build the clip rename map from what the pages reference
refs = set()
for f in PAGES:
    refs |= set(re.findall(r'([A-Za-z0-9_\-]+\.mp3)', open(f, encoding='utf-8').read()))
ren = {}
for n in sorted(refs):
    if STORY.match(n) or WORD.match(n):
        nn = newname(n)
        if os.path.isfile(nn):
            ren[n] = nn
print('clips to rewire:', len(ren))

# 2. videos: use the rebuilt file where it exists
vid = {}
for L in range(1, 56):
    old = 'lesson%02d-s2.mp4' % L
    new = 'lesson%02d-s3.mp4' % L
    if os.path.isfile(new) and dur(new) > dur(old) * 1.3:
        vid[old] = new
print('videos rewired:', len(vid))

# 3. rewrite the pages in one pass per file
pat = re.compile(r'([A-Za-z0-9_\-]+\.(?:mp3|mp4))')
changed = []
for f in PAGES:
    s = open(f, encoding='utf-8').read()
    def sub(m):
        n = m.group(1)
        return ren.get(n) or vid.get(n) or n
    s2 = pat.sub(sub, s)
    if s2 != s:
        open(f, 'w', encoding='utf-8').write(s2)
        changed.append(f)
print('pages changed:', len(changed))

# 4. which old files are now unreferenced anywhere?
alltext = ''
for f in PAGES + [g for g in glob.glob('*.json')]:
    alltext += open(f, encoding='utf-8', errors='ignore').read()
dead = [n for n in ren if n not in alltext]
print('old clips unreferenced:', len(dead))
dead_vids = [n for n in vid if n not in alltext]
print('old videos unreferenced:', len(dead_vids))

# 5. sizes.json
sizes = json.load(open('sizes.json'))
for n in dead + dead_vids:
    sizes.pop(n, None)
for n in list(ren.values()) + list(vid.values()):
    if os.path.isfile(n):
        sizes[n] = os.path.getsize(n)
json.dump(sizes, open('sizes.json', 'w'), indent=0, sort_keys=True)
print('sizes entries:', len(sizes))

# 6. lessons.json
les = json.load(open('lessons.json'))
les['v'] = 164
les['videos'] = ['/' + (vid.get(v.lstrip('/'), v.lstrip('/'))) for v in les['videos']]
assets = []
for a in les['assets']:
    n = a.lstrip('/')
    assets.append('/' + (ren.get(n) or n))
for n in list(ren.values()) + list(vid.values()):
    if '/' + n not in assets:
        assets.append('/' + n)
les['assets'] = [a for a in assets if not (a.lstrip('/') in dead + dead_vids)]
json.dump(les, open('lessons.json', 'w'), indent=0)


# 7. updates/164.json
files = {}
for n in list(ren.values()) + list(vid.values()) + changed:
    if os.path.isfile(n):
        files[n] = os.path.getsize(n)
upd = {'v': 164, 'files': files, 'del': sorted(set(dead + dead_vids))}
json.dump(upd, open('updates/164.json', 'w'), separators=(',', ':'))
print('update files:', len(files), 'del:', len(upd['del']),
      'size %.1f MB' % (sum(files.values()) / 1e6))

# 8. delete the dead files from the tree
for n in dead + dead_vids:
    try:
        os.remove(n)
    except Exception:
        pass
print('removed dead files:', len(dead) + len(dead_vids))
