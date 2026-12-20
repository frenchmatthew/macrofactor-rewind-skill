# Rewind for MacroFactor data (unofficial)

> **Unofficial community project.** Not made by, affiliated with, sponsored by or
> endorsed by MacroFactor or Stronger By Science Technologies LLC. "MacroFactor"
> is their trademark and is used here only to say which app's export this reads.

A Claude skill that turns your own MacroFactor data export into a year-in-review:

- a scrolling page of dark, app-style stat cards with charts
- the same cards as 1080×1350 images, ready for an Instagram carousel
- an optional cover video: your own clip with the title and a fan of cards on it

It uses no MacroFactor logo, wordmark, screenshots or artwork, and everything it
produces is labelled unofficial.

## Examples

Two finished rewinds on Instagram:

- [A 2026 rewind in the default blue](https://www.instagram.com/p/DhJgp5xE78e/) by
  [@comeup_diaries](https://www.instagram.com/comeup_diaries/)
- [A 2026 rewind with the pink accent](https://www.instagram.com/p/DhLr0RkEvXG/)

Both covers were made before the title was changed to the neutral, credited
version the skill produces now.

## What you need

| | Needed? | Where to get it |
|---|---|---|
| Full export (`.xlsx`) | Yes | In the app: More › Data Management › Data Export › Quick Export |
| Food log (`.csv`) | For the food cards | Same screen, Granular Export, with the food log selected |
| A short clip of you | For the cover video | Any portrait phone video |

You also need a Claude plan that can run code and create files, since the skill
runs Python scripts to analyse the export and render the images.

## Install

Pick whichever fits how you use Claude.

**From this repo as a marketplace (gets updates).** In the Claude app, open the
Plugins page, choose Add › Add marketplace, and enter this repository's URL.
Then install "macrofactor-rewind" from it.

**In Claude Code.**

```
/plugin marketplace add frenchmatthew/macrofactor-rewind-skill
/plugin install macrofactor-rewind@macrofactor-rewind
```

**As a single file.** Download [`dist/macrofactor-rewind.skill`](dist/macrofactor-rewind.skill)
and add it from the Plugins page with Add › Upload plugin.

On Team and Enterprise plans, whether you can add a marketplace or upload a
skill depends on your organisation's settings.

## Use

Start a chat, attach your export files (and a clip if you want the cover), and say
something like:

> Make a rewind of my MacroFactor data. Pink accent, dark theme.

Claude will pick the date range, merge duplicate food names, work out your
phases, write the cards, and send back the page, the images and a zip. It tells
you every judgement call it made so you can correct it. Expect a few rounds of
small changes.

## What's on the cards

Overview · logging consistency · calories and energy balance · macros by month ·
top protein, carb and fat sources · micronutrients · weight trend · expenditure ·
phases · target accuracy · steps · next goal.

Cards are dropped when the data for them is missing.

## Good to know

- **Your data stays in your chat.** Nothing in this repo phones home, and the
  skill only reads the sheets the cards need. It ignores your notes and profile.
- **Body weight appears on three cards.** Whether to post those is up to you;
  ask Claude for versions without the numbers.
- **Micronutrient figures are minimums.** Many foods in any log have no
  micronutrient data, so the cards say so and are not a measure of adequacy.
- **Patchy logging is handled, not hidden.** With lots of unlogged days the
  skill switches to medians of logged days and says so on the page.
- **Claude cannot post to Instagram for you.** You download the zip and add the
  files to a carousel in order.
- **The cover does not use MacroFactor's branding.** The title is neutral and
  the app is credited once in plain text: "Tracked with MacroFactor · unofficial".

## Security and privacy

**Read this before installing any skill, including this one.** A skill contains
scripts that Claude runs for you. In the Claude apps they run in a sandbox; in
Claude Code they run on your own computer with your permissions. Only install
skills from sources you trust, and feel free to read the five short Python files
in `scripts/` first.

What this one does and does not do:

- The scripts only read the files you give them and write new files next to
  them. They make no network requests, send nothing anywhere and run no shell commands
  beyond calling `ffmpeg` for the cover video.
- The page it builds loads one outside resource, the Manrope font from Google
  Fonts. Nothing else is fetched, and there are no trackers or analytics.
- The cover video is written without the source clip's metadata, since phone
  videos can embed where they were filmed.
- Your export holds more than the cards show: body weight, notes you typed, and
  profile details such as your birthday. The skill ignores the notes and profile,
  but the whole file still goes to Claude when you attach it, under whatever
  data settings your Claude account has. If someone else runs the skill for
  you, they see the whole file too.
- What you post is public. The weight, phases and next-goal cards show your
  body weight.

To pin a version you have reviewed, add the marketplace at a tag, for example
`/plugin marketplace add frenchmatthew/macrofactor-rewind-skill#v1.0.0`.

Found a problem? Please open an issue.

## Staying on the right side of MacroFactor

This project exists because people like the app. It is built to stay clear of
anything that could be mistaken for theirs:

- Every page, cover and suggested caption says it is unofficial.
- The name is written "MacroFactor", as their brand guidelines ask.
- No logo, monogram, app screenshots, icons or illustrations are used, and the
  cover does not imitate their wordmark.
- It only reads files you exported yourself with the app's Data Export. It never
  logs in to, scrapes or automates the app or website.
- It is free. Please do not sell rewinds made with it.
- If you are a MacroFactor affiliate or partner, their
  [brand guidelines](https://macrofactor.com/brand-guidelines/) apply to what you post.

If you are from MacroFactor and would like something changed or removed, open an
issue and it will be dealt with promptly.

## What's in the repo

```
.claude-plugin/marketplace.json            catalog, so the repo works as a marketplace
plugins/macrofactor-rewind/
  .claude-plugin/plugin.json               plugin manifest
  skills/macrofactor-rewind/
    SKILL.md                               the workflow Claude follows
    references/cards.md                    what goes on each card and how to word it
    scripts/                               analysis, page build, images, cover video, zip
    assets/                                page template, example card layout, fonts
dist/macrofactor-rewind.skill              the same skill as one uploadable file
```

If you change the skill, rebuild `dist/macrofactor-rewind.skill` so the two stay in step.

## Licence and credits

Code and instructions: MIT, see [LICENSE](LICENSE).
Fonts: [Manrope](https://github.com/sharanda/manrope) and
[Archivo](https://github.com/Omnibus-Type/Archivo), both under the SIL Open Font
License; their licence texts are in the skill's `assets/` folder.
"MacroFactor" is a trademark of Stronger By Science Technologies LLC, used here
only to identify the app whose export the skill reads. No affiliation or
endorsement is implied.
