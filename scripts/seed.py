#!/usr/bin/env python3
"""Seed generator, part 3: merge the layers, write the mirrored links, write the YAML.

    python3 scripts/seed.py            # writes nodes/ and sources/sources.yaml

The two halves of a link are kept in step by this script: for each supplies_to it writes the
matching depends_on on the target, and for each outputs_to the matching inputs_from.
After the first run, edit the YAML directly. Re-running this script overwrites nodes/.
"""
import copy, os, shutil, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seed_sectors, seed_work

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCES = {
 "isic-rev4": ("ISIC Rev.4 structure (International Standard Industrial Classification of All Economic Activities)", "United Nations Statistics Division", "https://unstats.un.org/unsd/classifications/Econ/Download/In%20Text/ISIC_Rev_4_english_structure.txt", "data/isic_rev4_structure_UN.txt"),
 "nic-2008": ("National Industrial Classification 2008 (NIC-2008)", "Ministry of Statistics and Programme Implementation, India", "https://dge.gov.in/sites/default/files/2024-05/NIC_2008.pdf", "Identical to ISIC Rev.4 down to 4 digits; 5-digit sub-classes are national."),
 "naics-2022": ("North American Industry Classification System 2022", "US Census Bureau", "https://www.census.gov/naics/", "Optional cross-reference codes."),
 "sna-2008": ("System of National Accounts 2008", "United Nations et al.", "https://unstats.un.org/unsd/nationalaccount/docs/SNA2008.pdf", "Source of the institutional sectors S11-S15 and S2."),
 "eurostat-naio-cp1700": ("Symmetric input-output table at basic prices (product by product), naio_10_cp1700; EU27_2020, 2020, total use and imports", "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/naio_10_cp1700/", "data/eurostat_naio_10_cp1700_EU27_2020_raw.csv and _imports_raw.csv"),
 "eurostat-sbs-sc-ovw": ("Enterprise statistics by size class and NACE Rev.2 activity (from 2021), sbs_sc_ovw; EU27_2020, 2023", "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/sbs_sc_ovw/", "data/eurostat_sbs_sc_ovw_EU27_2023.csv"),
 "eurostat-isoc-e-diin2": ("Digital intensity by NACE Rev.2 activity, isoc_e_diin2; EU27_2020, 2024", "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/isoc_e_diin2/", "data/eurostat_isoc_e_diin2_EU27.csv"),
 "eurostat-ef-m-farmleg": ("Farm indicators by legal status, ef_m_farmleg; EU27_2020, 2020", "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/ef_m_farmleg/", "data/eurostat_ef_m_farmleg_EU27.csv"),
 "eurostat-env-ac-mfa": ("Material flow accounts, env_ac_mfa, domestic extraction; EU27_2020, 2022", "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/env_ac_mfa/", "data/eurostat_env_ac_mfa_DE_EU27_2022.csv"),
 "eurostat-nrg-bal-c": ("Complete energy balances, nrg_bal_c, final consumption by user group; EU27_2020, 2022", "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/nrg_bal_c/", "data/eurostat_nrg_bal_c_EU27_2022.csv"),
 "eurostat-hbs-str-t22x": ("Structure of consumption expenditure by COICOP, by age of the reference person (hbs_str_t225), by degree of urbanisation (hbs_str_t226) and in total (hbs_str_t211); EU27_2020, 2020", "Eurostat Household Budget Survey", "https://ec.europa.eu/eurostat/databrowser/view/hbs_str_t225/", "data/eurostat_hbs_str_t22*_EU27_2020.csv"),
 "eurostat-lfsa-egai2d": ("Employed persons by detailed occupation (ISCO-08 two digit level), lfsa_egai2d; EU27_2020, 2024, 15 years or over", "Eurostat Labour Force Survey", "https://ec.europa.eu/eurostat/databrowser/view/lfsa_egai2d/", "data/eurostat_lfsa_egai2d_EU27_2024.csv"),
 "mospi-hces-2022-23": ("Fact Sheet: Household Consumption Expenditure Survey 2022-23, Statement 5 (MPCE by item group)", "MoSPI, Government of India", "https://mospi.gov.in/sites/default/files/publication_reports/Factsheet_HCES_2022-23.pdf", "data/mospi_hces_2022_23_statement5.csv"),
 "mospi-tus-2024": ("Fact Sheet: Time Use Survey 2024 (January-December 2024)", "MoSPI, Government of India", "https://mospi.gov.in/sites/default/files/publication_reports/TUS_Factsheet_25022025.pdf", "data/mospi_tus_2024_selected.csv"),
 "icatus-2016": ("International Classification of Activities for Time-Use Statistics 2016", "United Nations Statistics Division", "https://unstats.un.org/unsd/demographic-social/time-use/icatus-2016/", "vocab/icatus_2016_used.yaml"),
 "onet-31-0": ("O*NET 31.0 Database (Detailed Work Activities, Work Context)", "National Center for O*NET Development, US Department of Labor", "https://www.onetcenter.org/database.html", "Licensed CC BY 4.0. data/onet_31_0_work_context_selected.csv and vocab/onet_dwa_used.yaml are extracts. O*NET is a trademark of the US Department of Labor, Employment and Training Administration."),
 "nejm-ai-ambient-scribe-2025": ("Ambient AI Scribes in Clinical Practice: A Randomized Trial (238 outpatient physicians, Nov 2024 - Jan 2025)", "NEJM AI", "https://ai.nejm.org/doi/full/10.1056/AIoa2501000", "doi:10.1056/AIoa2501000"),
 "jama-netw-open-ai-scribe-2025": ("Use of an AI Scribe and Electronic Health Record Efficiency (cohort study)", "JAMA Network Open 2025;8(10):e2537000", "https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2839929", "doi:10.1001/jamanetworkopen.2025.37000"),
 "pib-upi-decade-2026": ("Press release on a decade of UPI (launched 11 April 2016; 24,162 crore transactions in FY 2025-26)", "Press Information Bureau, Government of India, 30 April 2026", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2257087&lang=1&reg=3", ""),
}

def slug_dir(n, N):
    k = n["kind"]
    if k in ("economy", "unit_type", "natural_environment"): return "core"
    if k == "industry": return "sectors"
    if k == "unit": return "units"
    cur = n
    while cur["kind"] != "unit": cur = N[cur["parent"]]
    return os.path.join("work", cur["id"].replace("unit-", ""))

def mirror(N, fwd, back):
    for nid, n in list(N.items()):
        for l in n.get(fwd, []):
            t = N[l["id"]]
            m = copy.deepcopy(l); m["id"] = nid
            t.setdefault(back, []).append(m)

def main():
    N = {}
    N.update(seed_sectors.build_sector_layer())
    w = seed_work.build_work_layer()
    for k in w:
        assert k not in N, k
    N.update(w)
    mirror(N, "supplies_to", "depends_on")
    mirror(N, "outputs_to", "inputs_from")
    out = os.path.join(ROOT, "nodes")
    for sub in ("core", "sectors", "units", "work"):
        shutil.rmtree(os.path.join(out, sub), ignore_errors=True)
    for sub in ("nature",):
        shutil.rmtree(os.path.join(out, sub), ignore_errors=True)
    ORDER = ["id", "name", "kind", "level", "unit_type", "sna", "parent", "industries", "work_mode", "segment", "description", "codes", "classification",
             "typical_units", "score_inputs", "lifecycle", "spending_links", "metrics", "ai_needs", "country_variants",
             "supplies_to", "depends_on", "outputs_to", "inputs_from", "sources", "notes"]
    for nid, n in N.items():
        d = os.path.join(out, slug_dir(n, N)); os.makedirs(d, exist_ok=True)
        ordered = {k: n[k] for k in ORDER if k in n}
        extra = set(n) - set(ordered)
        assert not extra, (nid, extra)
        with open(os.path.join(d, nid + ".yaml"), "w") as f:
            f.write(f"# KarmaWeb node. Licence: CC BY-SA 4.0 (see ../../LICENSE). Schema: schema/node.schema.json\n")
            yaml.dump(ordered, f, sort_keys=False, allow_unicode=True, width=110, default_flow_style=False)
    os.makedirs(os.path.join(ROOT, "sources"), exist_ok=True)
    with open(os.path.join(ROOT, "sources", "sources.yaml"), "w") as f:
        f.write("# Registry of every source cited by a node. Keys are used in `sources`, `source` and `lifecycle.sources`.\n# Accessed 2026-12-05 unless noted. Licence: CC BY-SA 4.0 for this registry; each source keeps its own terms.\n")
        yaml.dump({k: {"title": v[0], "publisher": v[1], "url": v[2], "local_copy_or_note": v[3], "accessed": "2026-12-05"} for k, v in SOURCES.items()}, f, sort_keys=False, allow_unicode=True, width=110)
    print(len(N), "nodes written")

if __name__ == "__main__":
    main()
