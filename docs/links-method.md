# How links are built

There are two kinds of links.

1. **Sector links** between industry sections (A to U) and the institutional unit types. They are computed by `scripts/build_matrix.py` from public statistics, so they carry real numbers.
2. **Work links** between tasks, workflows and units. They were written by hand. Most are `qualitative` and have `strength: unrated`. They record that one task hands something to another, not how much.

Every link is stored on both ends (`supplies_to` on the source, `buys_from` on the target, `outputs_to` and `inputs_from` for work links), and `validate.py` checks the two copies match. A pair of nodes can have one link per layer.

## Sector link layers

| Layer | From to | Source | What the coefficient is |
|---|---|---|---|
| intermediate | section to section | Eurostat input-output table naio_10_cp1700, EU27 2020, product by product, total use at basic prices | share of the buyer's inputs; share of the seller's intermediate sales |
| labour | household to section | same table, row D1 (compensation of employees) | share of the section's output; share of all compensation |
| consumption | section to household, government, nonprofit | same table, columns P3_S14, P3_S13, P3_S15 | share of that unit type's spend; share of the section's total use |
| export | section to rest of world | same table, column P6 | share of total exports; share of the section's total use |
| import | rest of world to section | same table, imports | share of the buyer's inputs |
| nature | nature to A and B | Eurostat material flow accounts, domestic extraction, EU27 2022 | share of total extraction |
| energy | D to users | Eurostat energy balances, final consumption by user group, EU27 2022 | share of final energy use |

CPA product codes in the table are summed to ISIC sections by the first letter of the code. The table is EU27, not India and not global. An Indian input-output table was not found in a form that could be downloaded and used here.

## Inclusion rule and strength bands

An intermediate, consumption, export or import link is kept when either share is at least 5%. Labour links are kept when compensation is at least 5% of the section's output.

Strength is `high` when the larger of the link's shares is at least 20%, `medium` at 10% to under 20%, and `low` below 10%. The thresholds are a choice made for this draft. The coefficients are stored next to the band so anyone can apply a different rule.

## Flow kinds

| Flow | How it is filled |
|---|---|
| money | measured, from the table (million EUR) |
| time_labour | measured as money (compensation) on labour links; `paid: true` for employment. For households, the seed adds unpaid time as a `proxy` using India Time Use Survey 2024 minutes per person per day, which is a different geography from the EU27 money flows |
| goods_materials | `qualitative` on sector links from the extractive and manufacturing sections; nature links carry tonnes |
| energy | measured in TJ on energy links; `qualitative` elsewhere |
| information | `qualitative`, except a `proxy` for section J |
| trust | not quantified anywhere in the draft |

## Things to know when reading the numbers

- The energy link from `isic-d` stands for the energy system as a whole, not only electricity and gas supply.
- Transport energy includes private transport, because the energy balance classes it by use.
- Labour for section T (households as employers) is 100% of its output.
- Section U (extraterritorial bodies) has no flows.
- Own-sector flows (a section buying from itself) are in `data/sector_links_EU27.json` under `own_sector_flows` and are not drawn as links.
