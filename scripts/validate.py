#!/usr/bin/env python3
"""Validate every node under nodes/ against schema/node.schema.json and the cross-file rules.

    python3 scripts/validate.py          # exit 0 = all pass

Cross-file rules checked:
  - ids are unique and match file names; parents exist and have the right kind;
  - every link target exists, and the two halves of each link agree
    (supplies_to <-> depends_on, outputs_to <-> inputs_from), including their flows;
  - lifecycle.merged_into and lifecycle.replaced_by point to existing task ids, merged_into targets
    are not themselves merged or obsolete, and no merge chain loops;
  - every source key used is in sources/sources.yaml;
  - O*NET DWA IDs, ICATUS codes and proxy occupations exist in the vocabulary extracts;
  - ISIC sections A-U are all present, with names and division ranges equal to the UN file;
  - household spending shares add up to about 100% (or 1000 per mille);
  - the seed shows every lifecycle stage at least once (use --no-require-stages to skip).
"""
import argparse, csv, glob, json, os, re, sys
import yaml
from jsonschema import Draft202012Validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT_RULES = {  # kind -> allowed parent kinds
    "unit_type": {"economy"}, "natural_environment": {"economy"}, "unit": {"unit_type"},
    "function": {"unit"}, "workflow": {"function"}, "task": {"workflow"}}
