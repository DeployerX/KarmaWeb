# Scoring

`scripts/score.py` gives every task a priority score between 0 and 1. It is a way to order tasks for a first look. It is not a measurement of savings or of how much time anyone spends.

## Formula

```
score = 0.30 * automatability
      + 0.25 * repetitiveness
      + 0.25 * reach
      + 0.20 * manual_effort
      + 0.05 * [task is unpaid work]
      + 0.05 * information_share
(capped at 1)
```

| Input | Meaning | Source | Scale |
|---|---|---|---|
| automatability | How well current software or machines could do the task | **Editorial** rating 1 to 5 with a written rationale on each task | (rating - 1) / 4 |
| repetitiveness | Whether the task repeats in the same way | O*NET 31.0 Work Context 4.C.3.b.7 "Importance of Repeating Same Tasks", for the proxy occupation | (value - 1) / 4 |
| manual_effort | How much the task is done with hands and body | O*NET Work Context 4.C.2.d.1.g "Spend Time Using Your Hands to Handle, Control, or Feel Objects, Tools, or Controls" for the proxy occupation | (value - 1) / 4 |
| reach | How many people do it | Paid tasks: share of employed persons in the matching ISCO-08 group (Eurostat LFS). Unpaid tasks: share of the population taking part on a normal day (India Time Use Survey 2024) | log10, scaled 0 to 1 within the same work mode |
| unpaid bonus | Unpaid work is mostly outside the market and rarely served by software | task field `work_mode` | 0.05 or 0 |
| information_share | Share of the task's O*NET Detailed Work Activities that are information work (groups 4.A.1 information input, 4.A.2 mental processes, 4.A.3.b computers and documenting) | task classification | 0 to 1, times 0.05 |

The weights are a judgement. They are in one place at the top of `score.py` so they can be changed and argued about.

## Editorial automatability rubric

| Rating | Meaning |
|---|---|
| 1 | Needs judgement, touch or trust that no current system supplies |
| 2 | Software helps a person with a small part |
| 3 | Software can do much of it with frequent human correction |
| 4 | Software can do most of it; a person reviews or handles exceptions |
| 5 | Already done by software at scale, or a fixed rule can do it |

The rubric was written after the seed ratings were made, so the seed ratings should be re-read against it. Each rating has a one-line rationale in the task's YAML. If you disagree, change the rating and the rationale in a pull request.

O*NET also publishes "Degree of Automation" (4.C.3.b.2) for each occupation. It is kept in `data/onet_31_0_work_context_selected.csv` for reference and is not scored, because it describes how automated US workers say their job is today, not how automatable it could be.

## Which tasks are scored

- `active`, `improved`, `emerging`: scored and eligible for bundles.
- `automated`: scored, shown, left out of bundles because the work is already done.
- `merged`, `obsolete`: not scored. The task they were merged into or replaced by carries the work.

## Bundles

A bundle is the five highest-scoring eligible tasks of one unit. A KarmaWeb project is a bundle for a unit type: for example the clinic's scheduling, record and supply tasks, or a household's bill and budget tasks. `output/bundles.md` lists the bundles with the reason each task ranks where it does. Bundle scores are only comparable inside the same unit, because reach is scaled within the work mode.

## Cycles

`score.py` also lists the groups of tasks that feed each other in a loop. The score does not use them. They show where changing one task changes the others.

## Known weaknesses

1. **Proxy occupations.** O*NET describes US occupations. Repetitiveness and manual effort belong to the occupation, not to the task. Unpaid household tasks borrow the occupation that does the same work for pay (for example a cook for cooking). A person at home does not work like a paid cook.
2. **Reach is an upper bound and mixes geographies.** Paid reach is the share of the EU27 workforce in the occupation group. Unpaid reach is the India participation rate for the activity division, which is wider than the single task. Within a work mode, many tasks therefore share one reach value, and the log scaling puts the largest group at 1. In the seed, most household tasks sit at the top reach value for this reason.
3. **Automatability is editorial.** No published dataset rates these specific tasks.
4. **Weights are a choice.** A different weighting would reorder the middle of the list.
5. **No cost or time saved.** The score ranks. It does not estimate the value of automating a task.
6. **Small sample.** The seed has 44 tasks in two units.
