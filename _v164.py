#!/usr/bin/env python3
"""Rebuild a lesson video so every card holds for its slow + natural pair.

Cards are reused pixel-for-pixel from the existing video; only the timing and
the soundtrack change. Usage: python3 _v164.py 1 [2 ...]  |  python3 _v164.py all
"""
import re, os, sys, json, glob, subprocess, shutil, statistics
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
FPS = 12
HEADER_HOLD = 2.2
TMP = '/tmp/v164'

def run(a, **kw):
    return subprocess.run(a, capture_output=True, text=True, **kw)

def dur(p):
    r = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p])
    return float(r.stdout.strip() or 0)

def af_list(html):
    m = re.search(r'var AF=window\.AF=\[(.*?)\]', html, re.S)
    if not m:
        m = re.search(r'AF=\[(.*?)\]', html, re.S)
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []

def parse_page(L):
    html = open('lesson%d.html' % L, encoding='utf-8').read()
    i = html.find('id="sec-d"')
    j = html.find('id="sec-w"')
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
            clip = af[dc] if dc < len(af) else None
            items.append(('line', dc, clip))
    return items, af, html

def segments(video, workdir):
    for f in glob.glob(os.path.join(workdir, 'f*.jpg')):
        os.remove(f)
    r = run(['ffmpeg', '-v', 'error', '-i', video, '-vf', 'fps=5', '-q:v', '3', os.path.join(workdir, 'f%05d.jpg')])
    fs = sorted(glob.glob(os.path.join(workdir, 'f*.jpg')))
    if not fs:
        return []
    small = [Image.open(f).convert('L').resize((180, 147)) for f in fs]
    diffs = [0.0]
    for i in range(1, len(small)):
        d = ImageChops.difference(small[i], small[i - 1])
        h = d.histogram()
        diffs.append(sum(v * c for v, c in enumerate(h)) / (180 * 147))
    cuts = []
    for i, d in enumerate(diffs):
        if d <= 0.7:
            continue
        w = diffs[max(0, i - 1):i + 2]
        if d < max(w) - 0.15:      # keep only the peak of a transition
            continue
        if cuts and (i - cuts[-1]) / 5.0 < 0.7:
            if d > diffs[cuts[-1]]:
                cuts[-1] = i
            continue
        cuts.append(i)
    bounds = [0] + cuts + [len(fs)]
    segs = [(bounds[i] / 5.0, bounds[i + 1] / 5.0) for i in range(len(bounds) - 1)]
    return [s for s in segs if s[1] - s[0] > 0.4]

def cream_frac(im):
    px = im.convert('RGB').crop((150, 240, 570, 360)).resize((84, 24))
    d = list(px.getdata()); n = len(d)
    c = sum(1 for r, g, b in d if abs(r - 246) < 12 and abs(g - 239) < 12 and abs(b - 223) < 14)
    return c / n

