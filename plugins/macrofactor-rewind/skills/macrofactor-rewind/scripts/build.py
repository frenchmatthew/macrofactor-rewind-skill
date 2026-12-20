#!/usr/bin/env python3
"""Build the rewind page: draws the charts from the export and wraps the card
body Claude wrote in the page template.

Usage:
  build.py --export full_export.xlsx --body body.html --out index.html
           --title "Sam's MacroFactor rewind 2026"
           [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--partial-last-day]
           [--accent blue|pink|purple|green|orange|#DARKHEX,#LIGHTHEX]
           [--theme dark|light|auto] [--monthly mean|median]

The body uses these placeholders, each replaced by an inline SVG chart:
  {{HM}} logging calendar   {{CAL}} weekly intake bars + expenditure line
  {{MM}} monthly protein/carbs/fat small multiples
  {{WT}} scale + trend weight   {{EX}} expenditure   {{ST}} monthly steps
and {{HM_LO}} / {{HM_HI}} for the calendar legend's lowest and highest bin.
A placeholder whose data is missing is replaced by nothing; drop that card.
"""
import argparse, html, json, math, os, re
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('--export', required=True); ap.add_argument('--body', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--title', default='MacroFactor rewind'); ap.add_argument('--start'); ap.add_argument('--end')
ap.add_argument('--partial-last-day', action='store_true')
ap.add_argument('--accent', default='blue'); ap.add_argument('--theme', default='dark', choices=['dark', 'light', 'auto'])
ap.add_argument('--monthly', default='mean', choices=['mean', 'median'])
a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, '..', 'assets')

x = pd.read_excel(a.export, sheet_name=None)
def sheet(name):
    if name not in x or not len(x[name]) or 'Date' not in x[name].columns: return pd.DataFrame(columns=['Date'])
    df = x[name].copy(); df['Date'] = pd.to_datetime(df['Date'], errors='coerce'); return df.dropna(subset=['Date']).sort_values('Date')
KC = 'Calories (kcal)'
cm = sheet('Calories & Macros')
d0 = pd.Timestamp(a.start) if a.start else cm.Date.min(); d1 = pd.Timestamp(a.end) if a.end else cm.Date.max()
sE = d1 - pd.Timedelta(days=1) if a.partial_last_day else d1
span = max((d1 - d0).days, 1)
inwin = lambda df, e=d1: df[(df.Date >= d0) & (df.Date <= e)]
cy = inwin(cm); Lg = inwin(cm, sE); Lg = Lg[Lg[KC].fillna(0) > 0].copy()
w = inwin(sheet('Scale Weight')); t = inwin(sheet('Weight Trend')); e = inwin(sheet('Expenditure')); s = inwin(sheet('Steps'), sE).copy()

W, H, L, R, T, B = 520, 210, 40, 10, 12, 24
X = lambda d: L + (W - L - R) * ((d - d0).days / span)
Yf = lambda lo, hi: (lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo)))
fmt = lambda d: f"{d.day} {d.strftime('%b')}"
months = [m for m in pd.date_range(d0.replace(day=1), d1, freq='MS')]
def nice_ticks(lo, hi, target=5):
    raw = (hi - lo) / target; mag = 10 ** math.floor(math.log10(raw)); step = min((1, 2, 2.5, 5, 10), key=lambda k: abs(k * mag - raw)) * mag
    a0 = math.floor(lo / step) * step; b0 = math.ceil(hi / step) * step
    tk = [round(a0 + i * step, 6) for i in range(int(round((b0 - a0) / step)) + 1)]
    return a0, b0, [int(v) if float(v).is_integer() else v for v in tk]
def axes(lo, hi, ticks):
    Y = Yf(lo, hi); o = ''
    for v in ticks:
        if lo <= v <= hi: o += f'<line class="grid" x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/><text class="tick" x="{L-6}" y="{Y(v)+3.5:.1f}" text-anchor="end">{v:,}</text>'
    for m in months:
        mid = m + pd.Timedelta(days=14)
        if d0 <= mid <= d1: o += f'<text class="tick" x="{X(mid):.1f}" y="{H-6}" text-anchor="middle">{m.strftime("%b")}</text>'
    return o
def svg(inner, tips, label):
    return f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{label}" data-tips=\'{html.escape(json.dumps(tips), quote=True)}\'>{inner}<line class="xh" y1="{T}" y2="{H-B}" x1="-9" x2="-9"/></svg>'
