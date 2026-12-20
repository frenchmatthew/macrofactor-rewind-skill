#!/usr/bin/env python3
"""Analyse a MacroFactor export and print every number the rewind cards need.

Usage:
  analyze.py --export full_export.xlsx [--foodlog food_log.csv]
             [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--partial-last-day]
             [--merges merges.json] [--phases A:B,C:D,...] [--names] [--out stats.json]

--end is the last day shown. With --partial-last-day that day is still in
progress, so it is counted for streaks but left out of averages.
--merges maps a display name to the raw food names (or "re:<regex>") it absorbs.
--phases prints trend weight, rate, intake and expenditure for each date range.
--names prints every food name with its count and macro totals, for spotting
duplicates before writing merges.json.
"""
import argparse, json, re, sys
import pandas as pd
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--export', required=True)
ap.add_argument('--foodlog')
ap.add_argument('--start')
ap.add_argument('--end')
ap.add_argument('--partial-last-day', action='store_true')
ap.add_argument('--merges')
ap.add_argument('--phases')
ap.add_argument('--names', action='store_true')
ap.add_argument('--out')
a = ap.parse_args()

D = pd.to_datetime
fmt = lambda d: f"{d.day} {d.strftime('%b')}" if pd.notna(d) else None
def r(v, n=1):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), n)

x = pd.read_excel(a.export, sheet_name=None)
def sheet(name, datecol='Date', dayfirst=False):
    if name not in x or not len(x[name]) or datecol not in x[name].columns:
        return pd.DataFrame(columns=[datecol])
    df = x[name].copy(); df[datecol] = pd.to_datetime(df[datecol], dayfirst=dayfirst, errors='coerce')
    return df.dropna(subset=[datecol]).sort_values(datecol)

cm = sheet('Calories & Macros')
KC, P, C, F = 'Calories (kcal)', 'Protein (g)', 'Carbs (g)', 'Fat (g)'
start = D(a.start) if a.start else cm.Date.min()
end = D(a.end) if a.end else cm.Date.max()
stat_end = end - pd.Timedelta(days=1) if a.partial_last_day else end
S = {'period': {'start': str(start.date()), 'end': str(end.date()), 'days': int((end - start).days + 1),
                'stats_end': str(stat_end.date()), 'export_first_day': str(cm.Date.min().date())}}
win = lambda df, e=None: df[(df.Date >= start) & (df.Date <= (e if e is not None else stat_end))]

# ---- logging consistency
call = cm[(cm.Date >= start) & (cm.Date <= end)]
logged_idx = call[call[KC].fillna(0) > 0].Date
s = pd.Series(0, index=pd.date_range(start, end)); s[logged_idx] = 1
g = (s != s.shift()).cumsum(); runs = [(grp.index[0], grp.index[-1], len(grp)) for _, grp in s.groupby(g) if grp.iloc[0] == 1]
best = max(runs, key=lambda t: t[2]) if runs else None
Lg = win(cm); Lg = Lg[Lg[KC].fillna(0) > 0].copy()
med = Lg[KC].median()
low = Lg[Lg[KC] < 0.5 * med]
mid = start + (end - start) / 2
S['logging'] = {
    'days_logged': int(s.sum()), 'days_total': len(s), 'days_unlogged': int((s == 0).sum()),
    'longest_streak': {'days': best[2], 'from': fmt(best[0]), 'to': fmt(best[1])} if best else None,
    'first_half': f"{int(s[:mid].sum())} of {len(s[:mid])}", 'second_half': f"{int(s[mid + pd.Timedelta(days=1):].sum())} of {len(s[mid + pd.Timedelta(days=1):])}",
    'unlogged_by_month': {str(k): int(v) for k, v in (1 - s).groupby(s.index.to_period('M')).sum().items() if v},
    'unlogged_by_weekday': (1 - s).groupby(s.index.day_name()).sum().astype(int).to_dict(),
    'likely_partial_days': {'count': len(low), 'rule': f'logged under half the median day ({med:.0f} kcal)',
                            'examples': [f"{fmt(d)}: {v:.0f}" for d, v in zip(low.Date[:8], low[KC][:8])]},
    'note': 'If unlogged or partial days are common, use medians of logged days for intake and say so on the page.'}

