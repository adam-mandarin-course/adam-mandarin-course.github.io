#!/usr/bin/env python3
"""Give Ting Ting the same slow-then-natural word audio, and add lesson 2's video."""
import re, os, json, subprocess, glob
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

FILT = ("[0:a]asplit=2[x][y];[x]atempo=0.85,apad=pad_dur=0.45[s];"
        "[y]apad=pad_dur=0.35[n];[s][n]concat=n=2:v=0:a=1[o]")

def newname(n):
    if re.search(r'_r\d+\.mp3$', n):
        return re.sub(r'_r\d+\.mp3$', '_r164.mp3', n)
    return n[:-4] + '_r164.mp3'

tt = json.load(open('tt-v3.json'))
raw = open('tt-v3.json', encoding='utf-8').read()
PAT = r'((?:tex_)?(?:tt|ttw)_\d+(?:_r\d+)?\.mp3)'
clips = sorted(set(re.findall(r'"' + PAT + r'"', raw)))
print('ting ting clips:', len(clips))
ren = {n: newname(n) for n in clips}

todo = {}
for n, nn in ren.items():
    if os.path.isfile(nn) or not os.path.isfile(n):
        continue
    todo[nn] = n
print('to render:', len(todo))

def one(item):
    out, src = item
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-filter_complex', FILT,
                        '-map', '[o]', '-q:a', '0', '-y', out], capture_output=True, text=True)
    return None if r.returncode == 0 else (src, r.stderr[:120])

errs = []
done = 0
with ThreadPoolExecutor(max_workers=8) as ex:
    for res in ex.map(one, todo.items()):
        done += 1
        if res:
            errs.append(res)
        if done % 400 == 0:
            print('  rendered', done, flush=True)
print('errors', len(errs), errs[:2])

# rewrite tt-v3.json in place, names only, everything else untouched
def sub(m):
    n = m.group(1)
    return '"' + ren.get(n, n) + '"'
out = re.sub(r'"' + PAT + r'"', sub, raw)
open('tt-v3.json', 'w', encoding='utf-8').write(out)
check = json.load(open('tt-v3.json'))
print('tt-v3 keys kept:', list(check.keys()), 'levels', len(check.get('levels', [])))
missing = [n for n in set(re.findall(r'"([^"]+\.mp3)"', out)) if not os.path.isfile(n)]
print('missing after rewrite:', len(missing), missing[:3])

# lesson 2 now has its rebuilt video
p = open('lesson2.html', encoding='utf-8').read()
if 'lesson02-s3.mp4' not in p:
    open('lesson2.html', 'w', encoding='utf-8').write(p.replace('lesson02-s2.mp4', 'lesson02-s3.mp4'))
print('lesson2 uses s3:', 'lesson02-s3.mp4' in open('lesson2.html', encoding='utf-8').read())
