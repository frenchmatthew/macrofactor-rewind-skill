#!/usr/bin/env python3
"""Zip everything for posting: cover video (optional), numbered images, caption.

Usage: package.py --images images/ --name "Sam MacroFactor 2026 Rewind" --out export/ [--cover "00 cover.mp4"] [--caption caption.txt]
"""
import argparse, glob, os, shutil, zipfile
ap = argparse.ArgumentParser()
ap.add_argument('--images', required=True); ap.add_argument('--name', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--cover'); ap.add_argument('--caption')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True); z = os.path.join(a.out, a.name + '.zip'); items = []
if a.cover: items.append((a.cover, '00 cover.mp4'))
items += [(f, os.path.basename(f)) for f in sorted(glob.glob(os.path.join(a.images, '[0-9][0-9] *.jpg')))]
if a.caption: items.append((a.caption, 'caption.txt'))
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
    for src, name in items: zf.write(src, os.path.join(a.name, name))
print(f'{z}: {len(items)} files, {os.path.getsize(z)/1e6:.1f} MB'); [print('  ', n) for _, n in items]