# ---- intake
def day(row, col): return {'value': r(row[col], 0), 'date': fmt(row.Date)}
if len(Lg):
    tot = Lg[[P, C, F]].sum(); kc = tot * [4, 4, 9]
    S['intake'] = {
        'logged_days_in_stats': len(Lg),
        'mean': {k: r(Lg[k].mean(), 0) for k in (KC, P, C, F)}, 'median': {k: r(Lg[k].median(), 0) for k in (KC, P, C, F)},
        'total': {KC: r(Lg[KC].sum(), 0), **{k: f"{Lg[k].sum() / 1000:.1f} kg" for k in (P, C, F)}},
        'macro_split_pct_of_kcal': {k: r(v / kc.sum() * 100, 1) for k, v in kc.items()},
        'highest': {k: day(Lg.loc[Lg[k].idxmax()], k) for k in (KC, P, C, F)},
        'lowest_kcal_logged': day(Lg.loc[Lg[KC].idxmin()], KC),
        'weekday_mean_kcal': Lg.groupby(Lg.Date.dt.day_name())[KC].mean().round().to_dict(),
        'days_at_or_over': {str(t): int((Lg[KC] >= t).sum()) for t in (2000, 2500, 3000, 4000, 5000)},
        'protein_days_at_or_over': {str(t): int((Lg[P] >= t).sum()) for t in (100, 150, 200)},
        'biggest_day_to_day_swing': None,
        'by_month': {str(m): {'logged': len(gm), 'kcal_mean': r(gm[KC].mean(), 0), 'kcal_median': r(gm[KC].median(), 0),
                              'protein_median': r(gm[P].median(), 0), 'carbs_median': r(gm[C].median(), 0), 'fat_median': r(gm[F].median(), 0),
                              'protein_mean': r(gm[P].mean(), 0), 'carbs_mean': r(gm[C].mean(), 0), 'fat_mean': r(gm[F].mean(), 0)}
                     for m, gm in Lg.groupby(Lg.Date.dt.to_period('M'))}}
    dd = Lg.set_index('Date')[KC].diff()
    if dd.notna().any():
        i = dd.abs().idxmax(); S['intake']['biggest_day_to_day_swing'] = {'change': r(dd[i], 0), 'date': fmt(i)}

# ---- weight, trend, expenditure
w = win(sheet('Scale Weight'), end); t = win(sheet('Weight Trend'), end); e = win(sheet('Expenditure'), end)
WK = 'Weight (kg)' if 'Weight (kg)' in w.columns else next((c for c in w.columns if 'Weight' in c), None)
if len(w):
    ww = w.copy(); ww['d'] = ww[WK].diff(); ww['gap'] = ww.Date.diff().dt.days; ov = ww[ww.gap == 1].d
    S['scale_weight'] = {'unit_column': WK, 'weigh_ins': len(w), 'mean': r(w[WK].mean()),
                         'highest': day(w.loc[w[WK].idxmax()], WK) | {'value': r(w[WK].max())},
                         'lowest': day(w.loc[w[WK].idxmin()], WK) | {'value': r(w[WK].min())},
                         'largest_overnight_rise': r(ov.max(), 2) if len(ov) else None, 'largest_overnight_drop': r(ov.min(), 2) if len(ov) else None,
                         'weigh_ins_by_month': {str(k): int(v) for k, v in w.groupby(w.Date.dt.to_period('M')).size().items()}}
    if len(Lg): S['intake']['protein_g_per_kg'] = r(Lg[P].mean() / w[WK].mean(), 2)
if len(t):
    TK = t.columns[1]; ts = t.set_index('Date')[TK]
    S['trend_weight'] = {'start': r(ts.iloc[0]), 'end': r(ts.iloc[-1]), 'change': r(ts.iloc[-1] - ts.iloc[0]),
                         'highest': {'value': r(ts.max()), 'date': fmt(ts.idxmax())}, 'lowest': {'value': r(ts.min()), 'date': fmt(ts.idxmin())},
                         'first_of_month': {str(k.date()): r(v) for k, v in ts.resample('MS').first().items()}}
