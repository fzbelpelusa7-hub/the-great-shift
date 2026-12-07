"""Fetch league 760598 from the FPL API and write data.json for the page."""
import json, time, urllib.request, urllib.error
from datetime import datetime, timezone

LEAGUE_ID = 760598
BASE = "https://fantasy.premierleague.com/api/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; great-shift-tracker/1.0)",
    "Accept": "application/json",
}

def get(path, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = e
            time.sleep(3 * (i + 1))
    raise SystemExit(f"Could not fetch {path}: {last}")

def league_entries():
    entries, page, name = [], 1, "League"
    while True:
        d = get(f"leagues-classic/{LEAGUE_ID}/standings/?page_standings={page}")
        name = d["league"]["name"]
        entries += d["standings"]["results"]
        if not d["standings"].get("has_next"):
            return name, entries
        page += 1

def main():
    name, entries = league_entries()
    out = []
    for e in entries:
        hist = get(f"entry/{e['entry']}/history/")
        h = hist["current"]
        chips = [{"name": c["name"], "gw": c["event"]} for c in hist.get("chips", [])]
        rows, prev = [], 0
        for g in h:
            rows.append({
                "gw": g["event"],
                "pts": g["total_points"] - prev,   # net of transfer hits
                "total": g["total_points"],
                "bench": g.get("points_on_bench", 0),
                "cost": g.get("event_transfers_cost", 0),
                "tr": g.get("event_transfers", 0),
            })
            prev = g["total_points"]
        out.append({"id": e["entry"], "team": e["entry_name"],
                    "mgr": e["player_name"], "history": rows,
                    "chips": chips})
        time.sleep(0.4)
    if not any(m["history"] for m in out):
        raise SystemExit("No gameweek history returned; leaving data.json unchanged.")
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"league": name,
                   "updated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
                   "entries": out}, f, ensure_ascii=False, indent=1)
    print(f"Wrote {len(out)} managers.")

main()
