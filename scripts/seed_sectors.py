#!/usr/bin/env python3
"""Seed generator, part 1: the classification layer and the sector-layer value flows.

Builds in memory: economy, five unit types, the natural environment, the 21 ISIC Rev.4
sections (A-U) as industry nodes, and three example division/class chains.
Sector links come from data/sector_links_EU27.json (see build_matrix.py).
This is a one-off seeding tool. The YAML under nodes/ is the source of truth after seeding.
"""
import csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda f: os.path.join(ROOT, "data", f)
YEAR_IO = 2020

# --- ISIC sections from the UN structure file -------------------------------------------
def isic_sections():
    secs, divs, cur = {}, {}, None
    for line in open(D("isic_rev4_structure_UN.txt"), encoding="utf-8", errors="ignore"):
        m = re.match(r'^"([A-U])","(.*)"', line)
        if m:
            cur = m.group(1); secs[cur] = m.group(2); divs[cur] = []; continue
        m = re.match(r'^"(\d{2})",', line)
        if m and cur: divs[cur].append(m.group(1))
    return secs, divs

# --- editorial text per section (own wording; units are examples, not a census) ----------
SECTOR = {
 "A": ("Growing crops, raising animals, forestry and fishing. Supplies raw food and fibre to food processing and to households.",
       ["smallholder farm", "dairy farm", "fishing boat", "forestry contractor"], ["S11", "S14"], "business"),
 "B": ("Extracting minerals, ores, oil and gas, and the services that support extraction. Supplies materials and fuels to almost every other sector.",
       ["quarry", "mine", "oil and gas field operator"], ["S11"], "business"),
 "C": ("Turning materials into goods: food, textiles, chemicals, machinery, electronics and more. The largest buyer and seller of intermediate goods.",
       ["bakery", "garment workshop", "machine shop", "electronics assembler"], ["S11"], "business"),
 "D": ("Generating and distributing electricity, gas, steam and air conditioning. Energy supplier to all sectors and households.",
       ["power producer", "gas distributor", "local electricity retailer"], ["S11", "S13"], "business"),
 "E": ("Water supply, sewerage, waste collection and treatment, and remediation. Keeps other units running and clean.",
       ["water utility", "waste collector", "recycling plant"], ["S11", "S13"], "business"),
 "F": ("Building and civil engineering work and the specialised trades that finish and fit out buildings.",
       ["general building firm", "electrical installer", "plumbing contractor"], ["S11"], "business"),
 "G": ("Wholesale and retail trade, and repair of motor vehicles. The link between producers and households.",
       ["grocery or kirana store", "wholesaler", "online shop", "vehicle repair shop"], ["S11"], "business"),
 "H": ("Moving people and goods by land, water and air, plus warehousing, post and courier. Connects every physical supply chain.",
       ["taxi or auto-rickshaw owner", "trucking firm", "courier", "warehouse"], ["S11", "S13"], "business"),
 "I": ("Providing short-stay accommodation and prepared food and drink. Converts food inputs into meals for households.",
       ["restaurant", "tea stall", "caterer", "small hotel"], ["S11"], "business"),
 "J": ("Publishing, broadcasting, telecommunications, software and information services. Carries information between all other units.",
       ["software studio", "telecom operator", "news publisher", "data-hosting firm"], ["S11"], "business"),
 "K": ("Banking, insurance, pension funding and the auxiliary financial services. Moves money and manages risk and trust.",
       ["bank branch", "insurance agency", "microfinance institution", "payments firm"], ["S12"], "business"),
 "L": ("Renting, buying, selling and managing real estate, including the imputed rent homeowners pay themselves in the accounts.",
       ["property manager", "letting agent", "small landlord"], ["S11", "S14"], "business"),
 "M": ("Legal, accounting, architecture, engineering, research, advertising and other professional services.",
       ["accounting practice", "law office", "design studio", "research lab"], ["S11"], "business"),
 "N": ("Renting equipment, employment agencies, travel agencies, security, building cleaning and office support.",
       ["staffing agency", "cleaning contractor", "travel agency", "call centre"], ["S11"], "business"),
 "O": ("Government administration, defence and compulsory social security. Buys services and sets rules for all other units.",
       ["municipal office", "tax authority", "social security office"], ["S13"], "government"),
 "P": ("Teaching and training at every level, public and private.",
       ["primary school", "coaching centre", "vocational institute", "university department"], ["S11", "S13", "S15"], "business"),
 "Q": ("Hospitals, medical and dental practices, other health activities, residential care and social work without accommodation.",
       ["outpatient clinic", "dental practice", "diagnostic lab", "care home"], ["S11", "S13", "S15"], "business"),
 "R": ("Creative arts, libraries and museums, gambling, sports, amusement and recreation.",
       ["gym", "theatre company", "sports club", "museum"], ["S11", "S13", "S15"], "business"),
 "S": ("Membership organisations, repair of computers and household goods, and personal services such as hairdressing and laundry.",
       ["salon", "laundry", "electronics repair shop", "religious or civic association"], ["S11", "S15"], "business"),
 "T": ("Households that employ domestic staff, and households producing goods and services for their own use that cannot be split by activity.",
       ["household with a domestic employee"], ["S14"], "household"),
 "U": ("International organisations and embassies located in a territory but belonging to the rest of the world in the accounts.",
       ["international organisation office", "embassy"], ["S2"], "rest_of_world"),
}

