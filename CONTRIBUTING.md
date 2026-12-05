# Contributing

KarmaWeb is maintained by Deployer X. Changes are pull requests that edit the YAML under `nodes/`. Run `python3 scripts/validate.py` before you open one. The same check runs on every pull request.

## Add a node

A node is one YAML file. The file name is the id plus `.yaml` (for example `task-hh-cook-meals.yaml`). Put it next to its parent: a function under its unit, a workflow under its function, a task under its workflow, a unit under `nodes/units/`.

Every node needs `id`, `name`, `kind`, `parent` and `description`. A task also needs `work_mode`, a classification code, `score_inputs` and a `lifecycle`. Paid tasks use an O*NET Detailed Work Activity id. Unpaid household tasks use an ICATUS 2016 code. The parent must already exist and be the right kind. Ids stay the same once published; a merge or retirement changes the lifecycle, not the id.

Read `docs/design.md` and `schema/node.schema.json` for the fields.

## Add a link

Work links sit on both ends: `outputs_to` on the source and `inputs_from` on the target, with the same flows. Sector links use `supplies_to` and `depends_on`. Name the flow (`money`, `goods_materials`, `time_labour`, `energy`, `information` or `trust`) and say whether it is `measured`, a `proxy` or `qualitative`. A measured or proxy flow needs the published figure. A qualitative flow has no number.

## Add a country or household variant

- **Country variant of an existing node.** Add an entry under `country_variants` with the two-letter country code, any local classification codes, a note, and `sources`. See `unit-clinic-outpatient` for the shape.
- **Household variant.** Add a new unit under the household unit type, with a `segment` (country, location, life stage) and, when you include spending, `spending_links` whose shares come from a published survey and add up. Do not copy another segment's numbers into a new place.

## Cite sources, and do not invent numbers

Every figure needs a source key that exists in `sources/sources.yaml` (title, publisher, link). Add the key to the node, the link, the metric or the variant. If a number is not in a published source, leave it out or mark the statement qualitative or editorial. Do not estimate a count, a share, a rate or a year. Do not add personal or identifying details about real people or named households.
