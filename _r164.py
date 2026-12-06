#!/usr/bin/env python3
"""Render the r164 pair clips: slow (-15%) then natural, 0.45s gap, 0.35s tail."""
import re, os, sys, json, subprocess, glob
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
pat = re.compile(r'([A-Za-z0-9_\-]+\.mp3)')
ref = set()
for f in glob.glob('lesson*.html') + ['index.html']:
    ref |= set(pat.findall(open(f, encoding='utf-8').read()))

story = sorted(n for n in ref if re.match(r'l\d+_s\d+_r\d+\.mp3$', n))
word = sorted(n for n in ref if re.match(r'ttw_[\w\-]+?(?:_r\d+)?\.mp3$', n) or re.match(r'tt_\d+\.mp3$', n))
targets = story + word

def newname(n):
    if re.search(r'_r\d+\.mp3$', n):
        return re.sub(r'_r\d+\.mp3$', '_r164.mp3', n)
    return n[:-4] + '_r164.mp3'

names = {n: newname(n) for n in targets}
missing = [n for n in targets if not os.path.isfile(n)]
if missing:
    print('MISSING', len(missing), missing[:5]); sys.exit(1)
# several old names can map to one new name (byte-identical duplicates): render once
src = {}
for n in targets:
    src.setdefault(names[n], n)
todo = [k for k in src if not os.path.isfile(k)]
print('targets', len(targets), 'unique outputs', len(src), 'to render', len(todo), flush=True)

FILT = ("[0:a]asplit=2[x][y];[x]atempo=0.85,apad=pad_dur=0.45[s];"
        "[y]apad=pad_dur=0.35[n];[s][n]concat=n=2:v=0:a=1[o]")

def one(out):
    n = src[out]
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', n, '-filter_complex', FILT,
                        '-map', '[o]', '-q:a', '0', '-y', out],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return (n, r.stderr.strip()[:200])
    return None

errs = []
done = 0
with ThreadPoolExecutor(max_workers=8) as ex:
    for res in ex.map(one, todo):
        done += 1
        if res:
            errs.append(res)
        if done % 250 == 0:
            print('  rendered', done, flush=True)
print('errors', len(errs), errs[:3], flush=True)
json.dump(names, open('/tmp/r164_names.json', 'w'))
print('done', len(todo), flush=True)