def read_csv(name):
    with open(D(name), newline="") as f: return list(csv.DictReader(f))

def metrics_for_sections():
    """Real counts only. Sections without a published figure get no metric."""
    out = {s: {} for s in SECTOR}
    for r in read_csv("eurostat_sbs_sc_ovw_EU27_2023.csv"):
        if r["indic_sbs"] == "ENT_NR" and r["size_emp"] == "0-9" and r["nace_r2"] in list("BCDEFGHIJKLMNPQR"):
            out[r["nace_r2"]]["micro_enterprises"] = {"value": float(r["value"]), "unit": "enterprises with 0-9 persons employed", "geo": "EU27", "year": 2023, "source": "eurostat-sbs-sc-ovw"}
    s95 = s96 = None
    for r in read_csv("eurostat_sbs_sc_ovw_EU27_2023.csv"):
        if r["indic_sbs"] == "ENT_NR" and r["size_emp"] == "0-9":
            if r["nace_r2"] == "S95": s95 = float(r["value"])
            if r["nace_r2"] == "S96": s96 = float(r["value"])
    out["S"]["micro_enterprises"] = {"value": s95 + s96, "unit": "enterprises with 0-9 persons employed (NACE S95+S96 only; S94 is outside the SBS scope)", "geo": "EU27", "year": 2023, "source": "eurostat-sbs-sc-ovw"}
    for r in read_csv("eurostat_ef_m_farmleg_EU27.csv"):
        if r["year"] == "2020":
            out["A"]["agricultural_holdings"] = {"value": float(r["value"]), "unit": "agricultural holdings (all sizes; holdings, not enterprises)", "geo": "EU27", "year": 2020, "source": "eurostat-ef-m-farmleg"}
    for r in read_csv("eurostat_isoc_e_diin2_EU27.csv"):
        if r["indic_is"] == "E_DI4_GELO" and r["year"] == "2024" and r["nace_r2"] in list("CDEFGHIJLMN"):
            out[r["nace_r2"]]["pct_enterprises_basic_digital_intensity"] = {"value": float(r["pct_enterprises"]), "unit": "% of enterprises with 10+ persons employed at 'at least basic' digital intensity (DII v4)", "geo": "EU27", "year": 2024, "source": "eurostat-isoc-e-diin2"}
    return out

FLOW_KIND = {"A": "goods_materials", "B": "goods_materials", "C": "goods_materials", "D": "energy", "J": "information"}
SRC = {"intermediate": "eurostat-naio-cp1700", "labour": "eurostat-naio-cp1700", "consumption": "eurostat-naio-cp1700",
       "export": "eurostat-naio-cp1700", "import": "eurostat-naio-cp1700", "nature": "eurostat-env-ac-mfa", "energy": "eurostat-nrg-bal-c"}

def link_flows(l):
    layer = l["layer"]
    sup = l["from"].replace("isic-", "").upper() if l["from"].startswith("isic-") else None
    flows = []
    m = lambda name, v, unit, yr=YEAR_IO: {"name": name, "value": v, "unit": unit, "geo": "EU27", "year": yr}
    if layer in ("intermediate", "consumption", "export", "import"):
        flows.append({"type": "money", "basis": "measured", "measure": m("money_flow", l["money_mio_eur"], "MIO EUR"),
                      "note": "Total use at basic prices, product by product, summed to ISIC sections."})
        if layer == "import":
            sup = None
        if sup in FLOW_KIND and FLOW_KIND[sup] != "information":
            flows.append({"type": FLOW_KIND[sup], "basis": "qualitative",
                          "note": f"ISIC section {sup} produces {FLOW_KIND[sup].replace('_', ' and ')}; no physical quantity is attached here."})
        if sup == "J":
            flows.append({"type": "information", "basis": "proxy", "measure": m("money_flow_for_information_and_communication_products", l["money_mio_eur"], "MIO EUR"),
                          "note": "Spending on information and communication products stands in for the information carried."})
    elif layer == "labour":
        flows.append({"type": "time_labour", "paid": True, "basis": "measured", "measure": m("compensation_of_employees", l["money_mio_eur"], "MIO EUR"),
                      "note": "Compensation of employees paid by the sector, as the money value of paid labour. Hours are not in this table."})
    elif layer == "nature":
        flows.append({"type": "goods_materials", "basis": "measured", "measure": {"name": "domestic_extraction", "value": l["material_kt"], "unit": "thousand tonnes", "geo": "EU27", "year": 2022},
                      "note": l["material"]})
    elif layer == "energy":
        flows.append({"type": "energy", "basis": "measured", "measure": {"name": "final_energy_consumption", "value": l["energy_tj"], "unit": "TJ", "geo": "EU27", "year": 2022},
                      "note": f"User group in the energy balance: {l['energy_user_group']}. The supplier is the energy system as a whole; ISIC D is the node that stands for it."})
    return flows

