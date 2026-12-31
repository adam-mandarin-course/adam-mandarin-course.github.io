#!/usr/bin/env python3
"""Re-record every line clip for one speaker role at a chosen voice and pitch.

Writes files with the exact live names, 24 kHz mono 48 kbps MP3, which is the
format every HSK line clip on the site uses. Nothing here touches the site;
it only fills an output directory.

usage:
  python3 revoice.py --role 王一雪 --voice en-US-AvaMultilingualNeural --pitch 0 \
      --out /workspace/mandarin-voice/out/b1 --slow-rate -35
"""
import argparse, asyncio, json, os, re, subprocess, sys

LINES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lines.json')


def load_role(role):
    rows = json.load(open(LINES, encoding='utf-8'))
    out = []
    for r in rows:
        if r['who'].strip() != role:
            continue
        for c in r['clips']:
            out.append((c, r['zh'], c.endswith('s.mp3')))
    return out


async def synth(text, voice, pitch, rate, dst, sem):
    import edge_tts
    if os.path.exists(dst) and os.path.getsize(dst) > 1500:
        return True          # resume: already synthesised on an earlier run
    async with sem:
        for attempt in range(4):
            try:
                kw = {}
                if pitch:
                    kw['pitch'] = f'{pitch:+d}Hz'
                if rate:
                    kw['rate'] = f'{rate}%'
                await edge_tts.Communicate(text, voice, **kw).save(dst)
                if os.path.getsize(dst) > 1200:
                    return True
            except Exception as e:
                print('retry', os.path.basename(dst), e, file=sys.stderr)
                await asyncio.sleep(0.6)
    return False


def encode(src, dst):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ar', '24000', '-ac', '1',
                    '-c:a', 'libmp3lame', '-b:a', '48k', '-write_xing', '1', dst], check=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--role', required=True)
    ap.add_argument('--voice', required=True)
    ap.add_argument('--pitch', type=int, default=0)
    ap.add_argument('--slow-rate', default='-35')
    ap.add_argument('--rate', default=None, help='rate for the normal takes, e.g. -8%')
    ap.add_argument('--out', required=True)
    ap.add_argument('--concurrency', type=int, default=6)
    a = ap.parse_args()

    items = load_role(a.role)
    if not items:
        sys.exit(f'no lines for {a.role}')
    os.makedirs(a.out, exist_ok=True)
    raw = os.path.join(a.out, '_raw')
    os.makedirs(raw, exist_ok=True)
    sem = asyncio.Semaphore(a.concurrency)
    jobs = []
    for clip, text, is_slow in items:
        rate = a.slow_rate if is_slow else a.rate
        jobs.append((clip, text, rate))
    ok = fail = 0
    results = await asyncio.gather(*[
        synth(text, a.voice, a.pitch, rate, os.path.join(raw, clip), sem)
        for clip, text, rate in jobs
    ])
    for (clip, text, rate), good in zip(jobs, results):
        if not good or os.path.getsize(os.path.join(raw, clip)) < 1500:
            fail += 1
            print('FAILED', clip)
            continue
        encode(os.path.join(raw, clip), os.path.join(a.out, clip))
        ok += 1
    print(json.dumps({'role': a.role, 'voice': a.voice, 'pitch': a.pitch,
                      'clips': len(jobs), 'written': ok, 'failed': fail, 'out': a.out},
                     ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
