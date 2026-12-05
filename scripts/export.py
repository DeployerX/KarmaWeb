#!/usr/bin/env python3
"""Build karmaweb.json from the node files.

    python3 scripts/export.py
    python3 scripts/export.py --out karmaweb.json

Runs scripts/validate.py, then scripts/score.py, then writes one JSON file.
The file is the live map. It does not change nodes, scores, or validation rules.
If validation fails, nothing is written.

GitHub pull requests are read from the public API. In GitHub Actions the
workflow passes GITHUB_TOKEN. Locally a token is optional for a public repo.
"""
import argparse, csv, glob, json, os, re, subprocess, sys, urllib.error, urllib.request
from datetime import datetime, timezone
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_VERSION = "0"
MAX_BYTES = 2 * 1024 * 1024
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
KINDS = ("economy", "function", "industry", "natural_environment", "task", "unit", "unit_type", "workflow")
INDUSTRY_LEVELS = ("class", "division", "sector")
UNIT_TYPES = ("business", "government", "household", "nonprofit", "rest_of_world")
STAGES = ("active", "automated", "emerging", "improved", "merged", "obsolete")
FORWARD_LINKS = ("supplies_to", "outputs_to")


def run_script(name):
    script = os.path.join(ROOT, "scripts", name)
    result = subprocess.run([sys.executable, script], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(result.returncode)


def git(args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip() or "git failed"
        sys.exit(message)
    return result.stdout


def commit_sha(explicit):
    raw = (explicit or os.environ.get("KARMAWEB_COMMIT") or "HEAD").strip()
    return git(["rev-parse", "--verify", raw]).strip()


def contributor_count():
    emails = set()
    for line in git(["log", "HEAD", "--format=%aE"]).splitlines():
        mail = line.strip().lower()
        if mail:
            emails.add(mail)
    return len(emails)


def load_nodes():
    nodes, paths = {}, {}
    pattern = os.path.join(ROOT, "nodes", "**", "*.yaml")
    for path in sorted(glob.glob(pattern, recursive=True)):
        node = yaml.safe_load(open(path))
        nid = node["id"]
        if nid in nodes:
            sys.exit(f"duplicate id {nid}")
        nodes[nid] = node
        paths[nid] = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return nodes, paths


def load_sources():
    path = os.path.join(ROOT, "sources", "sources.yaml")
    return yaml.safe_load(open(path)) or {}


def load_scores():
    path = os.path.join(ROOT, "output", "task_scores.csv")
    scores = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            scores[row["task"]] = round(float(row["score"]), 3)
    return scores


def source_list(node, registry):
    keys = []
    for key in node.get("sources") or []:
        if key not in keys:
            keys.append(key)
    for key in (node.get("lifecycle") or {}).get("sources") or []:
        if key not in keys:
            keys.append(key)
    listed = []
    for key in keys:
        record = registry.get(key) or {}
        item = {}
        if record.get("title"):
            item["title"] = record["title"]
        if record.get("url"):
            item["url"] = record["url"]
        if item:
            listed.append(item)
    return listed


def blank_counts(keys):
    return {key: 0 for key in keys}


def bump(counts, key):
    counts[key] = counts.get(key, 0) + 1


def build_stats(nodes):
    by_level = blank_counts(KINDS)
    by_industry = blank_counts(INDUSTRY_LEVELS)
    by_unit = blank_counts(UNIT_TYPES)
    by_stage = blank_counts(STAGES)
    tasks = 0
    for node in nodes.values():
        bump(by_level, node["kind"])
        if node.get("level"):
            bump(by_industry, node["level"])
        if node.get("unit_type"):
            bump(by_unit, node["unit_type"])
        if node["kind"] == "task":
            tasks += 1
            bump(by_stage, node["lifecycle"]["stage"])
    improved = by_stage.get("improved", 0) + by_stage.get("automated", 0)
    percent = round(100.0 * improved / tasks, 1) if tasks else 0.0
    return {
        "contributors": contributor_count(),
        "nodes_by_industry_level": by_industry,
        "nodes_by_level": by_level,
        "nodes_by_unit_type": by_unit,
        "open_pull_requests": 0,
        "tasks_by_lifecycle_stage": by_stage,
        "tasks_improved_or_automated_percent": percent,
    }


def build_nodes(nodes, paths, registry, scores, repo, sha):
    exported = []
    for nid in sorted(nodes):
        node = nodes[nid]
        lifecycle = node.get("lifecycle") or {}
        stage = lifecycle.get("stage")
        if node["kind"] == "task" and stage not in ("merged", "obsolete") and nid not in scores:
            sys.exit(f"no priority score for {nid}")
        exported.append({
            "automation_status": stage,
            "codes": node.get("codes"),
            "description": (node.get("description") or "").strip(),
            "github_url": f"https://github.com/{repo}/blob/{sha}/{paths[nid]}",
            "id": nid,
            "kind": node["kind"],
            "level": node.get("level"),
            "lifecycle_stage": stage,
            "merged_into": lifecycle.get("merged_into"),
            "name": node["name"],
            "parent": node.get("parent"),
            "priority_score": scores.get(nid),
            "replaced_by": lifecycle.get("replaced_by"),
            "sources": source_list(node, registry),
            "unit_type": node.get("unit_type"),
        })
    return exported


def flow_record(flow):
    item = {"basis": flow["basis"], "type": flow["type"]}
    if "paid" in flow:
        item["paid"] = bool(flow["paid"])
    return item


def build_links(nodes):
    links = []
    for nid in sorted(nodes):
        node = nodes[nid]
        for relation in FORWARD_LINKS:
            for link in node.get(relation) or []:
                flows = [flow_record(flow) for flow in link.get("flows") or []]
                flows.sort(key=lambda item: (item["type"], item["basis"], "paid" in item, bool(item.get("paid"))))
                links.append({
                    "basis": sorted({item["basis"] for item in flows}),
                    "flow_types": sorted({item["type"] for item in flows}),
                    "flows": flows,
                    "layer": link.get("layer"),
                    "relation": relation,
                    "source": nid,
                    "strength": link.get("strength"),
                    "target": link["id"],
                })
    links.sort(key=lambda item: (item["source"], item["target"], item["relation"], item["layer"] or ""))
    return links


def repo_name():
    repo = os.environ.get("GITHUB_REPOSITORY", "DeployerX/KarmaWeb").strip()
    if not REPO_RE.match(repo):
        sys.exit("GITHUB_REPOSITORY must be an owner/name pair")
    return repo


def github_json(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "KarmaWeb-export",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, response.headers.get("Link")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        sys.exit(f"GitHub API {exc.code} for {url.split('?')[0]}: {detail}")
    except urllib.error.URLError as exc:
        sys.exit(f"GitHub API request failed: {exc.reason}")


def next_link(header):
    if not header:
        return None
    for part in header.split(","):
        if 'rel="next"' in part:
            match = re.search(r"<([^>]+)>", part)
            if match:
                return match.group(1)
    return None


def github_pages(url):
    items = []
    while url:
        payload, header = github_json(url)
        if not isinstance(payload, list):
            sys.exit("GitHub API returned an unexpected payload")
        items.extend(payload)
        url = next_link(header)
    return items


def node_ids_from_files(files):
    found = set()
    for item in files:
        for key in ("filename", "previous_filename"):
            path = item.get(key) or ""
            if path.startswith("nodes/") and path.endswith(".yaml"):
                found.add(os.path.splitext(os.path.basename(path))[0])
    return sorted(found)


def pull_files(repo, number):
    url = f"https://api.github.com/repos/{repo}/pulls/{number}/files?per_page=100"
    return github_pages(url)


def open_pulls(repo):
    url = f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100&sort=created&direction=asc"
    return github_pages(url)


def recent_merged(repo, limit=15):
    collected = []
    url = f"https://api.github.com/repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100"
    pages = 0
    while url and pages < 10:
        payload, header = github_json(url)
        pages += 1
        if not payload:
            break
        for pull in payload:
            if pull.get("merged_at"):
                collected.append(pull)
        collected.sort(key=lambda pull: (pull["merged_at"], pull["number"]), reverse=True)
        oldest_updated = min(pull["updated_at"] for pull in payload)
        if len(collected) >= limit and oldest_updated < collected[limit - 1]["merged_at"]:
            break
        if len(payload) < 100:
            break
        url = next_link(header)
    return collected[:limit]


def pull_brief(pull):
    return {"number": pull["number"], "title": pull["title"], "url": pull["html_url"]}


def build_in_progress(repo, pulls):
    by_node = {}
    for pull in pulls:
        brief = pull_brief(pull)
        for nid in node_ids_from_files(pull_files(repo, pull["number"])):
            by_node.setdefault(nid, []).append(brief)
    listed = []
    for nid in sorted(by_node):
        requests = sorted(by_node[nid], key=lambda item: item["number"])
        listed.append({"id": nid, "pull_requests": requests})
    return listed


def build_recent_changes(repo, pulls):
    changes = []
    for pull in pulls:
        changes.append({
            "merged_at": pull["merged_at"],
            "nodes": node_ids_from_files(pull_files(repo, pull["number"])),
            "number": pull["number"],
            "title": pull["title"],
            "url": pull["html_url"],
        })
    return changes


def main():
    parser = argparse.ArgumentParser(description="Write karmaweb.json from the node files.")
    parser.add_argument("--out", default=os.path.join(ROOT, "karmaweb.json"))
    parser.add_argument("--commit", help="Commit SHA to record. Defaults to HEAD.")
    args = parser.parse_args()

    run_script("validate.py")
    run_script("score.py")

    nodes, paths = load_nodes()
    registry = load_sources()
    scores = load_scores()
    sha = commit_sha(args.commit)
    repo = repo_name()
    stats = build_stats(nodes)
    opens = open_pulls(repo)
    stats["open_pull_requests"] = len(opens)

    document = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": sha,
        "stats": stats,
        "nodes": build_nodes(nodes, paths, registry, scores, repo, sha),
        "links": build_links(nodes),
        "in_progress": build_in_progress(repo, opens),
        "recent_changes": build_recent_changes(repo, recent_merged(repo)),
    }

    text = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    raw = text.encode("utf-8")
    if len(raw) > MAX_BYTES:
        sys.exit(f"karmaweb.json is {len(raw)} bytes, over the 2 MB limit")
    out = os.path.abspath(args.out)
    temporary = out + ".tmp"
    try:
        with open(temporary, "wb") as handle:
            handle.write(raw)
        os.replace(temporary, out)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    print(f"wrote {out} ({len(raw)} bytes)")
    print(json.dumps(stats, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