LEVEL_PARENT = {"sector": {"economy"}, "division": {"industry"}, "class": {"industry"}}
LAYER_PAIRS = (("supplies_to", "depends_on"), ("outputs_to", "inputs_from"))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-require-stages", action="store_true"); a = ap.parse_args()
    errors, warns = [], []
    err = lambda m: errors.append(m)
    schema = json.load(open(os.path.join(ROOT, "schema", "node.schema.json")))
    Draft202012Validator.check_schema(schema)
    V = Draft202012Validator(schema)
    N, path_of = {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, "nodes", "**", "*.yaml"), recursive=True)):
        try: n = yaml.safe_load(open(f))
        except Exception as e: err(f"{f}: YAML error {e}"); continue
        rel = os.path.relpath(f, ROOT)
        for e in sorted(V.iter_errors(n), key=lambda e: list(e.path)):
            err(f"{rel}: schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message[:200]}")
        nid = n.get("id")
        if nid in N: err(f"{rel}: duplicate id {nid} (also {path_of[nid]})")
        if os.path.basename(f) != f"{nid}.yaml": err(f"{rel}: file name does not match id {nid}")
        N[nid] = n; path_of[nid] = rel
    reg = yaml.safe_load(open(os.path.join(ROOT, "sources", "sources.yaml")))
    dwa = yaml.safe_load(open(os.path.join(ROOT, "vocab", "onet_dwa_used.yaml")))["dwa"]
    icatus = yaml.safe_load(open(os.path.join(ROOT, "vocab", "icatus_2016_used.yaml")))["codes"]
    gwa = yaml.safe_load(open(os.path.join(ROOT, "vocab", "onet_work_activities.yaml")))["gwa"]
    ctx = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "onet_31_0_work_context_selected.csv"))):
        ctx.setdefault(r["onet_soc"], set()).add(r["role_in_scoring"])
    # --- hierarchy
    roots = [i for i, n in N.items() if n["kind"] == "economy"]
    if roots != ["economy"]: err(f"expected exactly one economy node with id 'economy', found {roots}")
    for i, n in N.items():
        k, p = n["kind"], n.get("parent")
        if k == "economy": continue
        if p not in N: err(f"{i}: parent {p!r} does not exist"); continue
        pk = N[p]["kind"]
        if k == "industry":
            if pk not in LEVEL_PARENT.get(n.get("level", ""), set()) and not (pk == "industry" and n.get("level") in ("division", "class")):
                err(f"{i}: industry level {n.get('level')} cannot sit under {pk} {p}")
            if n.get("level") == "division" and N[p].get("level") != "sector": err(f"{i}: a division must sit under a sector")
            if n.get("level") == "class" and N[p].get("level") != "division": err(f"{i}: a class must sit under a division")
        elif pk not in PARENT_RULES.get(k, set()): err(f"{i}: kind {k} cannot sit under kind {pk} ({p})")
        if k == "unit" and N[p].get("unit_type") != n.get("unit_type"): err(f"{i}: unit_type {n.get('unit_type')} differs from its parent's {N[p].get('unit_type')}")
        if k == "unit":
            for x in n.get("industries", []):
                if x not in N or N[x]["kind"] != "industry": err(f"{i}: industries entry {x} is not an industry node")
    # --- links and mirrors
    def flows_key(l): return json.dumps(l["flows"], sort_keys=True)
    for fwd, back in LAYER_PAIRS:
        for i, n in N.items():
            if fwd == "outputs_to" and (n["kind"] not in ("task", "workflow")) and n.get(fwd): err(f"{i}: outputs_to is only for tasks and workflows")
            for l in n.get(fwd, []):
                t = l["id"]
                if t not in N: err(f"{i}.{fwd}: target {t} does not exist"); continue
                if fwd == "outputs_to" and N[t]["kind"] not in ("task", "workflow", "unit_type"): err(f"{i}.{fwd}: target {t} is a {N[t]['kind']}; work links go to tasks, workflows or unit types")
                if fwd == "supplies_to" and N[t]["kind"] not in ("industry", "unit_type"): err(f"{i}.{fwd}: target {t} is a {N[t]['kind']}; sector links go to industries or unit types")
                same = [x for x in n.get(fwd, []) if x["id"] == t and x.get("layer") == l.get("layer")]
                if len(same) != 1: err(f"{i}.{fwd} -> {t}: more than one link with layer {l.get('layer')}; keep one link per target and layer")
                m = [x for x in N[t].get(back, []) if x["id"] == i and x.get("layer") == l.get("layer")]
                if len(m) != 1: err(f"{i}.{fwd} -> {t} (layer {l.get('layer')}): expected exactly one mirror in {t}.{back}, found {len(m)}")
                elif flows_key(m[0]) != flows_key(l): err(f"{i}.{fwd} -> {t}: flows differ from the mirror in {t}.{back}")
        for i, n in N.items():
            for l in n.get(back, []):
                s = l["id"]
                if s not in N or not any(x["id"] == i and x.get("layer") == l.get("layer") for x in N[s].get(fwd, [])): err(f"{i}.{back}: {s} has no matching {fwd} entry")
    # --- lifecycle
    stages = set()
    for i, n in N.items():
        lc = n.get("lifecycle")
        if not lc: continue
        stages.add(lc["stage"])
        for key in ("merged_into", "replaced_by"):
            t = lc.get(key)
            if t is None: continue
            if t not in N: err(f"{i}.lifecycle.{key}: {t} does not exist"); continue
            if N[t]["kind"] != n["kind"]: err(f"{i}.lifecycle.{key}: {t} is a {N[t]['kind']}, expected a {n['kind']}")
            if t == i: err(f"{i}.lifecycle.{key}: points to itself")
        mi = lc.get("merged_into")
        if mi in N:
            ts = N[mi].get("lifecycle", {}).get("stage")
            if ts in ("merged", "obsolete"): err(f"{i}.lifecycle.merged_into: {mi} is itself {ts}; point at the surviving action")
        rb = lc.get("replaced_by")
        if rb in N and N[rb].get("lifecycle", {}).get("stage") in ("merged", "obsolete"): err(f"{i}.lifecycle.replaced_by: {rb} is itself {N[rb]['lifecycle']['stage']}")
        if lc["stage"] != "merged" and mi: err(f"{i}.lifecycle: merged_into is only for stage merged")
        if lc["stage"] in ("merged", "obsolete") and (n.get("outputs_to") or n.get("inputs_from")): warns.append(f"{i}: a {lc['stage']} task still has live links")
        for s in lc.get("sources", []):
            if s not in reg: err(f"{i}.lifecycle.sources: unknown source {s}")
        if lc.get("evidence") == "cited" and not lc.get("sources"): err(f"{i}.lifecycle: evidence cited but no sources")
    if not a.no_require_stages:
        need = {"active", "improved", "automated", "merged", "obsolete", "emerging"} - stages
        if need: err(f"seed data lacks lifecycle stages: {sorted(need)}")
    # --- sources
    def chk(owner, keys):
        for s in keys or []:
            if s not in reg: err(f"{owner}: unknown source key {s}")
    for i, n in N.items():
        chk(i, n.get("sources"))
        for sec in ("supplies_to", "depends_on", "outputs_to", "inputs_from"):
            for l in n.get(sec, []): chk(f"{i}.{sec}", [l["source"]] if l.get("source") else [])
        for k, m in n.get("metrics", {}).items(): chk(f"{i}.metrics.{k}", [m["source"]])
        for sl in n.get("spending_links", []): chk(f"{i}.spending_links", [sl["source"]])
        r = n.get("score_inputs", {}).get("reach")
        if r: chk(f"{i}.reach", [r["source"]])
        for cv in n.get("country_variants", []): chk(f"{i}.country_variants", cv.get("sources"))
    # --- vocabulary
    for i, n in N.items():
        if n["kind"] != "task" and "classification" not in n: continue
        c = n.get("classification", {})
        for d in c.get("onet_dwa", []):
            if d not in dwa: err(f"{i}: DWA {d} not in vocab/onet_dwa_used.yaml")
        for d in c.get("onet_gwa", []):
            if d not in gwa: err(f"{i}: GWA {d} not in vocab/onet_work_activities.yaml")
        for d in c.get("icatus", []):
            if d not in icatus: err(f"{i}: ICATUS code {d} not in vocab/icatus_2016_used.yaml")
        occ = n.get("score_inputs", {}).get("proxy_occupation")
        if occ and ctx.get(occ, set()) < {"repetitiveness", "manual_effort"}: err(f"{i}: proxy occupation {occ} lacks O*NET work context values in data/")
        if n["kind"] == "task" and n["work_mode"] == "unpaid" and not c.get("icatus"): err(f"{i}: an unpaid task needs an ICATUS code")
    # --- ISIC check against the UN file
    secs, divs, cur = {}, {}, None
    for line in open(os.path.join(ROOT, "data", "isic_rev4_structure_UN.txt"), encoding="utf-8", errors="ignore"):
        m = re.match(r'^"([A-U])","(.*)"', line)
        if m: cur = m.group(1); secs[cur] = m.group(2); divs[cur] = []; continue
        m = re.match(r'^"(\d{2})",', line)
        if m and cur: divs[cur].append(m.group(1))
    for s, name in secs.items():
        n = N.get(f"isic-{s.lower()}")
        if not n: err(f"missing sector node for ISIC section {s}"); continue
        if n["name"] != name: err(f"{n['id']}: name differs from ISIC Rev.4 ({name})")
        want = f"{divs[s][0]}-{divs[s][-1]}" if len(divs[s]) > 1 else divs[s][0]
        if n["codes"].get("isic_divisions") != want: err(f"{n['id']}: divisions {n['codes'].get('isic_divisions')} != {want}")
        if n["codes"].get("nic") != s: err(f"{n['id']}: NIC section code should equal the ISIC letter")
    # --- spending shares
    for i, n in N.items():
        sl = n.get("spending_links")
        if not sl: continue
        top = [x for x in sl if "subtotal_of" not in x]
        tot = sum(x["share"] for x in top)
        if "per mille" in top[0]["unit"]:
            if not 995 <= tot <= 1005: err(f"{i}: spending shares add to {tot}, expected about 1000 per mille")
        elif not 99.9 <= tot <= 100.1: err(f"{i}: spending shares add to {tot}, expected about 100")
        for x in sl:
            for s in x["serves"]:
                if s not in N: err(f"{i}.spending_links: serves unknown node {s}")
    # --- report
    kinds = {}
    for n in N.values(): kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1
    print("nodes:", len(N), dict(sorted(kinds.items())))
    print("lifecycle stages present:", sorted(stages))
    for w in warns: print("warning:", w)
    if errors:
        print(f"\nFAILED: {len(errors)} problem(s)")
        for e in errors[:80]: print(" -", e)
        sys.exit(1)
    print("PASS: all nodes valid")

if __name__ == "__main__":
    main()