path = lambda ds, vs, Y: 'M' + ' L'.join(f'{X(d):.1f},{Y(v):.1f}' for d, v in zip(ds, vs))
out = {}

# weight
if len(t):
    TK = t.columns[1]; WK = next((c for c in w.columns if 'Weight' in c), None)
    vals = list(t[TK]) + (list(w[WK]) if len(w) else [])
    lo, hi, ticks = nice_ticks(min(vals) - 0.2, max(vals) + 0.2, 6)
    Y = Yf(lo, hi); o = axes(lo, hi, ticks[1:-1] if len(ticks) > 4 else ticks)
    if len(w): o += ''.join(f'<circle class="dot" cx="{X(d):.1f}" cy="{Y(v):.1f}" r="2.1"/>' for d, v in zip(w.Date, w[WK]))
    o += f'<path class="ln c-wt" d="{path(t.Date, t[TK], Y)}"/>'; lt = t.iloc[-1]
    o += f'<circle class="end c-wt" cx="{X(lt.Date):.1f}" cy="{Y(lt[TK]):.1f}" r="4.5"/>'
    wm = dict(zip(w.Date, w[WK])) if len(w) else {}
    tips = [{'x': round(X(d), 1), 't': fmt(d), 'v': f"Trend {v:.1f}" + (f" · Scale {wm[d]:.1f}" if d in wm else '')} for d, v in zip(t.Date, t[TK])]
    out['WT'] = svg(o, tips, 'Scale weight and trend weight')
# expenditure
if len(e):
    lo, hi, ticks = nice_ticks(e.Expenditure.min() - 30, e.Expenditure.max() + 60, 5)
    Y = Yf(lo, hi); o = axes(lo, hi, ticks[1:-1] if len(ticks) > 4 else ticks) + f'<path class="ln c-ex" d="{path(e.Date, e.Expenditure, Y)}"/>'
    pk = e.loc[e.Expenditure.idxmax()]; anchor, dx = ('end', -8) if X(pk.Date) > W / 2 else ('start', 8)
    o += f'<circle class="end c-ex" cx="{X(pk.Date):.1f}" cy="{Y(pk.Expenditure):.1f}" r="4.5"/><text class="lbl" x="{X(pk.Date)+dx:.1f}" y="{Y(pk.Expenditure)-9:.1f}" text-anchor="{anchor}">Peak {pk.Expenditure:,.0f} on {fmt(pk.Date)}</text>'
    out['EX'] = svg(o, [{'x': round(X(d), 1), 't': fmt(d), 'v': f"{v:,.0f} kcal"} for d, v in zip(e.Date, e.Expenditure)], 'Estimated daily energy expenditure')
# weekly intake (logged days) with expenditure line
if len(Lg):
    Lw = Lg.copy(); Lw['wk'] = Lw.Date - pd.to_timedelta(Lw.Date.dt.weekday, unit='D')
    m = Lw.merge(e, on='Date', how='left') if len(e) else Lw.assign(Expenditure=np.nan)
    g = m.groupby('wk').agg(cal=(KC, 'mean'), ex=('Expenditure', 'mean'), n=('Date', 'count')).reset_index()
    top = max(g.cal.max(), g.ex.max() if g.ex.notna().any() else 0); step = 1000 if top > 2200 else 500
    hi = math.ceil(top * 1.08 / 500) * 500; Y = Yf(0, hi); o = axes(0, hi, list(range(0, hi + 1, step)))
    bw = max(3.0, min(14.0, (W - L - R) / (span / 7 + 1) * 0.72)); rr = min(4, bw / 2.6); tips = []; pts = []
    for q in g.itertuples():
        cx = X(q.wk + pd.Timedelta(days=3)); y = Y(q.cal)
        o += f'<path class="bar c-cal" d="M{cx-bw/2:.1f},{Y(0):.1f} V{y+rr:.1f} q0,-{rr:.1f} {rr:.1f},-{rr:.1f} h{bw-2*rr:.1f} q{rr:.1f},0 {rr:.1f},{rr:.1f} V{Y(0):.1f} Z"/>'
        tip = f"Intake {q.cal:,.0f}"
        if not np.isnan(q.ex): pts.append((cx, Y(q.ex))); tip += f" · Expenditure {q.ex:,.0f}"
        tips.append({'x': round(cx, 1), 't': f"Week of {fmt(q.wk)}" + ('' if q.n == 7 else f" ({q.n} days logged)"), 'v': tip + ' kcal/day'})
    if pts: o += '<path class="ln c-ex" d="M' + ' L'.join(f'{p:.1f},{q:.1f}' for p, q in pts) + '"/>'
    out['CAL'] = svg(o, tips, 'Weekly average intake on logged days against expenditure')
