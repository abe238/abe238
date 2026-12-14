#!/usr/bin/env python3
"""Find the three most recent releases across Abe's AI repos (one per repo) and write latest.json for build.py.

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

NAMES = {"marathon": "Marathon", "onionskin": "Onionskin", "decision-tune": "DecisionTune", "realstop": "RealStop",
         "hotinai": "hotin", "volatility-driven-decay": "VDD", "realstopbench": "RealStopBench"}

SITES = {"fastsecrets": "https://fastsecrets.abediaz.ai", "sparephone": "https://sparephone.abediaz.ai",
         "marathon": "https://marathon.abediaz.ai", "onionskin": "https://onionskin.abediaz.ai", "hotinai": "https://hotin.ai",
         "secrets-index": "https://secrets-index.abediaz.ai", "decision-tune": "https://decisiontune.com",
         "realstop": "https://decisiontune.com/realstop/"}

found = []  # newest stable release of each allowed repo
for full in ALLOW:
    try:
        rel = get(f"repos/{full}/releases?per_page=10")
        repo = get(f"repos/{full}")
    except Exception as e:
        print("skip", full, e, file=sys.stderr); continue
    if repo.get("private") or repo.get("fork"): continue
    r = next((r for r in rel if not r.get("draft") and not r.get("prerelease") and r.get("published_at")), None)
    if r: found.append((r, repo))

if not found:
    print("no releases found; keeping current card"); sys.exit(0)
found.sort(key=lambda x: x[0]["published_at"], reverse=True)

items = []
for r, repo in found[:3]:
    d = datetime.datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")).date()
    line = re.sub(r"\s*[\u2014\u2013]\s*", ", ", (repo.get("description") or "").strip())
    items.append({"published_at": r["published_at"], "date": f"{d:%b} {d.day}, {d.year}",
                  "name": NAMES.get(repo["name"], repo["name"]), "version": r["tag_name"].lstrip("v"),
                  "line": line or "A new release.", "url": repo.get("homepage") or SITES.get(repo["name"]) or r["html_url"]})

cur = json.load(open(OUT)) if os.path.exists(OUT) else {}
if cur.get("items") == items:
    print("card already current"); sys.exit(0)
json.dump({"items": items}, open(OUT, "w"), indent=2)
print("updated:", ", ".join(f"{i['name']} {i['version']}" for i in items))
