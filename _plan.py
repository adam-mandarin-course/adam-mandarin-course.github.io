#!/usr/bin/env python3
"""Work out the card -> page line plan for one lesson video.

Cards are found from the text strip (bottom of the frame), where every card
change is a large change and nothing else moves. Header cards are recognised by
the cream title box. If the count still does not match the page, segments are
repaired (merge near-identical neighbours, or split the segment with the
biggest internal change) until it does.
"""
import re, os, sys, json, glob, subprocess, shutil
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
FPS = 12
STRIP = (0, 360, 720, 588)          # text area of a card
SMALL = (360, 114)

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

def frames(video, wd, fps=5):
    for f in glob.glob(os.path.join(wd, 'f*.jpg')):
        os.remove(f)
    run(['ffmpeg', '-v', 'error', '-i', video, '-vf', 'fps=%d' % fps, '-q:v', '2', os.path.join(wd, 'f%05d.jpg')])
    return sorted(glob.glob(os.path.join(wd, 'f*.jpg')))

def strip_sig(path):
    im = Image.open(path).convert('L').crop(STRIP).resize(SMALL)
    return im

def dist(a, b):
    d = ImageChops.difference(a, b); h = d.histogram()
    return sum(v * c for v, c in enumerate(h)) / (SMALL[0] * SMALL[1])

def detect(video, wd, fps=5):
    fs = frames(video, wd, fps)
    sigs = [strip_sig(f) for f in fs]
    diffs = [0.0] + [dist(sigs[i], sigs[i - 1]) for i in range(1, len(sigs))]
    cuts = []
    for i, d in enumerate(diffs):
        if d <= 0.8:
            continue
        w = diffs[max(0, i - 1):i + 2]
        if d < max(w) - 0.2:
            continue
        if cuts and (i - cuts[-1]) / fps < 0.6:
            if d > diffs[cuts[-1]]:
                cuts[-1] = i
            continue
        cuts.append(i)
    bounds = [0] + cuts + [len(fs)]
    segs = [(bounds[i] / fps, bounds[i + 1] / fps) for i in range(len(bounds) - 1)]
    return [s for s in segs if s[1] - s[0] > 0.4], fs, sigs, diffs, fps

def mid_sig(sigs, fps, a, b):
    k = int(((a + b) / 2) * fps)
    return sigs[min(k, len(sigs) - 1)]

def cream_frac(im):
    px = im.convert('RGB').crop((150, 240, 570, 360)).resize((84, 24))
    d = list(px.getdata()); n = len(d)
    return sum(1 for r, g, b in d if abs(r - 246) < 12 and abs(g - 239) < 12 and abs(b - 223) < 14) / n

def plan(L):
    src = 'lesson%02d-s2.mp4' % L
    items, af, html = parse_page(L)
    lines = [it for it in items if it[0] == 'line']
    wd = '/tmp/plan/%d' % L
    shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    segs, fs, sigs, diffs, fps = detect(src, wd)
    for _ in range(12):
        heads = []
        for k, (a, b) in enumerate(segs):
            png = os.path.join(wd, 'c%03d.png' % k)
            if not os.path.isfile(png):
                run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % ((a + b) / 2), '-i', src, '-frames:v', '1', '-y', png])
            heads.append(cream_frac(Image.open(png)) > 0.4)
        nl = heads.count(False)
        if nl == len(lines):
            break
        if nl > len(lines):
            # merge the adjacent non-header pair that look most alike
            best = None
            for k in range(len(segs) - 1):
                if heads[k] or heads[k + 1]:
                    continue
                d = dist(mid_sig(sigs, fps, *segs[k]), mid_sig(sigs, fps, *segs[k + 1]))
                if best is None or d < best[0]:
                    best = (d, k)
            if not best:
                break
            k = best[1]
            segs[k:k + 2] = [(segs[k][0], segs[k + 1][1])]
            for f in glob.glob(os.path.join(wd, 'c*.png')):
                os.remove(f)
        else:
            # split the non-header segment with the biggest internal change
            best = None
            for k, (a, b) in enumerate(segs):
                if heads[k]:
                    continue
                i0 = int(a * fps) + 1; i1 = int(b * fps)
                for i in range(max(1, i0), min(i1, len(diffs))):
                    if best is None or diffs[i] > best[0]:
                        best = (diffs[i], k, i / fps)
            if not best:
                break
            _, k, t = best
            a, b = segs[k]
            if t - a < 0.5 or b - t < 0.5:
                break
            segs[k:k + 1] = [(a, t), (t, b)]
            for f in glob.glob(os.path.join(wd, 'c*.png')):
                os.remove(f)
    return {'L': L, 'segs': segs, 'nlines': len(lines), 'wd': wd}

if __name__ == '__main__':
    for a in sys.argv[1:]:
        L = int(a)
        r = plan(L)
        print('L%-2d segs %d lines %d %s' % (L, len(r['segs']), r['nlines'], 'check'))
