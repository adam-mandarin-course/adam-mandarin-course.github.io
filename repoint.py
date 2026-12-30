#!/usr/bin/env python3
"""Repoint links at the renamed lesson pages.

The 33 pages in newmap.json were published under new names so the app fetches
them again instead of keeping its old copy. Every other page in the repo that
links to one of them still carries the old name, so run this from the repo root
before publishing:

    python3 repoint.py

It rewrites href="/old.html" and href='old.html' to the new name in every .html
file, and prints how many files it touched. It does not delete the old pages.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = json.load(open(os.path.join(HERE, 'newmap.json'), encoding='utf-8'))
NEW = set(MAP.values())


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    touched = 0
    for dirpath, _, files in os.walk(root):
        for f in files:
            if not f.endswith('.html') or f in NEW:
                continue
            p = os.path.join(dirpath, f)
            h = open(p, encoding='utf-8').read()
            o = h
            for old, new in MAP.items():
                h = h.replace('"/%s"' % old, '"/%s"' % new)
                h = h.replace("'/%s'" % old, "'/%s'" % new)
                h = h.replace('"%s"' % old, '"%s"' % new)
            if h != o:
                open(p, 'w', encoding='utf-8').write(h)
                touched += 1
    print('repointed', touched, 'files')


if __name__ == '__main__':
    main()
