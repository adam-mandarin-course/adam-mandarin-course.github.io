#!/usr/bin/env python3
"""Build the v164 lesson videos: every card held for its slow + natural pair.

For each lesson: find the cards in the current video, reuse each card's own
frame, and re-time it to its line's pair clip. Audio is the concatenated pair
clips, so the card text appears exactly when its voice starts.

Usage: python3 _v164b.py 1 2 3   |   python3 _v164b.py all   |   --skip-done
"""
import re, os, sys, json, glob, subprocess, shutil
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
HEADER_HOLD = 2.2
STRIP = (0, 360, 720, 588)
SMALL = (360, 114)
LOG = open('/tmp/v164b.log', 'a', buffering=1)

def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True); LOG.write(s + '\n')

def run(a):
    return subprocess.run(a, capture_output=True, text=True)

def dur(p):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).stdout.strip() or 0)

def af_list(html):
    m = re.search(r'var AF=window\.AF=\[(.*?)\]', html, re.S) or re.search(r'AF=\[(.*?)\]', html, re.S)
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []

def parse_page(L):
    html = open('lesson%d.html' % L, encoding='utf-8').read()
    i = html.find('id="sec-d"'); j = html.find('id="sec-w"')
    if i < 0 or j < 0 or j < i:
        return None
    body = html[i:j]
    af = af_list(html)
    items = []
    for m in re.finditer(r'<h3[^>]*>\s*(?:Story:\s*)?(.*?)</h3>|<div data-c="(\d+)"[^>]*class="tp row[^"]*"[^>]*>(.*?)</div>\s*(?=<div data-c|<h3|</div>)', body, re.S):
        if m.group(1) is not None:
            items.append(('header', None, None))
        else:
            dc = int(m.group(2))
            items.append(('line', dc, af[dc] if dc < len(af) else None))
    return items, af, html

def strip_sig(path):
    return Image.open(path).convert('L').crop(STRIP).resize(SMALL)

def dist(a, b):
    d = ImageChops.difference(a, b); h = d.histogram()
    return sum(v * c for v, c in enumerate(h)) / (SMALL[0] * SMALL[1])

def cream_frac(png):
    px = Image.open(png).convert('RGB').crop((150, 240, 570, 360)).resize((84, 24))
    d = list(px.getdata()); n = len(d)
    return sum(1 for r, g, b in d if abs(r - 246) < 12 and abs(g - 239) < 12 and abs(b - 223) < 14) / n

def cards_for(src, wd, nlines, nhead=1):
    fps = 3
    run(['ffmpeg', '-v', 'error', '-i', src, '-vf', 'fps=%d' % fps, os.path.join(wd, 'f%05d.png')])
    fs = sorted(glob.glob(os.path.join(wd, 'f*.png')))
    sigs = [strip_sig(f) for f in fs]
    diffs = [0.0] + [dist(sigs[i], sigs[i - 1]) for i in range(1, len(sigs))]
    cuts = []
    for i, d in enumerate(diffs):
        if d <= 0.8:
            continue
        w = diffs[max(0, i - 1):i + 2]
        if d < max(w) - 0.15:
            continue
        if cuts and (i - cuts[-1]) / fps < 0.5:
            if d > diffs[cuts[-1]]:
                cuts[-1] = i
            continue
        cuts.append(i)
    bounds = [0] + cuts + [len(fs)]
    segs = [(bounds[i] / fps, bounds[i + 1] / fps) for i in range(len(bounds) - 1)]
    segs = [s for s in segs if s[1] - s[0] > 0.25]
    forced = set()
    for _ in range(20):
        pngs = []
        for k, (a, b) in enumerate(segs):
            p = os.path.join(wd, 'c%03d.png' % k)
            if not os.path.isfile(p):
                i = min(int(((a + b) / 2) * fps), len(fs) - 1)
                Image.open(fs[i]).convert('RGB').save(p)
            pngs.append(p)
        frac = [cream_frac(p) for p in pngs]
        # prefer the card count the page implies; the first card is the title card
        for k in (nhead, 1, 2, 3):
            if k < 0 or len(segs) != nlines + k:
                continue
            order = sorted(range(len(segs)), key=lambda i: (i != 0, -frac[i]))
            keep = set(order[:k]) if k else set()
            heads = [i in keep for i in range(len(segs))]
            for i in forced:
                if i < len(heads):
                    heads[i] = False
            if heads.count(False) == nlines:
                return segs, heads, pngs
        heads = [f > 0.4 for f in frac]
        heads[0] = True
        for i in forced:
            if i < len(heads):
                heads[i] = False
        nl = heads.count(False)
        if nl == nlines:
            return segs, heads, pngs
        if nl > nlines:
            best = None
            for k in range(len(segs) - 1):
                if heads[k] or heads[k + 1]:
                    continue
                i0 = min(int(((segs[k][0] + segs[k][1]) / 2) * fps), len(sigs) - 1)
                i1 = min(int(((segs[k + 1][0] + segs[k + 1][1]) / 2) * fps), len(sigs) - 1)
                d = dist(sigs[i0], sigs[i1])
                if best is None or d < best[0]:
                    best = (d, k)
            if not best:
                return segs, heads, pngs
            k = best[1]
            segs[k:k + 2] = [(segs[k][0], segs[k + 1][1])]
            for f in glob.glob(os.path.join(wd, 'c*.png')):
                os.remove(f)
        else:
            best = None
            for k, (a, b) in enumerate(segs):
                if heads[k]:
                    continue
                for i in range(max(1, int(a * fps) + 1), min(int(b * fps), len(diffs))):
                    if best is None or diffs[i] > best[0]:
                        best = (diffs[i], k, i / fps)
            if not best:
                return segs, heads, pngs
            _, k, t = best
            a, b = segs[k]
            if t - a < 0.5 or b - t < 0.5:
                return segs, heads, pngs
            segs[k:k + 1] = [(a, t), (t, b)]
            forced.add(k + 1)
            for f in glob.glob(os.path.join(wd, 'c*.png')):
                os.remove(f)
    return segs, heads, pngs

