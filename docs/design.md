# Design notes

## Node kinds

| Kind | Meaning | Parent |
|---|---|---|
| economy | the root | none |
| unit_type | one of five SNA institutional sector types | economy |
| natural_environment | source of natural-resource inputs | economy |
| industry | ISIC section, division or class, as a classification | economy or an industry |
| unit | a kind of household, business, government body or nonprofit | a unit_type; lists the `industries` it belongs to |
| function | a standing job of a unit | a unit |
| workflow | a repeatable sequence of tasks | a function |
| task | one kind of action | a workflow |

Every node needs `id`, `name`, `kind`, `parent` and `description`. `schema/node.schema.json` lists the rest. A task also needs `work_mode` (paid or unpaid), a classification code, `score_inputs`, and a `lifecycle`.

## Why units, not sectors

Industry sections group businesses by what they sell. They say little about the work inside, and they leave out all unpaid work. A clinic and a household both book appointments, pay bills and keep records. Putting those tasks under units lets the same kind of task be seen in many places, and lets a link run from a household task to a clinic task.

## Task vocabulary

- Paid work: O*NET Detailed Work Activities (DWA ids), grouped under the 41 generalized work activities. A task lists one or more DWAs.
- Unpaid household work: ICATUS 2016 codes for unpaid domestic work, caregiving and volunteering (divisions 3x and 4x).
- A task with no good code should say so in its description. Do not force a code.

## Household segments

The household unit type is split by location, life stage, household size and culture or region. Only the segments that have a published spending breakdown are seeded: urban and rural India (HCES 2022-23) and four EU groups (HBS 2020: reference person under 30, 30 to 44, 60 and over, and cities). Each carries spending links by item group, and the shares are checked to add up to 100.

## Lifecycle

| Stage | Meaning |
|---|---|
| active | people do it, with ordinary tools |
| improved | still done by people, with better tools |
| automated | software or a machine does it, and people handle exceptions |
| merged | folded into another task (`merged_into`) |
| obsolete | no longer needed, replaced by something (`replaced_by`) |
| emerging | new, or newly feasible |

`since` is required for every stage except active. `evidence` is `cited` (needs `sources`), `plausible` or `editorial`. All six stages appear in the seed.

## Identifiers

Ids are lower-case with hyphens and start with the kind: `task-clinic-schedule-appointment`, `isic-i`, `unit-household-in-urban`. An id never changes. When a task is merged or retired, its file stays and its stage changes, so history and pointers keep working.