if len(e):
    es = e.set_index('Date')['Expenditure']
    S['expenditure'] = {'start': r(es.iloc[0], 0), 'end': r(es.iloc[-1], 0), 'mean': r(es.mean(), 0),
                        'highest': {'value': r(es.max(), 0), 'date': fmt(es.idxmax())}, 'lowest': {'value': r(es.min(), 0), 'date': fmt(es.idxmin())},
                        'first_of_month': {str(k.date()): r(v, 0) for k, v in es.resample('MS').first().items()},
                        'note': 'The estimate depends on logged intake. Unlogged or partial days pull it down, so caveat it when logging was patchy.'}
    if len(Lg):
        j = Lg.merge(e, on='Date')
        S['energy_balance'] = {'mean_intake_logged_days': r(j[KC].mean(), 0), 'mean_expenditure_same_days': r(j.Expenditure.mean(), 0),
                               'mean_gap': r((j[KC] - j.Expenditure).mean(), 0)}

# ---- phases
if a.phases and len(t):
    out = []
    for rng in a.phases.split(','):
        A, B = [D(v) for v in rng.split(':')]; n = (B - A).days
        tt = ts[A:B]; gp = Lg[(Lg.Date >= A) & (Lg.Date <= B)]
        out.append({'range': f"{fmt(A)} – {fmt(B)}", 'days': n + 1, 'trend_start': r(tt.iloc[0]), 'trend_end': r(tt.iloc[-1]),
                    'rate_kg_per_week': r((tt.iloc[-1] - tt.iloc[0]) / max(n, 1) * 7, 2), 'logged_days': len(gp),
                    'intake_mean': r(gp[KC].mean(), 0), 'intake_median': r(gp[KC].median(), 0), 'protein_mean': r(gp[P].mean(), 0),
                    'expenditure_mean': r(es[A:B].mean(), 0) if len(e) else None})
    S['phases'] = out

# ---- goals and targets
if 'Weight Goals' in x: S['weight_goals'] = json.loads(x['Weight Goals'].astype(str).to_json(orient='records'))
n = sheet('Nutrition Program Settings', 'Program Update Date', dayfirst=True)
if len(n) and len(Lg):
    n = n.rename(columns={'Program Update Date': 'd'})
    S['program_updates'] = [{'date': str(k.date()), 'kcal': r(v[KC].mean(), 0), 'protein': r(v[P].mean(), 0), 'carbs': r(v[C].mean(), 0), 'fat': r(v[F].mean(), 0)}
                            for k, v in n[n.d >= start - pd.Timedelta(days=60)].groupby('d')]
    rows = []
    for _, rr in Lg.iterrows():
        p = n[(n.d <= rr.Date) & (n['Program Weekday'] == rr.Date.day_name())]
        if len(p): q = p.iloc[-1]; rows.append((rr.Date, rr[KC], q[KC], rr[P], q[P]))
    if rows:
        ad = pd.DataFrame(rows, columns=['d', 'c', 'ct', 'p', 'pt']); ad['diff'] = ad.c - ad.ct; cl = ad.loc[ad['diff'].abs().idxmin()]
        S['targets'] = {'days_compared': len(ad), 'within_5pct': int((ad['diff'].abs() <= ad.ct * .05).sum()), 'within_10pct': int((ad['diff'].abs() <= ad.ct * .1).sum()),
                        'mean_deviation': r(ad['diff'].mean(), 0), 'median_deviation': r(ad['diff'].median(), 0),
                        'protein_at_or_over_target': int((ad.p >= ad.pt).sum()),
                        'closest_day': {'date': fmt(cl.d), 'logged': r(cl.c, 0), 'target': r(cl.ct, 0)}}

# ---- steps
st = win(sheet('Steps'))
if len(st):
    S['steps'] = {'days': len(st), 'total': int(st.Steps.sum()), 'mean': r(st.Steps.mean(), 0), 'first_day': fmt(st.Date.min()),
                  'highest': {'value': int(st.Steps.max()), 'date': fmt(st.loc[st.Steps.idxmax()].Date)},
                  'lowest': {'value': int(st.Steps.min()), 'date': fmt(st.loc[st.Steps.idxmin()].Date)},
                  'days_over_10k': int((st.Steps >= 10000).sum()),
                  'by_month_mean': {str(k): r(v, 0) for k, v in st.groupby(st.Date.dt.to_period('M')).Steps.mean().items()},
                  'by_weekday_mean': st.groupby(st.Date.dt.day_name()).Steps.mean().round().to_dict()}

