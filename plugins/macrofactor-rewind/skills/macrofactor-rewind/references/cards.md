# Cards: what goes on each, and how to word it

Read this before writing `body.html`. The markup for every card is in
`assets/example-body.html`; this file is about content and judgement.

## Contents
1. Voice
2. The cards, in order
3. Cleaning food names
4. Choosing phases
5. When the data is patchy
6. Things that went wrong before

## 1. Voice

Write the way MacroFactor and evidence-based fitness coaches write: the app's own
terms, exact numbers, a short reason behind each one, and no judgement.

| Instead of | Write |
|---|---|
| You never missed a day | 212 of 212 days logged |
| 540,000 kcal eaten | Energy balance: almost exactly even |
| Hungriest day | Highest-intake weekday |
| Your burn rose as you ate more | Expenditure rose 300 kcal as intake went up |
| Chapters: Maintain, Gain, Hold | Phases: Maintenance, Gaining phase, Cut |
| Bullseye on 9 May | Closest day: 9 May |

- Use: intake, expenditure, trend weight, scale weight, energy balance, phase,
  target, rate of change (kg/wk), g/kg.
- Each card's headline states that person's finding, with a number in it where
  possible. A headline that would fit anyone ("Your macros") is a label, not a finding.
- Stay adherence-neutral, as the app does. Do not praise weight loss, low intake
  or "discipline", and do not scold misses. The targets card says there is no pass or fail.
- Do not hand out health or nutrition advice or say whether an intake is enough.
- Plain sentences. No jokes at the person's expense, no hype words.

## 2. The cards, in order

Drop any card whose data is missing. Keys below are in `stats.json`.

**Overview (hero)** — period, one-sentence arc of the phases, four tiles:
days logged, weigh-ins, different foods (`food_log.foods_after_merges`), steps.

**Consistency** — `logging`. Headline "N of M days logged". Say where the gaps
were if there are any, or the longest streak. The calendar is `{{HM}}`.
On a dark page say "Brighter squares are higher-intake days"; on a light page, "Darker".

**Calories** — `intake`, `energy_balance`, `expenditure`. If logging was complete,
lead with energy balance (mean intake against mean expenditure). If intake clearly
changed level, lead with that instead. Tiles: total kcal logged, highest intake
day, highest-intake weekday or days over a threshold, the peak month.

**Macros** — `intake.macro_split_pct_of_kcal`, per-day grams, totals in kg,
`{{MM}}` monthly small multiples, tiles for g/kg protein and the highest protein
and carb days, then one or two sentences on what moved between phases
(read `intake.by_month`). Order the split bar protein, fat, carbs.

**Protein / Carb / Fat sources** (needs the food log) — `food_log.sources`.
Top six foods by share of that macro, after merging names. Tiles: kg eaten of
two or three of them, or times logged. People like these most; get the names right.

**Micronutrients** (needs the food log for sources) — pick five to seven of
fibre, omega-3, iron, magnesium, potassium, calcium, vitamin C. Show the median
day and the top one or two contributing foods. Always include the "minimums"
note. Skip nutrients listed in `micronutrient_outliers` and anything the person
says they do not track (caffeine is a common one).

**Weight trend** — `trend_weight`, `scale_weight`. Headline "Trend weight: A to B kg"
in the export's unit. Mention the largest overnight scale change as the reason
trend weight is the number to watch. Tiles: highest and lowest scale weight, trend today.

**Expenditure** — `expenditure`. Start, peak, now, and what it moved with.

**Phases** — see section 4. Each row: name, trend weight start → end, dates,
intake and expenditure, days and rate in kg/wk.

**Targets** — `targets`. "Within 10% of your calorie target on N of M days",
tiles for within 5%, deviation, protein target days, and the closest day.
Keep the "No pass or fail here" line.

**Steps** — `steps`. Average, total, the monthly chart `{{ST}}`, highest day,
days over 10,000, most active weekday. Say if step data starts later than the period.

