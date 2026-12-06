#!/usr/bin/env python3
"""v164 cleanup: drop replaced clips and videos, rebuild sizes/lessons/update."""
import re, os, json, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

PAGES = sorted(glob.glob('lesson*.html')) + ['index.html']
pages_txt = ''.join(open(f, encoding='utf-8').read() for f in PAGES)
other_txt = ''
for f in glob.glob('*.json'):
    if f in ('sizes.json', 'lessons.json', 'bundles.json', '3-lessons.json'):
        continue
    other_txt += open(f, encoding='utf-8', errors='ignore').read()
referenced = set(re.findall(r'([A-Za-z0-9_\-]+\.(?:mp3|mp4|webp|png|js))', pages_txt + other_txt))

dead = []
for f in os.listdir('.'):
    if not f.endswith('.mp3'):
        continue
    if f in referenced:
        continue
    if re.match(r'l\d+_s\d+_r(157|159|160)\.mp3$', f) or re.match(r'(ttw_[\w\-]+_r150|tt_\d+_r150)\.mp3$', f) \
       or re.match(r'(ttw_\d+|tt_\d+)\.mp3$', f):
        dead.append(f)
for f in os.listdir('.'):
    if f.endswith('.mp4') and re.match(r'lesson\d+-s2\.mp4$', f) and f not in referenced:
        dead.append(f)
print('dead files:', len(dead), 'mp3', sum(1 for d in dead if d.endswith('.mp3')),
      'mp4', sum(1 for d in dead if d.endswith('.mp4')))

sizes = json.load(open('sizes.json'))
for f in dead:
    sizes.pop(f, None)
    try:
        os.remove(f)
    except Exception:
        pass

# only files the course actually uses belong in sizes and in the packs
KEEP = ('.mp3', '.mp4', '.webp', '.png', '.js', '.ico', '.html', '.json')
skip = {'sizes.json', 'lessons.json', 'bundles.json'}
for f in os.listdir('.'):
    if not os.path.isfile(f) or f in skip:
        continue
    if f.startswith('_') or f.endswith('.py') or f.endswith('.md') or f.endswith('.txt'):
        continue
    if f.endswith(KEEP) and (f in referenced or f.endswith(('.html', '.json', '.js', '.ico', '.png'))):
        sizes[f] = os.path.getsize(f)
pruned = 0
for f in os.listdir('.'):
    if f.endswith('.mp3') and f not in referenced and os.path.isfile(f):
        try:
            os.remove(f); sizes.pop(f, None); pruned += 1
        except Exception:
            pass
print('pruned unreferenced media:', pruned)
json.dump(sizes, open('sizes.json', 'w'), indent=0, sort_keys=True)
print('sizes entries:', len(sizes))

les = json.load(open('lessons.json'))
les['v'] = 164
les['videos'] = sorted('/' + v for v in os.listdir('.') if re.match(r'lesson\d+-s[23]\.mp4$', v))
pages = sorted('/' + v for v in os.listdir('.') if v.endswith('.html')) + ['/', '/app.js']
seen = []
for p in pages:
    if p not in seen:
        seen.append(p)
les['pages'] = seen
assets = []
for k in sorted(sizes):
    if k.endswith(('.mp4', '.html')) or k in ('app.js',):
        continue
    assets.append('/' + k)
les['assets'] = assets
json.dump(les, open('lessons.json', 'w'), indent=0)
print('lessons: videos', len(les['videos']), 'pages', len(les['pages']), 'assets', len(les['assets']))

# update payload: the clips and videos that are new, plus changed pages
upd = json.load(open('updates/164.json'))
files = upd['files']
for k in list(files):
    if not os.path.isfile(k):
        del files[k]
for f in glob.glob('lesson*-s3.mp4') + glob.glob('*_r164.mp3') + PAGES:
    files[f] = os.path.getsize(f)
upd['del'] = sorted(set(upd.get('del', []) + dead))
json.dump(upd, open('updates/164.json', 'w'), separators=(',', ':'))
print('update: files', len(files), 'del', len(upd['del']), 'bytes %.1f MB' % (sum(files.values()) / 1e6))
