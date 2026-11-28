import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

def refresh(username, filename):
    path = ROOT / "data" / filename

    previous = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({
            "query": QUERY,
            "variables": {"login": username}
        }).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + os.environ["PROFILE_TOKEN"],
            "Content-Type": "application/json",
            "User-Agent": "combined-contribution-graph"
        }
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)

    if result.get("errors"):
        raise RuntimeError(result["errors"])

    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]

    latest = {
        day["date"]: day["contributionCount"]
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    }

    if not latest or sum(latest.values()) != calendar["totalContributions"]:
        raise ValueError("Invalid contribution calendar")

    if filename == "company.json":
        old_overlap = sum(previous.get(d, 0) for d in latest)

        if sum(latest.values()) < old_overlap:
            print("Professional data decreased. Archive preserved.")
            return

    previous.update(latest)

    path.write_text(
        json.dumps(previous, indent=2, sort_keys=True) + "\n",
        encoding="utf-8"
    )

    print(username, calendar["totalContributions"])


refresh("Abhi-2812", "personal.json")
refresh("abhishekchaskar-ztudium", "company.json")