# logging calendar
if len(cy):
    hs = d0 - pd.Timedelta(days=d0.weekday()); ncol = (d1 - hs).days // 7 + 1
    pitch = min(19.0, (522 - 28) / ncol); gap = max(1.2, pitch * 0.16); cell = pitch - gap; rx = max(1.5, cell / 4)
    cal = dict(zip(cy.Date, cy[KC].fillna(0))); logged = [v for v in cal.values() if v > 0]
    edges = list(np.quantile(logged, [.2, .4, .6, .8])) if logged else [0, 0, 0, 0]
    lvl = lambda v: 1 + sum(v > q for q in edges); o = ''
    for i in range(ncol * 7):
        d = hs + pd.Timedelta(days=i); col, row = divmod(i, 7); xx = 28 + col * pitch; yy = 18 + row * pitch
        if d < d0 or d > d1: continue
        v = cal.get(d, 0)
        if a.partial_last_day and d == d1: o += f'<rect class="hm today" x="{xx+.5:.1f}" y="{yy+.5:.1f}" width="{cell-1:.1f}" height="{cell-1:.1f}" rx="{rx:.1f}"><title>{fmt(d)}: still in progress</title></rect>'
        elif v > 0: o += f'<rect class="hm h{lvl(v)}" x="{xx:.1f}" y="{yy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="{rx:.1f}"><title>{d.strftime("%a")} {fmt(d)}: {v:,.0f} kcal</title></rect>'
        else: o += f'<rect class="hm h0" x="{xx:.1f}" y="{yy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="{rx:.1f}"><title>{fmt(d)}: not logged</title></rect>'
    for r_, n_ in [(0, 'M'), (2, 'W'), (4, 'F'), (6, 'S')]: o += f'<text class="tick" x="8" y="{18+r_*pitch+cell*.85:.1f}">{n_}</text>'
    for mth in months:
        if mth >= d0: o += f'<text class="tick" x="{28+((mth-hs).days+6)//7*pitch:.1f}" y="11">{mth.strftime("%b")}</text>'
    out['HM'] = f'<svg class="chart" viewBox="0 0 {28+ncol*pitch:.0f} {18+7*pitch:.0f}" role="img" aria-label="Calories logged each day">{o}</svg>'
    out['HM_LO'] = f"{round(edges[0], -2):,.0f}"; out['HM_HI'] = f"{round(edges[3], -2):,.0f}"
# steps by month
if len(s):
    s['m'] = s.Date.dt.to_period('M'); sg = s.groupby('m').Steps.mean(); SH = 170
    top = math.ceil(sg.max() * 1.12 / 2500) * 2500; Ys = lambda v: 18 + (SH - 18 - 24) * (1 - v / top); o = ''
    for v in range(0, int(top) + 1, 5000): o += f'<line class="grid" x1="{L}" x2="{W-R}" y1="{Ys(v):.1f}" y2="{Ys(v):.1f}"/><text class="tick" x="{L-6}" y="{Ys(v)+3.5:.1f}" text-anchor="end">{v//1000}k</text>'
    stp = (W - L - R) / len(sg); bw = min(30, stp * 0.62)
    for i, (p, v) in enumerate(sg.items()):
        cx = L + stp * (i + .5); y = Ys(v)
        o += f'<path class="bar c-st" d="M{cx-bw/2:.1f},{Ys(0):.1f} V{y+4:.1f} q0,-4 4,-4 h{bw-8:.1f} q4,0 4,4 V{Ys(0):.1f} Z"/><text class="lbl" x="{cx:.1f}" y="{y-5:.1f}" text-anchor="middle">{v/1000:.1f}k</text><text class="tick" x="{cx:.1f}" y="{SH-6}" text-anchor="middle">{p.strftime("%b")}</text>'
    out['ST'] = f'<svg class="chart" viewBox="0 0 {W} {SH}" role="img" aria-label="Average daily steps by month">{o}</svg>'
