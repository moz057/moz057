"""Gets the numbers for the activity panel from GitHub into data/stats.json. Runs every day from the workflow."""
import json, os, pathlib, urllib.request
LOGIN = "moz057"
QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    nodes { name languages(first: 20) { edges { size node { name } } } } } } }"""
ask = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
                             {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
answer = json.load(urllib.request.urlopen(ask, timeout=30))
if answer.get("errors"): raise SystemExit(answer["errors"])
user = answer["data"]["user"]
calendar = user["contributionsCollection"]["contributionCalendar"]
days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
# This page's own repository and empty ones are not projects.
repos = [r for r in user["repositories"]["nodes"] if r["name"] != LOGIN and r["languages"]["edges"]]
languages = {}
for r in repos:
    for e in r["languages"]["edges"]: languages[e["node"]["name"]] = languages.get(e["node"]["name"], 0) + e["size"]
stats = {"total": calendar["totalContributions"], "days": {d["date"]: d["contributionCount"] for d in days if d["contributionCount"]},
         "first": days[0]["date"], "last": days[-1]["date"], "projects": len(repos), "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1]))}
pathlib.Path(__file__).parent.parent.joinpath("data", "stats.json").write_text(json.dumps(stats) + "\n")
