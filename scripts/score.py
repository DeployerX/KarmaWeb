#!/usr/bin/env python3
"""Score tasks for automation priority and bundle the best ones per unit.

    python3 scripts/score.py     # writes output/task_scores.csv and output/bundles.md

Method (full text in scoring.md):
  score = 0.30*automatability + 0.25*repetitiveness + 0.25*reach + 0.20*manual_effort
          + 0.05*[unpaid work] + 0.05*(share of the task's DWAs that are information work)   (capped at 1)
  repetitiveness, manual_effort : O*NET 31.0 Work Context of the proxy occupation, (value-1)/4
  reach                         : % of employed persons (paid) or % of population on a normal day (unpaid),
                                  log-scaled to 0-1 within the same work mode
  automatability                : editorial rating 1-5, (value-1)/4, with a written rationale
Merged and obsolete tasks are not scored. Automated tasks are scored but kept out of bundles.
"""
import csv, glob, math, os, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = {"automatability": 0.30, "repetitiveness": 0.25, "reach": 0.25, "manual_effort": 0.20}
BONUS_UNPAID, BONUS_INFO = 0.05, 0.05
INFO_PREFIXES = ("4.A.1.", "4.A.2.", "4.A.3.b.")   # O*NET: information input, mental processes, computers and documenting
TOP_N = 5

def load():
    N = {}
    for f in glob.glob(os.path.join(ROOT, "nodes", "**", "*.yaml"), recursive=True):
        n = yaml.safe_load(open(f)); N[n["id"]] = n
    return N

def context():
    c = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "onet_31_0_work_context_selected.csv"))):
        c[(r["onet_soc"], r["role_in_scoring"])] = float(r["context_value_1_to_5"])
    return c

def scc(graph):
    """Tarjan's algorithm. graph: dict node -> list of nodes."""
    idx, low, on, st, out, i = {}, {}, set(), [], [], [0]
    sys.setrecursionlimit(10000)
    def go(v):
        idx[v] = low[v] = i[0]; i[0] += 1; st.append(v); on.add(v)
        for w in graph.get(v, []):
            if w not in idx: go(w); low[v] = min(low[v], low[w])
            elif w in on: low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            comp = []
            while True:
                w = st.pop(); on.discard(w); comp.append(w)
                if w == v: break
            out.append(comp)
    for v in list(graph):
        if v not in idx: go(v)
    return out

