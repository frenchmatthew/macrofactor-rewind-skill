#!/usr/bin/env python3
"""Make the 4:5 (1080x1350) cover video: the person's clip with the title on top
and a small fan of four cards at the bottom left.

Usage:
  cover_video.py --video clip.mp4 --images images/ --out "00 cover.mp4" [options]
  cover_video.py --video clip.mp4 --images images/ --preview 0.2,3.5,7 --out preview.jpg   (stills only, fast)

Options:
  --crop-y 0..1    which part of a tall clip to keep (0 = top, 1 = bottom, default 0.4)
  --crop-x 0..1    same for a wide clip (default 0.5)
  --small TEXT     small top line (default "MY YEAR IN NUMBERS")
  --big TEXT       large line (default "2026 REWIND")
  --credit TEXT    small line under the title (default "Tracked with MacroFactor · unofficial"; "" to omit)
  --swipe TEXT     line under the cards (default "Swipe for the data →"; "" to omit)
  --opacity 0..1   title opacity (default 0.65)
  --title-top PX   top of the title block in the 1350-tall frame (default 145; keep >= 135)
  --fan 8,4,3,1    which images to fan, back to front, by their number (default 4,3,2,1)
  --fan-left PX --fan-top PX --fan-scale F   position/size of the fan (default 70, 925, 1.0)

Always run --preview first and look at the stills: the title must clear the
person's head and raised arms, and the cards must not cover them.
HDR clips (HLG/PQ) are tone-mapped to SDR so the white text and colours stay predictable.
The output carries no metadata from the source clip (phones can embed the filming location).

Brand care: the title deliberately does not lead with the app's name or imitate
its wordmark. The name appears once, spelled "MacroFactor", in a plain credit
line that also says the post is unofficial. Keep it that way.
"""
import argparse, base64, glob, json, os, re, subprocess, sys, tempfile
ap = argparse.ArgumentParser()
ap.add_argument('--video', required=True); ap.add_argument('--images', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--preview'); ap.add_argument('--crop-y', type=float, default=0.4); ap.add_argument('--crop-x', type=float, default=0.5)
ap.add_argument('--small', default='MY YEAR IN NUMBERS'); ap.add_argument('--credit', default='Tracked with MacroFactor · unofficial'); ap.add_argument('--big', default='2026 REWIND'); ap.add_argument('--swipe', default='Swipe for the data →')
ap.add_argument('--opacity', type=float, default=0.65); ap.add_argument('--title-top', type=int, default=145)
ap.add_argument('--fan', default='4,3,2,1'); ap.add_argument('--fan-left', type=int, default=70); ap.add_argument('--fan-top', type=int, default=925); ap.add_argument('--fan-scale', type=float, default=1.0)
a = ap.parse_args()
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
tmp = tempfile.mkdtemp()

# ---- overlay PNG (transparent), drawn in a headless browser so the font and rotation are exact
imgs = {int(os.path.basename(f)[:2]): f for f in sorted(glob.glob(os.path.join(a.images, '[0-9][0-9] *.jpg')))}
pick = [imgs[int(i)] for i in a.fan.split(',') if int(i) in imgs]
if len(pick) < 2: sys.exit(f'need card images in {a.images} (found {sorted(imgs)})')
k = a.fan_scale; cw, ch = 172 * k, 215 * k; n = len(pick)
rot = [14, 6, -3, -11][-n:] if n <= 4 else [14 - 25 * i / (n - 1) for i in range(n)]
fan = ''.join(f'<img src="data:image/jpeg;base64,{b64(p)}" style="left:{(n-1-i)*49*k:.0f}px;top:{[26,8,0,10][-n:][i] if n<=4 else 8}px;transform:rotate({rot[i]}deg)">' for i, p in enumerate(pick))
esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;')
page = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:"Archivo";src:url(data:font/woff2;base64,{b64(os.path.join(ASSETS,"archivo.woff2"))}) format("woff2");font-weight:100 900;font-stretch:62% 125%}}
@font-face{{font-family:"Manrope";src:url(data:font/woff2;base64,{b64(os.path.join(ASSETS,"manrope.woff2"))}) format("woff2");font-weight:200 800}}
html,body{{margin:0;background:transparent}}
#o{{position:relative;width:1080px;height:1350px;overflow:hidden;font-family:"Archivo",sans-serif;font-stretch:125%;color:#fff}}
.top{{position:absolute;inset:0 0 auto 0;height:560px;background:linear-gradient(180deg,rgba(0,0,0,.72),rgba(0,0,0,.45) 55%,rgba(0,0,0,0))}}
.bot{{position:absolute;inset:auto 0 0 0;height:560px;background:linear-gradient(0deg,rgba(0,0,0,.6),rgba(0,0,0,0))}}
.t{{position:absolute;left:0;right:0;top:{a.title_top}px;text-align:center;text-transform:uppercase;opacity:{a.opacity}}}
.t .a{{font-size:40px;font-weight:800;letter-spacing:.2em;margin-right:-.2em;line-height:1}}
.t .b{{font-size:92px;font-weight:800;letter-spacing:-.01em;line-height:1;margin-top:20px;display:inline-block;white-space:nowrap}}
.t .c{{font-family:"Manrope",sans-serif;font-stretch:100%;text-transform:none;font-size:27px;font-weight:600;letter-spacing:.01em;margin-top:16px;line-height:1.2}}
.fan{{position:absolute;left:{a.fan_left}px;top:{a.fan_top}px}}
.fan img{{position:absolute;width:{cw:.0f}px;height:{ch:.0f}px;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.6);outline:1.5px solid rgba(255,255,255,.22);transform-origin:50% 110%}}
.sw{{position:absolute;left:{a.fan_left+4}px;top:{a.fan_top+ch+52*k:.0f}px;font-size:21px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;opacity:.8}}
</style></head><body><div id="o"><div class="top"></div><div class="bot"></div>
<div class="t"><div class="a">{esc(a.small)}</div><div class="b">{esc(a.big)}</div>{f'<div class="c">{esc(a.credit)}</div>' if a.credit else ''}</div>
<div class="fan">{fan}</div>{f'<div class="sw">{esc(a.swipe)}</div>' if a.swipe else ''}</div></body></html>'''
open(os.path.join(tmp, 'o.html'), 'w').write(page)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1080, 'height': 1350}); pg.goto('file://' + os.path.join(tmp, 'o.html')); pg.wait_for_timeout(400)
    # fit the big line to 900px so it stays inside the profile-grid crop
    box = pg.evaluate("()=>{const e=document.querySelector('.t .b');e.style.fontSize=(92*900/e.getBoundingClientRect().width)+'px';const r=(document.querySelector('.t .c')||e).getBoundingClientRect();return [0,Math.round(r.bottom)]}")
    ov = os.path.join(tmp, 'overlay.png'); pg.screenshot(path=ov, omit_background=True); b.close()
print(f'title occupies y={a.title_top}..{box[1]} of 1350; cards occupy x={a.fan_left}..{a.fan_left+(n-1)*49*k+cw+30:.0f}, y={a.fan_top}..{a.fan_top+ch+30:.0f}')

# ---- video
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,color_transfer:stream_side_data=rotation:format=duration', '-of', 'json', a.video], capture_output=True, text=True).stdout)
st = pr['streams'][0]; w, h = st['width'], st['height']
if abs(int(next((sd.get('rotation', 0) for sd in st.get('side_data_list', []) if 'rotation' in sd), 0))) in (90, 270): w, h = h, w
if h / w >= 1.25: cw_, ch_ = w, int(w * 1.25) // 2 * 2; cx, cy = 0, int((h - ch_) * a.crop_y)
else: ch_, cw_ = h, int(h * 0.8) // 2 * 2; cx, cy = int((w - cw_) * a.crop_x), 0
hdr = st.get('color_transfer') in ('arib-std-b67', 'smpte2084')
crop = f'crop={cw_}:{ch_}:{cx}:{cy}'
chain = (f'{crop},zscale=w=1080:h=1350:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'
         if hdr else f'{crop},scale=1080:1350:out_range=tv,format=yuv420p')
print(f'source {w}x{h}, {float(pr["format"]["duration"]):.1f}s, {"HDR -> tone-mapped" if hdr else "SDR"}; keeping {cw_}x{ch_} at x={cx}, y={cy}')
a.video = os.path.abspath(a.video)   # absolute paths, so a file name starting with '-' is never read as an option
run = lambda cmd: subprocess.run(cmd, check=True)
if a.preview:
    from PIL import Image
    ts = [t for t in a.preview.split(',') if t]; fr = []
    for i, t in enumerate(ts):
        f = os.path.join(tmp, f'p{i}.jpg'); run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', a.video, '-i', ov, '-frames:v', '1', '-filter_complex', f'[0:v]{chain}[v];[v][1:v]overlay=0:0', f]); fr.append(f)
    sh = Image.new('RGB', (540 * len(fr), 675))
    for i, f in enumerate(fr): sh.paste(Image.open(f).resize((540, 675)), (i * 540, 0))
    sh.save(a.out, quality=90); print('preview stills:', a.out)
else:
    has_audio = bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', a.video], capture_output=True, text=True).stdout.strip())
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.video, '-i', ov, '-filter_complex', f'[0:v]fps=30,{chain}[v];[v][1:v]overlay=0:0,format=yuv420p[o]', '-map', '[o]']
    if has_audio: cmd += ['-map', '0:a', '-c:a', 'aac', '-b:a', '160k']
    cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-map_metadata', '-1', '-movflags', '+faststart', os.path.abspath(a.out)]
    run(cmd); print('wrote', a.out)