# monthly macro small multiples
if len(Lg):
    mo = getattr(Lg.groupby(Lg.Date.dt.to_period('M'))[['Protein (g)', 'Carbs (g)', 'Fat (g)']], a.monthly)(); MM = ''; n = len(mo)
    stp = 160 / n; bw = min(16, stp * 0.72); rr = min(3, bw / 3)
    for col, name, tok in [('Protein (g)', 'Protein', 'pro'), ('Carbs (g)', 'Carbs', 'carb'), ('Fat (g)', 'Fat', 'fat')]:
        v = mo[col]; mx = v.max() or 1; o = ''; lab = set(range(n)) if n <= 7 else {0, n - 1, int(np.argmax(v.values)), int(np.argmin(v.values))}
        for i, (p, val) in enumerate(v.items()):
            h = 60 * val / mx; cx = 5 + i * stp
            o += f'<path d="M{cx:.1f},84 V{84-h+rr:.1f} q0,-{rr:.1f} {rr:.1f},-{rr:.1f} h{bw-2*rr:.1f} q{rr:.1f},0 {rr:.1f},{rr:.1f} V84 Z" fill="var(--{tok})"/><text class="tick" style="font-size:8.5px" x="{cx+bw/2:.1f}" y="96" text-anchor="middle">{p.strftime("%b")[0]}</text>'
            if i in lab: o += f'<text class="tick" style="font-size:8.5px" x="{cx+bw/2:.1f}" y="{84-h-4:.1f}" text-anchor="middle">{val:.0f}</text>'
        MM += f'<figure><figcaption><i style="background:var(--{tok})"></i>{name}</figcaption><svg class="chart" viewBox="0 0 170 100" role="img" aria-label="{name} grams a day by month ({a.monthly} of logged days)">{o}</svg></figure>'
    out['MM'] = MM

# theme and accent tokens
ACC = {'blue': ('#4E8FF7', '#2F7BF0'), 'pink': ('#FF6FA5', '#E0457F'), 'purple': ('#A98BFF', '#7C4DF0'), 'green': ('#34C98A', '#1E9E68'), 'orange': ('#FF9550', '#E0661B')}
dk, lt = ACC[a.accent] if a.accent in ACC else [v.strip() for v in a.accent.split(',')]
light = f'--bg:#F2F2F5;--card:#FFFFFF;--line:#E4E4EA;--ink:#111114;--mute:#6B6B76;--cal:{lt};--pro:#E5553A;--fat:#D9A21B;--carb:#22A56E;--wt:#7C4DF0;--ex:#0E97AB;--st:{lt}'
dark = f'color-scheme:dark;--bg:#0B0B0D;--card:#1A1A1E;--line:#2B2B31;--ink:#F4F4F6;--mute:#9A9AA6;--cal:{dk};--pro:#F0654A;--fat:#E0AC2A;--carb:#2FB67C;--wt:#9B78F8;--ex:#27B4C8;--st:{dk}'
font = '--font:"Manrope",system-ui,-apple-system,"Segoe UI",sans-serif'
if a.theme == 'dark': tokens = f':root{{{dark};{font}}}'
elif a.theme == 'light': tokens = f':root{{color-scheme:light;{light};{font}}}'
else: tokens = f':root{{{light};{font}}}\n@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{{dark}}}}}\n:root[data-theme="dark"]{{{dark}}}'

body = open(a.body).read()
for k in ('HM', 'CAL', 'MM', 'WT', 'EX', 'ST', 'HM_LO', 'HM_HI'):
    if '{{' + k + '}}' in body and k not in out: print(f'WARNING: no data for {{{{{k}}}}}; remove that card from the body')
    body = body.replace('{{' + k + '}}', out.get(k, ''))
left = re.findall(r'\{\{[A-Z_]+\}\}', body)
if left: print('WARNING: unknown placeholders left in body:', sorted(set(left)))
tone = {'dark': 'a dark', 'light': 'a light', 'auto': 'an'}[a.theme]
search = (f"A personal year-in-review of a MacroFactor nutrition export covering {fmt(d0)} to {fmt(d1)} {d1.year}. It scrolls through cards for logging "
          f"consistency, calories, macros, food sources, weight trend, expenditure and steps, with charts you can hover. Styled like {tone} app-style "
          f"nutrition tracker; also known as a wrapped or recap.")
page = open(os.path.join(ASSETS, 'template.html')).read()
page = page.replace('{{TITLE}}', html.escape(a.title)).replace('{{SEARCH}}', html.escape(search, quote=True)).replace('{{TOKENS}}', tokens).replace('{{BODY}}', body)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); open(a.out, 'w').write(page)
print(f"wrote {a.out}: charts {sorted(k for k in out if not k.startswith('HM_'))}; calendar legend {out.get('HM_LO')} to {out.get('HM_HI')} kcal; "
      f"{len(months)} months; monthly macros use the {a.monthly}")