**Up next** — the goal in progress from `weight_goals` and the latest
`program_updates` row. Leave it out if there is no active goal.

**Footnote** — the period, anything that shapes the numbers (partial last day,
logged days only, medians, merged names), ending with
"Unofficial: not made by, affiliated with or endorsed by MacroFactor."

## 3. Cleaning food names

The same food is usually logged under several names, which splits its count and
its share. Run `analyze.py --names`, read the list, and write `merges.json`:

```json
{
  "Chicken breast": ["Chicken Breast Grilled Boneless Skinless", "Chicken Breast Boneless Skinless Raw"],
  "Whey protein": ["re:whey"],
  "Jasmine rice": ["Jasmine Rice", "Jasmine Rice, Cooked in Unsalted Water"]
}
```

- Merge names that are the same item: cooked/raw/grilled versions, spelling
  variants (Weet-Bix, Weetbix), brand duplicates of one product, fresh/frozen.
- Combine every whey flavour and brand as "Whey protein". For a protein-source
  ranking that is what people mean.
- Do not merge different products into a category on your own (all milks, all
  breads). It changes the ranking a lot. Keep them split by type, tell the person
  the combined figure, and let them choose.
- Give one-off long names a short display name by listing them alone:
  `"Greek yoghurt": ["Authentic Greek Yoghurt Natural 1kg Tub"]`.
- Tell the person which merges you made. Counts from reading names can be off by one or two.

## 4. Choosing phases

Use the `Weight Goals` sheet for the person's own goal dates and types, then
check them against what trend weight and intake did. Three to five phases is
right; merge short ones.

- Name by what the app goal was: Maintenance, Gaining phase, Cut.
- If the goal type and the data disagree (a "maintenance" goal during which trend
  weight rose 3 kg), name it by the data and say in your reply that you did, so
  they can rename it.
- Get each phase's numbers from `analyze.py --phases A:B,C:D`. Use the intake
  median when logging was patchy, the mean otherwise, and say which in the card's note.
- End the last phase on the last complete day.

## 5. When the data is patchy

Check `logging.days_unlogged` and `logging.likely_partial_days` first. If more
than a handful of days are missing or partial:

- Use medians of logged days for intake (`build.py --monthly median`) and say
  "median logged day" on the card. Averages would be dragged down by half-logged days.
- Say "logged" on totals ("540,000 kcal logged").
- Do not show a "lowest intake" tile. The lowest days are almost always
  incomplete logs, and a low number can read as an achievement.
- Caveat expenditure: the estimate is computed from logged intake, so unlogged
  days pull it down, and a rise can partly reflect better logging.
- Energy balance over the whole period is not meaningful. Lead the calories card
  with the change in intake level instead.

Also: if the export starts well before the period you are covering, say which
dates you used. If the last day is still in progress, pass `--partial-last-day`.

## 6. Things that went wrong before

- **Counting names as frequency.** The quick export's `History` sheet lists each
  food once. It cannot say how often a food was eaten. Rankings need the food log.
- **A Spotify-style story.** A full-screen, colour-blocked, tap-through version
  was rejected as too derivative. Keep the app-style cards.
- **Unreliable nutrients.** A caffeine stat was removed because the person barely
  tracks it. Ask or leave out anything with thin coverage.
- **Ambiguous per-day figures.** "About 14 a day" next to a food ranking confused
  the reader. Say what is being counted: "You logged 2,900 items, about 14 a day".
- **Removing objects from the video.** Erasing a tripod left holes in the
  person's arm where it passed behind. Do not offer object removal.
- **Looking official.** An early cover put "MACROFACTOR" at the top in a typeface
  picked to resemble their wordmark. That reads as an official product, so the
  default is now a neutral title plus a plain "Tracked with MacroFactor ·
  unofficial" credit. No logo, no app artwork, name spelled "MacroFactor".
