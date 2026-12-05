#!/usr/bin/env python3
"""Derive the sector-layer links of KarmaWeb from public data.

Inputs (all in data/, extracted from Eurostat's public API; see docs/data-sources.md):
  eurostat_naio_10_cp1700_EU27_2020_raw.csv          symmetric input-output table, total use
  eurostat_naio_10_cp1700_EU27_2020_imports_raw.csv  same table, imports only
  eurostat_env_ac_mfa_DE_EU27_2022.csv               domestic extraction of materials
  eurostat_nrg_bal_c_EU27_2022.csv                   final energy consumption by user group

Outputs:
  data/section_flows_EU27_2020.csv    21x21 matrix of intermediate flows (supplier row -> user column)
  data/sector_links_EU27.json         every derived link, with measured coefficients and bands

Nothing is estimated. Every number is a sum or a ratio of published cells.
Run `python3 scripts/build_matrix.py`. Use --fetch-note to see how the raw files were obtained.
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda f: os.path.join(ROOT, "data", f)
SECTIONS = list("ABCDEFGHIJKLMNOPQRSTU")

MIN_SHARE = 0.05     # include a link when either share is >= 5%
HIGH, MEDIUM = 0.20, 0.10   # strength bands on the larger of the shares

def section_of(cpa):
    """CPA 2008 product code -> ISIC Rev.4 section letter (the two share section letters)."""
    if not cpa.startswith("CPA_") or cpa == "CPA_TOTAL":   # CPA_TOTAL is a total row, not a product
        return None
    return cpa[4]

def band(x):
    return "high" if x >= HIGH else "medium" if x >= MEDIUM else "low"

def read_io(path):
    """Return dict[(column_code, row_code)] -> float."""
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["value_MIO_EUR"] != "":
                out[(r["prd_use_column"], r["prd_ava_row"])] = float(r["value_MIO_EUR"])
    return out

def cols(sec):  # CPA columns of a section present in the table
    return [c for c in {k[0] for k in TOT} if section_of(c) == sec]

TOT = read_io(D("eurostat_naio_10_cp1700_EU27_2020_raw.csv"))
IMP = read_io(D("eurostat_naio_10_cp1700_EU27_2020_imports_raw.csv"))

def sec_sum(table, col_sec=None, row_sec=None, col_code=None, row_code=None):
    s = 0.0
    for (c, r), v in table.items():
        if col_code is not None and c != col_code: continue
        if row_code is not None and r != row_code: continue
        if col_sec is not None and section_of(c) != col_sec: continue
        if row_sec is not None and section_of(r) != row_sec: continue
        s += v
    return s

def main():
    links = []
    # ---- intermediate flows: supplier section i -> user section j -----------------
    Z = {(i, j): 0.0 for i in SECTIONS for j in SECTIONS}
    for (c, r), v in TOT.items():
        i, j = section_of(r), section_of(c)
        if i in SECTIONS and j in SECTIONS:
            Z[(i, j)] += v
    with open(D("section_flows_EU27_2020.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["supplier\\user"] + SECTIONS)
        for i in SECTIONS: w.writerow([i] + [round(Z[(i, j)], 2) for j in SECTIONS])
    buyer = {j: sum(Z[(i, j)] for i in SECTIONS) for j in SECTIONS}
    seller = {i: sum(Z[(i, j)] for j in SECTIONS) for i in SECTIONS}
    for i in SECTIONS:
        for j in SECTIONS:
            if i == j or Z[(i, j)] <= 0: continue
            bs = Z[(i, j)] / buyer[j] if buyer[j] else 0.0
            ss = Z[(i, j)] / seller[i] if seller[i] else 0.0
            if bs < MIN_SHARE and ss < MIN_SHARE: continue
            links.append({"layer": "intermediate", "from": f"isic-{i.lower()}", "to": f"isic-{j.lower()}",
                          "money_mio_eur": round(Z[(i, j)], 1),
                          "coeff": {"share_of_buyer_inputs": round(bs, 4), "share_of_seller_intermediate_sales": round(ss, 4)},
                          "strength": band(max(bs, ss))})
    own = {s.lower(): {"self_flow_mio_eur": round(Z[(s, s)], 1)} for s in SECTIONS}

    # ---- households: labour supplied (D1) and goods/services consumed (P3_S14) -----
    output = {j: sec_sum(TOT, col_sec=j, row_code="P1") for j in SECTIONS}
    d1 = {j: sec_sum(TOT, col_sec=j, row_code="D1") for j in SECTIONS}
    d1_total = sum(d1.values())
    for j in SECTIONS:
        if d1[j] <= 0 or output[j] <= 0: continue
        s_out = d1[j] / output[j]
        if s_out < 0.05: continue
        links.append({"layer": "labour", "from": "unit-type-household", "to": f"isic-{j.lower()}",
                      "money_mio_eur": round(d1[j], 1),
                      "coeff": {"share_of_buyer_output": round(s_out, 4), "share_of_total_compensation": round(d1[j] / d1_total, 4)},
                      "strength": band(max(s_out, d1[j] / d1_total))})
    for inst, code in (("unit-type-household", "P3_S14"), ("unit-type-government", "P3_S13"), ("unit-type-nonprofit", "P3_S15")):
        spend = {i: sec_sum(TOT, col_code=code, row_sec=i) for i in SECTIONS}
        tot_spend = sum(spend.values())
        for i in SECTIONS:
            tu = sec_sum(TOT, col_code="TU", row_sec=i)
            if spend[i] <= 0 or tu <= 0: continue
            sh_inst, sh_sell = spend[i] / tot_spend, spend[i] / tu
            if sh_inst < MIN_SHARE and sh_sell < MIN_SHARE: continue
            links.append({"layer": "consumption", "from": f"isic-{i.lower()}", "to": inst,
                          "money_mio_eur": round(spend[i], 1),
                          "coeff": {"share_of_institution_spend": round(sh_inst, 4), "share_of_seller_total_use": round(sh_sell, 4)},
                          "strength": band(max(sh_inst, sh_sell))})
    # ---- rest of world: exports (P6) and imported intermediate inputs --------------
    exp = {i: sec_sum(TOT, col_code="P6", row_sec=i) for i in SECTIONS}
    exp_tot = sum(exp.values())
    for i in SECTIONS:
        tu = sec_sum(TOT, col_code="TU", row_sec=i)
        if exp[i] <= 0 or tu <= 0: continue
        a, b = exp[i] / exp_tot, exp[i] / tu
        if a < MIN_SHARE and b < MIN_SHARE: continue
        links.append({"layer": "export", "from": f"isic-{i.lower()}", "to": "unit-type-rest-of-world",
                      "money_mio_eur": round(exp[i], 1),
                      "coeff": {"share_of_total_exports": round(a, 4), "share_of_seller_total_use": round(b, 4)},
                      "strength": band(max(a, b))})
    for j in SECTIONS:
        imp_j = sum(v for (c, r), v in IMP.items() if section_of(c) == j and section_of(r) in SECTIONS)
        if buyer[j] <= 0: continue
        s = imp_j / buyer[j]
        if s < MIN_SHARE: continue
        links.append({"layer": "import", "from": "unit-type-rest-of-world", "to": f"isic-{j.lower()}",
                      "money_mio_eur": round(imp_j, 1),
                      "coeff": {"share_of_buyer_inputs": round(s, 4)}, "strength": band(s)})
    # ---- nature -> extractive sectors (material flow accounts, thousand tonnes) ----
    mat = {}
    with open(D("eurostat_env_ac_mfa_DE_EU27_2022.csv"), newline="") as f:
        for r in csv.DictReader(f): mat[r["material_code"]] = float(r["value"])
    links.append({"layer": "nature", "from": "nature-environment", "to": "isic-a",
                  "material_kt": round(mat["MF1"], 1), "material": "biomass (domestic extraction)",
                  "coeff": {"share_of_total_extraction": round(mat["MF1"] / mat["TOTAL"], 4)}, "strength": band(mat["MF1"] / mat["TOTAL"])})
    b_kt = mat["MF2"] + mat["MF3"] + mat["MF4"]
    links.append({"layer": "nature", "from": "nature-environment", "to": "isic-b",
                  "material_kt": round(b_kt, 1), "material": "metal ores + non-metallic minerals + fossil energy materials (domestic extraction)",
                  "coeff": {"share_of_total_extraction": round(b_kt / mat["TOTAL"], 4)}, "strength": band(b_kt / mat["TOTAL"])})
    # ---- energy: final energy consumption by user group (TJ) ----------------------
    nrg = {}
    with open(D("eurostat_nrg_bal_c_EU27_2022.csv"), newline="") as f:
        for r in csv.DictReader(f): nrg[r["nrg_bal_code"]] = float(r["value"])
    fc = nrg["FC_E"]
    manuf = nrg["FC_IND_E"] - nrg["FC_IND_MQ_E"] - nrg["FC_IND_CON_E"]
    groups = [("unit-type-household", nrg["FC_OTH_HH_E"], "households"),
              ("isic-h", nrg["FC_TRA_E"], "transport sector (all users of transport fuels as classified by the energy balance)"),
              ("isic-c", manuf, "industry minus mining and construction (manufacturing incl. unspecified industry)"),
              ("isic-a", nrg["FC_OTH_AF_E"], "agriculture and forestry"),
              ("isic-f", nrg["FC_IND_CON_E"], "construction"),
              ("isic-b", nrg["FC_IND_MQ_E"], "mining and quarrying")]
    for to, tj, label in groups:
        sh = tj / fc
        links.append({"layer": "energy", "from": "isic-d", "to": to, "energy_tj": round(tj, 1), "energy_user_group": label,
                      "coeff": {"share_of_final_energy_use": round(sh, 4)}, "strength": band(sh)})
    json.dump({"intermediate_rules": {"min_share": MIN_SHARE, "high": HIGH, "medium": MEDIUM},
               "own_sector_flows": own, "links": links},
              open(D("sector_links_EU27.json"), "w"), indent=1)
    from collections import Counter
    print(len(links), "links;", dict(Counter(l["layer"] for l in links)))

if __name__ == "__main__":
    main()
