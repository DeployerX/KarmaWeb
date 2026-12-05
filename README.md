# KarmaWeb

KarmaWeb is a web of every action in the world. The goal is to list each distinct kind of action people do, paid or unpaid, show how the actions connect, and plan how to automate or improve each one.

Public name: KarmaWeb. Repository: `DeployerX/KarmaWeb`. Maintained by Deployer X.

Live map: [deployerx.com/karmaweb](https://deployerx.com/karmaweb). The map reads [karmaweb.json](https://raw.githubusercontent.com/DeployerX/KarmaWeb/data/karmaweb.json). Fields are listed in `docs/data-api.md`.

This is an early draft. It holds the design, a schema, a validator, a scoring script and a small seed: one outpatient clinic and one urban Indian household broken down to tasks, plus a layer of the 21 industry sections and five more household segments. It does not cover the economy. Anything it does not know is marked as a gap, not filled in.

## Why work, and not money

Money records only the part of work that gets paid for. Cooking, caring for a relative, and filling in a form for a bill are work too. KarmaWeb treats work as the unit, and treats money, time, goods, energy, information and trust as things that move between pieces of work.

## The model

```
unit  ->  function  ->  workflow  ->  task
```

- **Unit**: who does the work. Five unit types, following the System of National Accounts 2008 institutional sectors: household (S14), business (S11 and S12), government (S13), nonprofit (S15), rest of world (S2). A unit is a type, such as "urban Indian household" or "outpatient clinic".
- **Function**: a standing job the unit has to do, such as "patient access" or "money management".
- **Workflow**: a repeatable sequence of tasks that delivers part of a function.
- **Task**: one kind of action. Paid tasks use a work-activity code from O*NET (Detailed Work Activities). Unpaid household tasks use the UN time-use classification ICATUS 2016.
- **Links** connect tasks, workflows and units, across unit boundaries. Cycles are allowed, and the seed has some (for example the loop between a household seeking care and a clinic giving it).
- **Industries** (ISIC Rev.4 sections A to U, with the matching Indian NIC 2008 codes) are a classification that groups business units. They are not the core of the map. They keep sector-level links built from published input-output data.
- **Value flows** are attributes on a link, not nodes: `money`, `goods_materials`, `time_labour` (marked paid or unpaid), `energy`, `information`, `trust`. Each flow says whether it is `measured`, a `proxy`, or `qualitative`. Inputs from nature come from one `nature-environment` node.
- **Lifecycle**: each task has a stage: `active`, `improved`, `automated`, `merged`, `obsolete` or `emerging`, with `since`, `merged_into`, `replaced_by`, a note, and whether the claim is `cited`, `plausible` or `editorial`. The validator checks that every `merged_into` and `replaced_by` points to a task that exists.

Longer notes: `docs/design.md`, `docs/links-method.md`, `docs/data-sources.md`.

## How the repository records change

Every node is one YAML file. When a task is split, merged, automated or retired, that is a commit that edits the file, with the evidence in the note. Over time the git history is a dated record of how human work is changing: which actions appeared, which fused into others, which software took over. Cite a source or mark the change `plausible`.

## Scoring and bundles

`scripts/score.py` gives each task a draft priority score from four inputs: how repetitive it is, how much manual effort it takes, how many people do it, and how automatable it is. A small bonus applies to unpaid work and to information work. A **project** is a bundle of the highest-scoring tasks for one kind of unit. The method, weights and weak points are in `scoring.md`. Results are in `output/`.

Two of the four inputs are editorial or loosely mapped: the automatability rating is a written judgement, and repetitiveness and manual effort come from the US O*NET occupation that most resembles the task. Read the caveats before using a number.

## What is in the repository

```
nodes/        data (CC BY-SA 4.0): one YAML file per node
schema/       JSON Schema for every node
sources/      source list with titles, publishers and links
vocab/        the O*NET and ICATUS entries the nodes use
data/         raw and extracted public statistics the numbers come from
scripts/      seed, build, validate, score and export scripts (MIT)
output/       generated scores and bundles
scoring.md    scoring method
website-plan.md   plan for an interactive map (not built)
```

## Run it

```
pip install -r requirements.txt
python3 scripts/validate.py   # checks schema, links, lifecycle pointers, sources, codes, sums
python3 scripts/score.py      # writes output/task_scores.csv and output/bundles.md
python3 scripts/export.py     # validates, scores, and writes karmaweb.json
```

`scripts/export.py` needs network access to read pull requests. The JSON it writes is published by `.github/workflows/publish-data.yml` and is not stored on `main`.

The data under `nodes/` was generated once by `scripts/seed*.py` from the files in `data/`; after that the YAML is the source of truth and is edited directly. `scripts/build_matrix.py` and `scripts/extract_onet.py` rebuild `data/` from the public sources and need network access.

## Contribute

Open a pull request that does one of these:

1. **Add a task** under an existing workflow, with a code from O*NET or ICATUS, an `ai_automatability` rating with a rationale, and a source for the reach figure.
2. **Add or correct a link**, with the flow type and whether it is measured, a proxy or qualitative.
3. **Add a country variant** of an existing task or segment, with its source.
4. **Change a lifecycle stage**, with the evidence.
5. **Add a unit** (another kind of business, household segment, public office or nonprofit).

Run `scripts/validate.py` before you open the pull request. Do not add a number without a source. Do not add personal or identifying details about real people or named households.

## Licences

- Data (`nodes/`), schema, documentation and this README: CC BY-SA 4.0. See `nodes/LICENSE` and `LICENSE.md`.
- Scripts (`scripts/`): MIT. See `scripts/LICENSE`.
- Files in `data/` and `vocab/` come from public sources and keep their own terms, listed in `LICENSE.md` and `docs/data-sources.md`. O*NET content is CC BY 4.0 and carries its attribution there.

`LICENSE.md` has not been checked by a lawyer.
