# Website plan (not built)

An interactive map. This is a plan only.

## What a visitor can do

1. See the whole web as a graph: five unit types, nature, and the industry sections around them.
2. Click a unit to open its functions, then a function to open its workflows and tasks. The view zooms; it does not jump to a new page.
3. Colour tasks by lifecycle stage, or by score. Show merged and obsolete tasks as faded, with an arrow to what replaced them.
4. Pick a flow type (money, time, goods, energy, information, trust) to show only those links. Show measured, proxy and qualitative flows with different line styles, so a guess never looks like a measurement.
5. Open a task card: description, code, reach with its source, the editorial rating and its rationale, lifecycle history from git, and the bundles it belongs to.
6. Open a bundle page for a unit type, with the tasks, scores and the caveats from `scoring.md`.
7. See a timeline of lifecycle changes built from git history.

## Build

- Static site generated from `nodes/`, `output/` and `sources/` at build time. No database.
- Graph view with an open-source library (Cytoscape.js or similar). Task and bundle pages as plain HTML so they can be read without scripts.
- A GitHub Action runs `validate.py` and `score.py` on each pull request and rebuilds the site on merge.
- Each page shows the licence and the edit-on-GitHub link.

## Order of work

1. Task and unit pages, bundle pages, source list.
2. Zoomable graph for one unit.
3. Whole-map graph with flow filters.
4. Lifecycle timeline from git.

## Open questions

- How to show country variants of one task.
- Whether to show scores at all in public until more units are seeded, since two units are a small sample.
