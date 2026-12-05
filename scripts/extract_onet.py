#!/usr/bin/env python3
"""Extract the O*NET and ICATUS vocabulary that the seed nodes use, from the public sources.

Reads every task node under nodes/, then:
  - downloads O*NET 31.0 CSV files (CC BY 4.0) into .cache/ the first time,
  - writes vocab/onet_dwa_used.yaml           each Detailed Work Activity ID used, with its O*NET name,
  - writes vocab/onet_work_activities.yaml    the 41 Generalized Work Activities of the O*NET content model,
  - writes data/onet_31_0_work_context_selected.csv  Work Context values for the proxy occupations,
  - writes vocab/icatus_2016_used.yaml        ICATUS 2016 codes used, with titles (UN page).
Fails loudly if an ID used by a node does not exist in the source.
"""
import csv, glob, html, os, re, sys, urllib.request, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache")
ONET = "https://www.onetcenter.org/dl_files/database/db_31_0_csv/"
CONTEXT = {"4.C.3.b.7": "repetitiveness", "4.C.2.d.1.g": "manual_effort", "4.C.3.b.2": "degree_of_automation"}

def get(url, name):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        urllib.request.urlretrieve(url, p)
    return p

def tasks():
    out = []
    for f in glob.glob(os.path.join(ROOT, "nodes", "**", "*.yaml"), recursive=True):
        n = yaml.safe_load(open(f))
        if n and n.get("kind") == "task": out.append(n)
    return out

def all_nodes():
    return [yaml.safe_load(open(f)) for f in glob.glob(os.path.join(ROOT, "nodes", "**", "*.yaml"), recursive=True)]

def main():
    T = tasks()
    dwa_ids = sorted({d for t in T for d in t["classification"].get("onet_dwa", [])})
    occs = sorted({t["score_inputs"]["proxy_occupation"] for t in T})
    icatus = sorted({c for n in all_nodes() for c in n.get("classification", {}).get("icatus", [])})
    # DWAs
    names, who = {}, {}
    for r in csv.DictReader(open(get(ONET + "tasks_to_dwas.csv", "tasks_to_dwas.csv"), newline="", encoding="utf-8")):
        names[r["DWA Element ID"]] = r["DWA Element Name"]
        who.setdefault(r["DWA Element ID"], set()).add(r["O*NET-SOC Code"])
    missing = [d for d in dwa_ids if d not in names]
    if missing: sys.exit(f"DWA ids not in O*NET 31.0: {missing}")
    yaml.dump({"source": "onet-31-0", "note": "Detailed Work Activities used by tasks in nodes/. Names are O*NET's wording.",
               "dwa": {d: {"name": names[d], "occupations_in_onet": sorted(who[d])[:8]} for d in dwa_ids}},
              open(os.path.join(ROOT, "vocab", "onet_dwa_used.yaml"), "w"), sort_keys=False, width=110, allow_unicode=True)
    # GWAs
    g = {}
    for r in csv.DictReader(open(get(ONET + "content_model_reference.csv", "content_model_reference.csv"), newline="", encoding="utf-8")):
        e = r["Element ID"]
        if re.fullmatch(r"4\.A\.[0-9]\.[a-z]\.[0-9]+", e): g[e] = r["Element Name"]
    yaml.dump({"source": "onet-31-0", "note": "The Generalized Work Activities of the O*NET content model (4.A.*). Tasks reference DWAs; DWAs roll up to these.", "count": len(g), "gwa": g},
              open(os.path.join(ROOT, "vocab", "onet_work_activities.yaml"), "w"), sort_keys=False, width=110, allow_unicode=True)
    # Work Context
    occ_title = {r["O*NET-SOC Code"]: r["Title"] for r in csv.DictReader(open(get(ONET + "occupation_data.csv", "occupation_data.csv"), newline="", encoding="utf-8"))}
    bad = [o for o in occs if o not in occ_title]
    if bad: sys.exit(f"occupations not in O*NET 31.0: {bad}")
    rows = []
    for r in csv.DictReader(open(get(ONET + "work_context.csv", "work_context.csv"), newline="", encoding="utf-8")):
        if r["O*NET-SOC Code"] in occs and r["Element ID"] in CONTEXT and r["Scale ID"] == "CX":
            rows.append([r["O*NET-SOC Code"], occ_title[r["O*NET-SOC Code"]], r["Element ID"], r["Element Name"], CONTEXT[r["Element ID"]], r["Data Value"], r["N"], r["Date"]])
    with open(os.path.join(ROOT, "data", "onet_31_0_work_context_selected.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["onet_soc", "title", "element_id", "element_name", "role_in_scoring", "context_value_1_to_5", "n_respondents", "date"])
        w.writerows(sorted(rows))
    have = {(r[0], r[2]) for r in rows}
    gaps = [(o, e) for o in occs for e in CONTEXT if (o, e) not in have]
    if gaps: sys.exit(f"missing work context values: {gaps}")
    # ICATUS
    p = get("https://unstats.un.org/unsd/demographic-social/time-use/icatus-2016/tableview", "icatus_tableview.html")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", open(p, errors="ignore").read(), flags=re.S)
    lines = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", t)).split("\n") if l.strip()]
    titles = {}
    for i, l in enumerate(lines[:-1]):
        if re.fullmatch(r"[0-9]{2,3}", l) and l in icatus and l not in titles and not re.fullmatch(r"[0-9]{2,3}", lines[i + 1]):
            titles[l] = lines[i + 1]
    miss = [c for c in icatus if c not in titles]
    if miss: sys.exit(f"ICATUS codes not found on the UN page: {miss}")
    yaml.dump({"source": "icatus-2016", "note": "ICATUS 2016 activity codes used by household tasks. Titles are the UN's wording. Divisions 3 and 4 cover unpaid domestic and caregiving services.",
               "codes": {c: titles[c] for c in icatus}}, open(os.path.join(ROOT, "vocab", "icatus_2016_used.yaml"), "w"), sort_keys=False, width=110, allow_unicode=True)
    print(f"{len(dwa_ids)} DWAs, {len(g)} GWAs, {len(occs)} occupations, {len(icatus)} ICATUS codes")

if __name__ == "__main__":
    main()
