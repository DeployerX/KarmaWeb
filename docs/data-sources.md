# Data sources

All figures in `nodes/` come from the sources below, or are marked as editorial or qualitative. Titles and links are in `sources/sources.yaml`. Raw or extracted copies are in `data/`. Statistics were pulled in December 2026.

| File in `data/` | Source | What it gives |
|---|---|---|
| `isic_rev4_structure_UN.txt` | United Nations Statistics Division, ISIC Rev.4 | Sections A to U and divisions. NIC 2008 matches ISIC Rev.4 to 4 digits, and the section and division match was re-checked in `code_verification.md` |
| `eurostat_naio_10_cp1700_*` | Eurostat | Input-output table, EU27 2020: sector links |
| `section_flows_EU27_2020.csv`, `sector_links_EU27.json` | derived by `build_matrix.py` | the 21 by 21 flow matrix and the link list |
| `eurostat_sbs_sc_ovw_EU27_2023.csv` | Eurostat | micro enterprises by section (0 to 9 persons employed) |
| `eurostat_isoc_e_diin2_EU27.csv` | Eurostat | share of enterprises with at least basic digital intensity, sections C to N only |
| `eurostat_ef_m_farmleg_EU27.csv` | Eurostat | farm holdings, section A |
| `eurostat_env_ac_mfa_DE_EU27_2022.csv` | Eurostat | domestic extraction of materials |
| `eurostat_nrg_bal_c_EU27_2022.csv` | Eurostat | final energy use by user group |
| `eurostat_hbs_str_t211`, `t225`, `t226` | Eurostat Household Budget Survey | spending shares for the EU household segments, by age of reference person and by degree of urbanisation. Some cells are flagged as estimates |
| `eurostat_lfsa_egai2d_EU27_2024.csv` | Eurostat Labour Force Survey | employed persons by ISCO-08 two-digit group, used for paid-task reach |
| `mospi_hces_2022_23_statement5.csv` | MoSPI, Household Consumption Expenditure Survey 2022-23 | spending shares of 12 item groups, urban and rural India (each adds to 100) |
| `mospi_tus_2024_selected.csv` | MoSPI, Time Use Survey 2024 | minutes per person per day and participation rates by activity division |
| `onet_31_0_work_context_selected.csv`, `vocab/onet_*` | O*NET 31.0, National Center for O*NET Development, US Department of Labor | work-activity codes and the Work Context values for 13 occupations |
| `vocab/icatus_2016_used.yaml` | United Nations, ICATUS 2016 | time-use activity codes |

Lifecycle notes cite three public items: an NEJM AI trial of ambient AI scribes, a JAMA Network Open cohort study on AI scribes and record-keeping effort, and a Press Information Bureau release on a decade of UPI.

## Attribution

- This product includes information from the O*NET 31.0 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA). Used under the CC BY 4.0 license. O*NET is a trademark of USDOL/ETA. KarmaWeb has modified and added to this information, and USDOL/ETA has not approved or endorsed the modified content.
- Eurostat data are reused under the Eurostat reuse policy (source acknowledged).
- MoSPI fact sheets are Government of India publications; check their terms for reuse beyond citing the figures.

## What is estimated or editorial

- The AI-automatability rating on each task.
- The mapping of HCES and COICOP spending groups to industry sections.
- The mapping of each task to a proxy O*NET occupation and an ISCO group.
- Lifecycle years marked `plausible`.
- Life stage of EU household segments, which is a proxy based on the age of the reference person.

## Gaps

- No Indian input-output table, so sector links are EU27 2020.
- Time use is from India only. EU time-use data (HETUS) was not pulled.
- Reach for paid tasks is EU27; for unpaid tasks it is India, at activity-division level.
- Digital intensity covers sections C to N only.
- Household segments by metro or town, household size, and culture or region are not seeded. HCES does not separate festivals or rituals.
- Trust and information flows are not quantified, apart from one proxy.
- Only two units are decomposed to tasks.
- OECD inter-country input-output tables could not be fetched (the site refused the request), so Eurostat was used.
