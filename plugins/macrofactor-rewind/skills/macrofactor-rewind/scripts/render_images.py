#!/usr/bin/env python3
"""Render the page's cards as 1080x1350 (4:5) JPEGs for an Instagram carousel.

Usage: render_images.py --html index.html --outdir images [--theme dark|light] [--sheet contact.jpg]

Each <section> becomes one image. Sections that share a data-img="name"
attribute are put on the same image (use it to pair two short cards). The name
becomes the file name: "01 overview.jpg", "02 calories.jpg", ...
A group taller than the frame is scaled down to fit, and the scale is printed:
below about 0.9 the text gets small, so split that group instead.
--sheet writes a contact sheet of all images so they can be checked in one look.
"""
import argparse, base64, os, re
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--html', required=True); ap.add_argument('--outdir', required=True)
ap.add_argument('--theme', default='dark', choices=['dark', 'light']); ap.add_argument('--sheet')
a = ap.parse_args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
font = base64.b64encode(open(os.path.join(ASSETS, 'manrope.woff2'), 'rb').read()).decode()
VW, VH, DSF = 500, 625, 2.16          # 500x625 CSS px at 2.16x = 1080x1350
CSS = ('@font-face{font-family:"Manrope";src:url(data:font/woff2;base64,' + font + ') format("woff2");font-weight:200 800}'
       f'main{{min-height:{VH}px;justify-content:center;padding:16px 18px!important;gap:12px!important}}main>p{{display:none}}'
       '.tiles:has(>:nth-child(4)){grid-template-columns:1fr 1fr}'
       'body.pair .hero{padding:20px 18px!important;gap:12px!important}body.pair .hero h1{font-size:38px!important}body.pair .hero .sub{display:none}'
       'body.pair .hero .tiles{grid-template-columns:repeat(4,1fr)!important;gap:6px}body.pair .hero .tile{padding:10px}body.pair .hero .tile b{font-size:19px}')
os.makedirs(a.outdir, exist_ok=True)
for f in os.listdir(a.outdir):
    if re.match(r'\d\d .*\.jpg$', f): os.remove(os.path.join(a.outdir, f))
files = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': VW, 'height': VH}, device_scale_factor=DSF, color_scheme=a.theme)
    pg.goto('file://' + os.path.abspath(a.html)); pg.add_style_tag(content=CSS); pg.wait_for_timeout(500)
    groups = pg.evaluate("""()=>{const s=[...document.querySelectorAll('main>section')],g=[];
      s.forEach((e,i)=>{const n=e.dataset.img||((e.querySelector('.eyebrow')||{}).textContent||'card').trim().toLowerCase();
        const last=g[g.length-1]; if(e.dataset.img&&last&&last.name===n)last.idx.push(i); else g.push({name:n,idx:[i]});});return g}""")
    for k, g in enumerate(groups):
        h = pg.evaluate("""([idx,VH])=>{const s=[...document.querySelectorAll('main>section')];
          s.forEach((e,j)=>e.style.display=idx.includes(j)?'':'none');
          document.body.classList.toggle('pair',idx.length>1&&!!s[idx[0]].classList.contains('hero'));
          document.body.style.zoom=1;const h=document.documentElement.scrollHeight;
          if(h>VH)document.body.style.zoom=(VH-25)/h;return h}""", [g['idx'], VH])
        name = re.sub(r'[^a-z0-9 ]+', ' ', g['name'].split('·')[0]).strip() or 'card'
        path = os.path.join(a.outdir, f"{k+1:02d} {name}.jpg"); pg.screenshot(path=path, type='jpeg', quality=95); files.append(path)
        print(f"{os.path.basename(path)}: content {h}px of {VH}px" + (f" -> scaled to {(VH-25)/h:.2f}" + ("  (small text: split this group)" if (VH-25)/h < 0.9 else '') if h > VH else ''))
    b.close()
if a.sheet:
    from PIL import Image
    cols = min(6, len(files)); rows = -(-len(files) // cols); sh = Image.new('RGB', (cols * 400, rows * 500), 'white')
    for i, f in enumerate(files): sh.paste(Image.open(f).resize((400, 500)), ((i % cols) * 400, (i // cols) * 500))
    sh.save(a.sheet, quality=88); print('contact sheet:', a.sheet)