def build(L):
    src = 'lesson%02d-s2.mp4' % L
    out = 'lesson%02d-s3.mp4' % L
    if not os.path.isfile(src):
        return {'L': L, 'error': 'no source video %s' % src}
    parsed = parse_page(L)
    if not parsed:
        return {'L': L, 'error': 'page parse failed'}
    items, af, html = parsed
    lines = [it for it in items if it[0] == 'line']
    wd = os.path.join(TMP, str(L))
    shutil.rmtree(wd, ignore_errors=True)
    os.makedirs(wd)
    segs = segments(src, wd)
    if not segs:
        return {'L': L, 'error': 'no segments'}
    cards = []
    for k, (a, b) in enumerate(segs):
        png = os.path.join(wd, 'c%03d.png' % k)
        run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % ((a + b) / 2), '-i', src, '-frames:v', '1', '-y', png])
        if not os.path.isfile(png):
            return {'L': L, 'error': 'frame extract failed at %.2f' % a}
        cards.append({'png': png, 't0': a, 't1': b, 'header': cream_frac(Image.open(png)) > 0.4})
    nline = sum(1 for c in cards if not c['header'])
    if nline != len(lines):
        return {'L': L, 'error': 'card/line count mismatch: %d line cards vs %d page lines' % (nline, len(lines))}

    li = 0
    for c in cards:
        if c['header']:
            c['clip'] = None; c['hold'] = HEADER_HOLD
        else:
            kind, dc, clip = lines[li]; li += 1
            if not clip or not os.path.isfile(clip):
                return {'L': L, 'error': 'missing clip %r for data-c %s' % (clip, dc)}
            c['clip'] = clip; c['hold'] = dur(clip); c['dc'] = dc

    # audio timeline
    aud = os.path.join(wd, 'audio.mp3')
    sil = os.path.join(wd, 'sil.mp3')
    run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(HEADER_HOLD), '-q:a', '2', '-y', sil])
    alist = os.path.join(wd, 'a.txt')
    with open(alist, 'w') as f:
        for c in cards:
            p = c['clip'] if c['clip'] else sil
            f.write("file '%s'\n" % os.path.abspath(p))
    r = run(['ffmpeg', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', alist, '-c:a', 'libmp3lame', '-q:a', '2', '-y', aud])
    if r.returncode != 0:
        return {'L': L, 'error': 'audio concat: ' + r.stderr[:200]}
    atotal = dur(aud)

    # exact frame budget per card from cumulative times
    cum = 0.0; prev_f = 0
    segs_txt = os.path.join(wd, 's.txt')
    files = []
    for k, c in enumerate(cards):
        cum += c['hold']
        f_end = round(cum * FPS)
        n = max(1, f_end - prev_f)
        prev_f = f_end
        sp = os.path.join(wd, 's%03d.mp4' % k)
        r = run(['ffmpeg', '-v', 'error', '-loop', '1', '-i', c['png'], '-frames:v', str(n),
                 '-r', str(FPS), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                 '-pix_fmt', 'yuv420p', '-y', sp])
        if r.returncode != 0:
            return {'L': L, 'error': 'seg encode: ' + r.stderr[:200]}
        files.append(sp)
    with open(segs_txt, 'w') as f:
        for p in files:
            f.write("file '%s'\n" % p)
    vonly = os.path.join(wd, 'v.mp4')
    r = run(['ffmpeg', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', segs_txt, '-c', 'copy', '-y', vonly])
    if r.returncode != 0:
        return {'L': L, 'error': 'video concat: ' + r.stderr[:200]}
    r = run(['ffmpeg', '-v', 'error', '-i', vonly, '-i', aud, '-c:v', 'copy', '-c:a', 'aac',
             '-b:a', '64k', '-ar', '24000', '-ac', '1', '-movflags', '+faststart', '-shortest', '-y', out])
    if r.returncode != 0:
        return {'L': L, 'error': 'mux: ' + r.stderr[:200]}
    info = {'L': L, 'cards': len(cards), 'lines': len(lines), 'headers': len(cards) - len(lines),
            'old_dur': round(dur(src), 1), 'new_dur': round(dur(out), 1),
            'old_mb': round(os.path.getsize(src) / 1e6, 2), 'new_mb': round(os.path.getsize(out) / 1e6, 2),
            'out': out}
    json.dump(info, open(os.path.join(wd, 'info.json'), 'w'))
    return info

if __name__ == '__main__':
    args = sys.argv[1:]
    todo = list(range(1, 56)) if args[:1] == ['all'] else [int(a) for a in args]
    ok = bad = 0
    for L in todo:
        try:
            r = build(L)
        except Exception as e:
            r = {'L': L, 'error': repr(e)[:200]}
        if 'error' in r:
            bad += 1
            print('L%-2d ERROR %s' % (L, r['error']), flush=True)
        else:
            ok += 1
            print('L%-2d %2d cards (%d lines) %5.1fs -> %5.1fs  %4.1f -> %4.1f MB' % (
                L, r['cards'], r['lines'], r['old_dur'], r['new_dur'], r['old_mb'], r['new_mb']), flush=True)
    print('done ok=%d bad=%d' % (ok, bad), flush=True)