# ---- micronutrients (daily sheet): medians on well-logged days
mi = win(sheet('Micronutrients'))
if len(mi) and len(Lg):
    ok = Lg[Lg[KC] >= 0.5 * med].Date; mm = mi[mi.Date.isin(ok)]
    cols = [c for c in mm.columns if c != 'Date' and mm[c].notna().sum() > 10]
    S['micronutrients_median_per_day'] = {c: r(mm[c].median(), 1) for c in cols}
    S['micronutrient_outliers'] = {c: f"max {mm[c].max():.0f} vs median {mm[c].median():.0f}" for c in cols if mm[c].median() > 0 and mm[c].max() > 40 * mm[c].median()}
    S['micronutrient_note'] = ('Medians of well-logged days. Many foods carry no micronutrient data, so these are minimums. '
                               'Skip any nutrient listed under outliers, which usually means a mis-keyed food, and anything the person says they do not track.')

# ---- food log
if a.foodlog:
    d = pd.read_csv(a.foodlog); d['Date'] = D(d.Date); d = d[(d.Date >= start) & (d.Date <= stat_end)].copy()
    d['Food Name'] = d['Food Name'].astype(str).str.strip(); names = sorted(set(d['Food Name']))
    m = {}
    if a.merges:
        for disp, raws in json.load(open(a.merges)).items():
            for raw in raws:
                hits = [nm for nm in names if re.search(raw[3:], nm, re.I)] if raw.startswith('re:') else [raw]
                for h in hits:
                    if h not in names: print(f'merge name not in log: {h!r}', file=sys.stderr)
                    m[h] = disp
    d['food'] = d['Food Name'].map(m).fillna(d['Food Name'])
    d['grams'] = d['Serving Qty'] * d['Serving Weight (g)'] if {'Serving Qty', 'Serving Weight (g)'} <= set(d.columns) else np.nan
    gf = d.groupby('food').agg(n=('Date', 'size'), days=('Date', 'nunique'), kcal=(KC, 'sum'), grams=('grams', 'sum')).sort_values('n', ascending=False)
    def top(col, k=8):
        tt = d[col].sum(); gg = d.groupby('food')[col].sum().sort_values(ascending=False).head(k)
        return {'total': r(tt, 0), 'top': [{'food': f, 'amount': r(v, 0), 'share_pct': r(v / tt * 100, 1), 'kg_eaten': r(gf.grams[f] / 1000, 1), 'times_logged': int(gf.n[f])} for f, v in gg.items()]} if tt else None
    S['food_log'] = {
        'entries': len(d), 'days_with_entries': int(d.Date.nunique()), 'entries_per_day': r(len(d) / max(d.Date.nunique(), 1), 1),
        'raw_names': len(names), 'foods_after_merges': int(d.food.nunique()), 'foods_logged_once': int((gf.n == 1).sum()),
        'most_logged': [{'food': f, 'times': int(v.n), 'days': int(v.days), 'kg_eaten': r(v.grams / 1000, 1)} for f, v in gf.head(15).iterrows()],
        'top_calorie_sources': [{'food': f, 'share_pct': r(v / d[KC].sum() * 100, 1)} for f, v in gf.kcal.sort_values(ascending=False).head(6).items()],
        'sources': {col: top(col) for col in (P, C, F) if col in d.columns},
        'micronutrient_sources': {col: top(col, 4) for col in ('Fiber (g)', 'Omega-3 (g)', 'Iron (mg)', 'Magnesium (mg)', 'Potassium (mg)', 'Calcium (mg)', 'Vitamin C (mg)', 'Zinc (mg)', 'Folate (mcg)', 'B12, Cobalamin (mcg)') if col in d.columns},
        'note': 'Shares are of the logged total. "kg_eaten" mixes cooked and raw weights when both names were merged.'}
    if a.names:
        gn = d.groupby('Food Name').agg(n=('Date', 'size'), p=(P, 'sum'), c=(C, 'sum'), f=(F, 'sum')).reset_index()
        keep = gn[(gn.n >= 2) | (gn.p > 0.004 * d[P].sum()) | (gn.c > 0.004 * d[C].sum()) | (gn.f > 0.004 * d[F].sum())].sort_values('Food Name')
        print('FOOD NAMES (count; protein/carbs/fat grams). Look for the same food under different names:')
        print(' | '.join(f"{rw['Food Name']} [{rw.n}; P{rw.p:.0f} C{rw.c:.0f} F{rw.f:.0f}]" for _, rw in keep.iterrows()))
        print()

js = json.dumps(S, indent=1, default=str, ensure_ascii=False)
if a.out: open(a.out, 'w').write(js)
print(js)
