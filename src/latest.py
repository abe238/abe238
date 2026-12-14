#!/usr/bin/env python3
"""Find the newest release across Abe's AI repos and write latest.json for build.py.

Runs in the scheduled GitHub Action. Only repos in ALLOW count, so the card stays on
AI and AI-for-social-impact work. Keeps the current card when nothing newer is found
or the API fails. Needs GH_TOKEN (the workflow's GITHUB_TOKEN is enough for public repos).
"""
import datetime, json, os, re, sys, urllib.request

ALLOW = ["abe238/fastsecrets", "abe238/sparephone", "abe238/marathon", "abe238/onionskin", "abe238/hotinai",
         "abe238/secrets-index", "abe238/volatility-driven-decay", "abe238/clm-tune-mlx", "abe238/nhc-pp-cli",
         "abe238/shelters-pp-cli", "abe238/claude-video-plus", "abe238/gemini-deep-research",
         "decision-tune/decision-tune", "decision-tune/realstop", "decision-tune/realstopbench"]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "latest.json")

def get(path):
    req = urllib.request.Request("https://api.github.com/" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-latest",
        **({"Authorization": "Bearer " + os.environ["GH_TOKEN"]} if os.environ.get("GH_TOKEN") else {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

best = None
for full in ALLOW:
    try:
        rel = get(f"repos/{full}/releases?per_page=5")
        repo = get(f"repos/{full}")
    except Exception as e:
        print("skip", full, e, file=sys.stderr); continue
    if repo.get("private") or repo.get("fork"): continue
    for r in rel:
        if r.get("draft") or r.get("prerelease") or not r.get("published_at"): continue
        if not best or r["published_at"] > best[0]["published_at"]:
            best = (r, repo)
        break

cur = json.load(open(OUT)) if os.path.exists(OUT) else {}
if not best:
    print("no release found; keeping current card"); sys.exit(0)
r, repo = best
if cur.get("published_at", "") >= r["published_at"]:
    print("card already current:", cur.get("title")); sys.exit(0)

NAMES = {"marathon": "Marathon", "onionskin": "Onionskin", "decision-tune": "DecisionTune", "realstop": "RealStop",
         "hotinai": "hotin", "volatility-driven-decay": "VDD", "realstopbench": "RealStopBench"}
name = NAMES.get(repo["name"], repo["name"])
tag = r["tag_name"].lstrip("v")
d = datetime.datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")).date()
line = re.sub(r"\s*[\u2014\u2013]\s*", ", ", (repo.get("description") or "").strip())
card = {"published_at": r["published_at"], "date": f"{d:%b} {d.day}, {d.year}",
        "title": f"{name} {tag} released", "line": line or f"A new release of {name}.",
        "url": repo.get("homepage") or r["html_url"]}
json.dump(card, open(OUT, "w"), indent=2)
print("new card:", card["title"])
