# Live map data

The live map at [deployerx.com/karmaweb](https://deployerx.com/karmaweb) reads one file:

https://raw.githubusercontent.com/DeployerX/KarmaWeb/data/karmaweb.json

That URL is the `data` branch. The branch holds only `karmaweb.json`. Nothing else in the repository reads it. `scripts/export.py` builds the file from the YAML under `nodes/`. `.github/workflows/publish-data.yml` runs the validator, then the export, and force-pushes that one file. If validation fails, the previous file stays.

The action runs on every push to `main`, every hour, when a pull request is opened, reopened, updated, edited or closed, and when someone starts it by hand. A push, the hourly run, and a manual run on `main` record the tip of `main` in `commit`. A pull request run records that pull request's head commit, after the same validation.

`schema_version` is `"0"`, the current shape of this file. Keys are sorted so a rebuild that changes nothing but `generated_at` stays easy to diff. The file is kept under 2 MB.

## Top-level fields

| Field | Meaning |
|---|---|
| `schema_version` | `"0"` |
| `generated_at` | UTC time of the build, to the second, ending in `Z` |
| `commit` | Full git SHA of the commit whose node files were exported |
| `stats` | Counts for the whole map. See below |
| `nodes` | One object per node, sorted by `id` |
| `links` | One object per forward link. Mirror links are left out |
| `in_progress` | Node ids touched by open pull requests |
| `recent_changes` | The last 15 merged pull requests, newest first |

## stats

`nodes_by_level` counts nodes by kind. That kind is the level in the map: `economy`, `unit_type`, `natural_environment`, `industry`, `unit`, `function`, `workflow`, `task`. Missing kinds are `0`.

`nodes_by_industry_level` counts industry nodes by the `level` field on the file: `sector`, `division`, `class`.

`nodes_by_unit_type` counts nodes that set `unit_type`: the five unit-type nodes and the unit nodes (`household`, `business`, `government`, `nonprofit`, `rest_of_world`). Tasks and workflows under a unit are not counted again here.

`tasks_by_lifecycle_stage` counts tasks in each stage: `active`, `improved`, `automated`, `merged`, `obsolete`, `emerging`.

`tasks_improved_or_automated_percent` is the share of all tasks whose stage is `improved` or `automated`, in percent, to one decimal place. Merged and obsolete tasks stay in the denominator.

`contributors` is the number of distinct commit authors on the exported commit, counted by author email. Names are not included.

`open_pull_requests` is the number of open pull requests on the repository, including ones that do not touch a node.

## nodes

Each node has:

| Field | Meaning |
|---|---|
| `id` | Node id. The file name is `{id}.yaml` |
| `name` | Display name |
| `kind` | Map level. Same values as `stats.nodes_by_level` |
| `level` | Industry level (`sector`, `division`, `class`), or null |
| `parent` | Parent id, or null for the economy |
| `unit_type` | `household`, `business`, `government`, `nonprofit`, `rest_of_world`, or null |
| `description` | The description from the YAML |
| `codes` | The `codes` object (ISIC, NIC, and so on), or null |
| `lifecycle_stage` | `active`, `improved`, `automated`, `merged`, `obsolete`, `emerging`, or null |
| `merged_into` | Task this one was folded into, or null |
| `replaced_by` | Task that replaced this one, or null |
| `automation_status` | The lifecycle stage. Null when the node has no lifecycle |
| `priority_score` | The task score from `scripts/score.py`, from 0 to 1, or null. Merged and obsolete tasks are not scored |
| `sources` | Source titles and URLs only, from the node's `sources` and from `lifecycle.sources` |
| `github_url` | Link to the YAML file at `commit` |

Scores are copied from `output/task_scores.csv` after `scripts/score.py` runs. The weights are unchanged. See `scoring.md`.

## links

Each link is one `supplies_to` or `outputs_to` entry. The matching `depends_on` or `inputs_from` mirror is not repeated.

| Field | Meaning |
|---|---|
| `source` | Node the link starts from |
| `target` | Node the link points to |
| `relation` | `supplies_to` (sector layer) or `outputs_to` (work layer) |
| `layer` | Sector-account layer (`intermediate`, `labour`, `consumption`, `export`, `import`, `nature`, `energy`), or null |
| `flow_types` | Flow types on the link, sorted: `money`, `goods_materials`, `time_labour`, `energy`, `information`, `trust` |
| `basis` | Distinct evidence marks on those flows, sorted: `measured`, `proxy`, `qualitative` |
| `strength` | `high`, `medium`, `low`, `unrated`, or null |
| `flows` | One object per flow, with `type`, `basis`, and `paid` when the YAML sets it |

Measured amounts stay in the YAML. This file records the type and whether the flow is measured, a proxy, or qualitative.

## in_progress

Open pull requests that add, edit, rename or delete a file under `nodes/`. One entry per node id:

| Field | Meaning |
|---|---|
| `id` | Node id, from the YAML file name |
| `pull_requests` | Each open pull request that touches it: `number`, `title`, `url` |

A pull request that does not touch a node is counted in `stats.open_pull_requests` and is not listed here. Titles and URLs come from the GitHub API.

## recent_changes

The 15 most recently merged pull requests. Each one has:

| Field | Meaning |
|---|---|
| `number` | Pull request number |
| `title` | Title |
| `url` | Pull request URL |
| `merged_at` | UTC merge time from GitHub |
| `nodes` | Node ids whose files changed, sorted. Empty if the pull request did not touch `nodes/` |

## Build it locally

```
pip install -r requirements.txt
python3 scripts/export.py
```

The script writes `karmaweb.json` in the repository root and prints the `stats` object. That file is not committed on `main`. The `data` branch is the copy that the map reads.