def build_sector_layer():
    secs, divs = isic_sections()
    mets = metrics_for_sections()
    data = json.load(open(D("sector_links_EU27.json")))
    nodes = {}
    nodes["economy"] = {"id": "economy", "name": "Economy", "kind": "economy", "parent": None,
        "description": "The root of KarmaWeb. Everything below is work done by some unit, grouped by who does it (unit types) and by what the units make (industries).",
        "sources": ["sna-2008"]}
    ut = [("unit-type-household", "Households", "household", ["S14"], "Families and individuals. They consume, supply labour, and also do large amounts of unpaid work such as cooking and care."),
          ("unit-type-business", "Businesses", "business", ["S11", "S12"], "Non-financial and financial corporations, and unincorporated enterprises that produce goods and services for sale."),
          ("unit-type-government", "Government", "government", ["S13"], "General government: administration, public services, regulation and redistribution."),
          ("unit-type-nonprofit", "Non-profit institutions serving households", "nonprofit", ["S15"], "Charities, associations, clubs and religious bodies that serve households and do not sell for profit."),
          ("unit-type-rest-of-world", "Rest of the world", "rest_of_world", ["S2"], "Units outside the territory: the source of imports and the buyer of exports.")]
    for i, n, t, sna, d in ut:
        nodes[i] = {"id": i, "name": n, "kind": "unit_type", "parent": "economy", "unit_type": t, "sna": sna, "description": d, "sources": ["sna-2008"]}
    nodes["unit-type-household"]["metrics"] = {
        "unpaid_domestic_minutes_per_person_per_day": {"value": 129, "unit": "minutes per day, persons aged 6+, all of India", "geo": "IN", "year": 2024, "source": "mospi-tus-2024", "note": "Unpaid domestic services for household members. Male 24, female 236."},
        "unpaid_caregiving_minutes_per_person_per_day": {"value": 30, "unit": "minutes per day, persons aged 6+, all of India", "geo": "IN", "year": 2024, "source": "mospi-tus-2024", "note": "Unpaid caregiving services for household members. Male 13, female 47."},
        "employment_minutes_per_person_per_day": {"value": 180, "unit": "minutes per day, persons aged 6+, all of India", "geo": "IN", "year": 2024, "source": "mospi-tus-2024", "note": "For comparison with the unpaid figures. Male 287, female 71."},
        "share_of_day_on_unpaid_domestic_and_care_work": {"value": 11.0, "unit": "% of 1440 minutes, persons aged 6+, all of India", "geo": "IN", "year": 2024, "source": "mospi-tus-2024", "note": "Rural 11.2, urban 10.7, male 2.6, female 19.7."}}
    nodes["nature-environment"] = {"id": "nature-environment", "name": "Natural environment", "kind": "natural_environment", "parent": "economy",
        "description": "Land, water, ecosystems, minerals and energy resources that the economy extracts from and returns waste to. Source of the natural-resource inputs in the map.",
        "sources": ["eurostat-env-ac-mfa"],
        "notes": "Only domestic extraction of materials (Eurostat material flow accounts, EU27, 2022) is linked so far. Water, land use and emissions are gaps."}
    for s, name in secs.items():
        desc, units, sna, ut_ = SECTOR[s]
        nic_note = "NIC 2008 sections and divisions are identical to ISIC Rev.4 (checked in data/code_verification.md)."
        n = {"id": f"isic-{s.lower()}", "name": name, "kind": "industry", "level": "sector", "parent": "economy",
             "description": desc + " " + "This node groups units that do similar work; it is a classification layer, not a unit of work.",
             "codes": {"isic": s, "isic_divisions": f"{divs[s][0]}-{divs[s][-1]}" if len(divs[s]) > 1 else divs[s][0], "nic": s},
             "typical_units": [{"name": u} for u in units],
             "sources": ["isic-rev4", "nic-2008", "eurostat-naio-cp1700"], "notes": nic_note}
        n["codes"]["naics"] = []
        del n["codes"]["naics"]
        if mets[s]: n["metrics"] = mets[s]
        nodes[n["id"]] = n
    nodes["isic-u"]["notes"] += " No intermediate flows are published for section U in the input-output table."
    nodes["isic-t"]["notes"] += " Section T appears in the table only through household consumption and household-employer compensation."
    # example chains under Q (health), I (food service), G (retail)
    nodes["isic-86"] = {"id": "isic-86", "name": "Human health activities", "kind": "industry", "level": "division", "parent": "isic-q",
        "description": "Hospitals, medical and dental practice, and other human health activities.", "codes": {"isic": "86", "nic": "86"}, "sources": ["isic-rev4", "nic-2008"],
        "metrics": {"micro_enterprises": {"value": 2105956.0, "unit": "enterprises with 0-9 persons employed (NACE Q86)", "geo": "EU27", "year": 2023, "source": "eurostat-sbs-sc-ovw"}}}
    nodes["isic-8620"] = {"id": "isic-8620", "name": "Medical and dental practice activities", "kind": "industry", "level": "class", "parent": "isic-86",
        "description": "Medical and dental practice in private practice, group practices, hospital outpatient clinics and clinics attached to firms, schools or care homes, and in patients' homes.",
        "codes": {"isic": "8620", "nic": "8620", "nic_subclass": ["86201", "86202"], "naics": ["6211", "6212"]}, "sources": ["isic-rev4", "nic-2008", "naics-2022"],
        "notes": "NIC 86201 = Medical practice activities, 86202 = Dental practice activities (NIC 2008). NAICS 2022 6211 = Offices of Physicians, 6212 = Offices of Dentists."}
    nodes["isic-56"] = {"id": "isic-56", "name": "Food and beverage service activities", "kind": "industry", "level": "division", "parent": "isic-i",
        "description": "Restaurants, mobile food service, event catering and beverage serving.", "codes": {"isic": "56", "nic": "56"}, "sources": ["isic-rev4", "nic-2008"],
        "metrics": {"micro_enterprises": {"value": 1396135.0, "unit": "enterprises with 0-9 persons employed (NACE I56)", "geo": "EU27", "year": 2023, "source": "eurostat-sbs-sc-ovw"}}}
    nodes["isic-5610"] = {"id": "isic-5610", "name": "Restaurants and mobile food service activities", "kind": "industry", "level": "class", "parent": "isic-56",
        "description": "Providing food service to customers who eat on the premises, take away or are served from mobile units.",
        "codes": {"isic": "5610", "nic": "5610", "nic_subclass": ["56101", "56102", "56103", "56104"], "naics": ["722511", "722513"]}, "sources": ["isic-rev4", "nic-2008", "naics-2022"],
        "notes": "NIC 56101 Restaurants without bars; 56102 Cafeterias, fast-food restaurants and food preparation in market stalls; 56103 Ice cream mobile vendors, mobile food carts; 56104 Restaurant and bar activities connected to transportation. NAICS 2022 722511 Full-Service Restaurants, 722513 Limited-Service Restaurants."}
    nodes["isic-47"] = {"id": "isic-47", "name": "Retail trade, except of motor vehicles and motorcycles", "kind": "industry", "level": "division", "parent": "isic-g",
        "description": "Selling goods to the public from stores, stalls, markets and online.", "codes": {"isic": "47", "nic": "47"}, "sources": ["isic-rev4", "nic-2008"],
        "metrics": {"micro_enterprises": {"value": 3147809.0, "unit": "enterprises with 0-9 persons employed (NACE G47)", "geo": "EU27", "year": 2023, "source": "eurostat-sbs-sc-ovw"}}}
    nodes["isic-4711"] = {"id": "isic-4711", "name": "Retail sale in non-specialized stores with food, beverages or tobacco predominating", "kind": "industry", "level": "class", "parent": "isic-47",
        "description": "General stores whose main sales are food, beverages or tobacco, with some other lines such as clothing, appliances or hardware.",
        "codes": {"isic": "4711", "nic": "4711", "nic_subclass": ["47110"], "naics": ["445131", "445110"]}, "sources": ["isic-rev4", "nic-2008", "naics-2022"],
        "notes": "NAICS has no single equivalent: 445131 Convenience Retailers and 445110 Supermarkets and Other Grocery Retailers (except Convenience Retailers) are the nearest."}
    # sector-layer links
    for l in data["links"]:
        src = nodes[l["from"]]
        link = {"id": l["to"], "layer": l["layer"], "flows": link_flows(l), "strength": l["strength"],
                "coefficients": l["coeff"], "source": SRC[l["layer"]]}
        src.setdefault("supplies_to", []).append(link)
    return nodes