def main():
    N, ctx = load(), context()
    tasks = {i: n for i, n in N.items() if n["kind"] == "task"}
    scored = {i: n for i, n in tasks.items() if n["lifecycle"]["stage"] not in ("merged", "obsolete")}
    # reach scaling within work mode
    by_mode = {}
    for i, n in scored.items():
        by_mode.setdefault(n["work_mode"], []).append(n["score_inputs"]["reach"]["value"])
    def reach_norm(mode, v):
        lo, hi = math.log10(min(by_mode[mode])), math.log10(max(by_mode[mode]))
        return 0.5 if hi == lo else (math.log10(v) - lo) / (hi - lo)
    rows = []
    for i, n in scored.items():
        si = n["score_inputs"]; occ = si["proxy_occupation"]
        rep = (ctx[(occ, "repetitiveness")] - 1) / 4
        man = (ctx[(occ, "manual_effort")] - 1) / 4
        rch = reach_norm(n["work_mode"], si["reach"]["value"])
        aut = (si["ai_automatability"]["value"] - 1) / 4
        dwas = n["classification"]["onet_dwa"]
        info_share = sum(1 for d in dwas if d.startswith(INFO_PREFIXES)) / len(dwas)
        base = W["automatability"] * aut + W["repetitiveness"] * rep + W["reach"] * rch + W["manual_effort"] * man
        bonus = (BONUS_UNPAID if n["work_mode"] == "unpaid" else 0) + BONUS_INFO * info_share
        score = min(1.0, base + bonus)
        unit = n["id"]; cur = n
        while cur["kind"] != "unit": cur = N[cur["parent"]]
        fn = n["parent"]; fn = N[fn]["parent"]
        stage = n["lifecycle"]["stage"]
        rows.append({"task": i, "name": n["name"], "unit": cur["id"], "function": fn, "work_mode": n["work_mode"], "stage": stage,
                     "score": round(score, 3), "automatability": round(aut, 2), "repetitiveness": round(rep, 2), "reach_scaled": round(rch, 2),
                     "manual_effort": round(man, 2), "info_dwa_share": round(info_share, 2), "bonus": round(bonus, 3),
                     "reach_value_pct": si["reach"]["value"], "reach_measure": si["reach"]["measure"], "proxy_occupation": occ,
                     "candidate_for_bundle": stage != "automated"})
    rows.sort(key=lambda r: (-r["score"], r["task"]))
    for k, r in enumerate(rows, 1): r["rank"] = k
    cols = ["rank", "task", "name", "unit", "function", "work_mode", "stage", "score", "automatability", "repetitiveness", "reach_scaled", "manual_effort",
            "info_dwa_share", "bonus", "reach_value_pct", "reach_measure", "proxy_occupation", "candidate_for_bundle"]
    os.makedirs(os.path.join(ROOT, "output"), exist_ok=True)
    with open(os.path.join(ROOT, "output", "task_scores.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    # work-graph cycles
    g = {i: [l["id"] for l in n.get("outputs_to", []) if N[l["id"]]["kind"] in ("task", "workflow")] for i, n in N.items() if n["kind"] in ("task", "workflow")}
    comps = [c for c in scc(g) if len(c) > 1]
    comps.sort(key=len, reverse=True)
    # bundles
    L = ["# Task bundles and scores (generated by scripts/score.py)", "",
         "A KarmaWeb project is a bundle of high-scoring tasks for one kind of unit. Scores are a draft ranking from the method in `scoring.md`, "
         "not a measurement. Merged and obsolete tasks are left out; already-automated tasks are shown in the table but kept out of bundles.", ""]
    for unit in sorted({r["unit"] for r in rows}):
        ur = [r for r in rows if r["unit"] == unit]
        cand = [r for r in ur if r["candidate_for_bundle"]][:TOP_N]
        L += [f"## {N[unit]['name']} (`{unit}`)", "", f"Bundle: top {len(cand)} candidate tasks, mean score {sum(r['score'] for r in cand)/len(cand):.3f}.", "",
              "| rank in unit | task | function | mode | stage | score | why it scores high |", "|---|---|---|---|---|---|---|"]
        for k, r in enumerate(cand, 1):
            n = tasks[r["task"]]
            why = f"repetition {r['repetitiveness']:.2f}, reach {r['reach_value_pct']}% ({r['reach_measure'].split('_')[0]}), automatability {n['score_inputs']['ai_automatability']['value']}/5"
            L.append(f"| {k} | {r['name']} | {N[r['function']]['name']} | {r['work_mode']} | {r['stage']} | {r['score']:.3f} | {why} |")
        L += ["", "All scored tasks in this unit:", "", "| task | stage | score |", "|---|---|---|"] + [f"| {r['name']} | {r['stage']} | {r['score']:.3f}{' (already automated)' if not r['candidate_for_bundle'] else ''} |" for r in ur]
        L += [""]
    skipped = [(i, n["lifecycle"]["stage"]) for i, n in tasks.items() if n["lifecycle"]["stage"] in ("merged", "obsolete")]
    L += ["## Not scored", ""] + [f"- `{i}`: {s}" + (f", merged into `{tasks[i]['lifecycle']['merged_into']}`" if s == "merged" else f", replaced by `{tasks[i]['lifecycle'].get('replaced_by', 'none')}`") for i, s in skipped] + [""]
    L += ["## Cycles in the work graph", "", f"Strongly connected groups of tasks (each member can reach every other by following outputs): {len(comps)}.", ""]
    for c in comps:
        L += [f"- {len(c)} tasks: " + ", ".join(f"`{x}`" for x in sorted(c)), ""]
    open(os.path.join(ROOT, "output", "bundles.md"), "w").write("\n".join(L))
    print(f"{len(rows)} tasks scored; top 5:")
    for r in rows[:5]: print(f"  {r['rank']}. {r['score']:.3f} {r['task']} [{r['unit']}]")
    print("cycles:", [len(c) for c in comps])

if __name__ == "__main__":
    main()