def build(L):
    src = 'lesson%02d-s2.mp4' % L
    out = 'lesson%02d-s3.mp4' % L
    if os.path.isfile(out) and os.path.getsize(out) > 100000:
        return {'L': L, 'skip': True, 'new_mb': round(os.path.getsize(out) / 1e6, 2), 'new_dur': round(dur(out), 1)}
    parsed = parse_page(L)
    if not parsed:
        return {'L': L, 'error': 'page parse failed'}
    items, af, html = parsed
    lines = [it for it in items if it[0] == 'line']
    wd = '/tmp/v164b/%d' % L
    shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    segs, heads, pngs = cards_for(src, wd, len(lines), len(items) - len(lines))
    if heads.count(False) != len(lines):
        return {'L': L, 'error': 'cards %d lines %d' % (heads.count(False), len(lines))}
    li = 0
    plan = []
    for k, (a, b) in enumerate(segs):
        if heads[k]:
            plan.append({'png': pngs[k], 'clip': None, 'hold': HEADER_HOLD})
        else:
            kind, dc, clip = lines[li]; li += 1
            if clip:
                new = re.sub(r'_r\d+\.mp3$', '_r164.mp3', clip) if re.search(r'_r\d+\.mp3$', clip) else clip[:-4] + '_r164.mp3'
                if os.path.isfile(new):
                    clip = new
            if not clip or not os.path.isfile(clip):
                return {'L': L, 'error': 'missing clip %r' % (clip,)}
            plan.append({'png': pngs[k], 'clip': clip, 'hold': dur(clip), 'dc': dc})
    sil = os.path.join(wd, 'sil.mp3')
    run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(HEADER_HOLD), '-q:a', '2', '-y', sil])
    alist = os.path.join(wd, 'a.txt')
    with open(alist, 'w') as f:
        for c in plan:
            f.write("file '%s'\n" % os.path.abspath(c['clip'] or sil))
    aud = os.path.join(wd, 'audio.mp3')
    r = run(['ffmpeg', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', alist, '-c:a', 'libmp3lame', '-q:a', '2', '-y', aud])
    if r.returncode:
        return {'L': L, 'error': 'audio: ' + r.stderr[:150]}
    cmd = ['ffmpeg', '-v', 'error']
    for c in plan:
        cmd += ['-loop', '1', '-t', '%.3f' % c['hold'], '-i', c['png']]
    cmd += ['-i', aud]
    parts = ''.join('[%d:v]fps=8,format=yuv420p[v%d];' % (i, i) for i in range(len(plan)))
    parts += ''.join('[v%d]' % i for i in range(len(plan))) + 'concat=n=%d:v=1:a=0[vo]' % len(plan)
    cmd += ['-filter_complex', parts, '-map', '[vo]', '-map', '%d:a' % len(plan),
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-c:a', 'aac', '-b:a', '64k',
            '-ar', '24000', '-ac', '1', '-movflags', '+faststart', '-shortest', '-y', out]
    r = run(cmd)
    if r.returncode:
        return {'L': L, 'error': 'encode: ' + r.stderr[-300:]}
    info = {'L': L, 'cards': len(plan), 'lines': len(lines), 'headers': len(plan) - len(lines),
            'old_dur': round(dur(src), 1), 'new_dur': round(dur(out), 1),
            'old_mb': round(os.path.getsize(src) / 1e6, 2), 'new_mb': round(os.path.getsize(out) / 1e6, 2)}
    shutil.rmtree(wd, ignore_errors=True)
    return info

if __name__ == '__main__':
    args = sys.argv[1:]
    todo = list(range(1, 56)) if (args[:1] == ['all'] or '--skip-done' in args) else [int(a) for a in args if a.isdigit()]
    ok = bad = skip = 0
    for L in todo:
        try:
            r = build(L)
        except Exception as e:
            r = {'L': L, 'error': repr(e)[:160]}
        if r.get('skip'):
            skip += 1; log('L%-2d skip (already built) %.1fs %.1f MB' % (L, r['new_dur'], r['new_mb']))
        elif 'error' in r:
            bad += 1; log('L%-2d ERROR %s' % (L, r['error']))
        else:
            ok += 1; log('L%-2d %2d cards (%d lines) %5.1fs -> %5.1fs  %4.1f -> %4.1f MB' % (
                L, r['cards'], r['lines'], r['old_dur'], r['new_dur'], r['old_mb'], r['new_mb']))
    log('done ok=%d skip=%d bad=%d' % (ok, skip, bad))
