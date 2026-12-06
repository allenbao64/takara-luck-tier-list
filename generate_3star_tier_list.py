#!/usr/bin/env python3
"""
Takara Cards - 3-Star (★★★) Luck Tier List Generator
Fetches live stats from Takara Cards profiles and outputs a formatted 3-star tier list.
"""

import datetime
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
from typing import Dict, List, Optional, Tuple

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "players.json")

# Tier thresholds for 3-Star (★★★) luck:
# 3-star pull rates typically span ~0.30% to 0.70%+
TIERS = [
    ("WTF LUCK (0.60%+)", 0.60, float("inf")),
    ("GOD LUCK (0.52%-0.59%)", 0.52, 0.60),
    ("GOOD LUCK (0.46%-0.51%)", 0.46, 0.52),
    ("MID LUCK (0.40%-0.45%)", 0.40, 0.46),
    ("ASS LUCK (0.00%-0.39%)", 0.00, 0.40),
]


def extract_player_id(identifier: str) -> str:
    """Extracts UUID player id from a full URL or raw ID."""
    match = re.search(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        identifier,
    )
    return match.group(0) if match else identifier.strip()


def fetch_player_3star_stats(player_id: str) -> Tuple[Optional[float], Optional[int], Optional[str]]:
    """
    Fetches the stats page for player_id.
    Returns: (three_star_percentage, three_star_count, scraped_username)
    """
    url = f"https://www.takara-cards.me/joueur/{player_id}/stats"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        print(f"[!] HTTP error {e.code} for player {player_id}", file=sys.stderr)
        return None, None, None
    except Exception as e:
        print(f"[!] Network error for player {player_id}: {e}", file=sys.stderr)
        return None, None, None

    # Scrape username
    username = None
    m_user = re.search(r"Statistiques de ([^<\"\\\\]+)", html)
    if m_user:
        username = m_user.group(1).strip()

    # Isolate the rarity breakdown table
    m_table = re.search(
        r"<thead><tr><th>Rareté</th><th>Tirées</th><th>Part</th><th>Médiane</th></tr></thead><tbody>(.*?)</tbody>",
        html,
        re.DOTALL,
    )
    search_area = m_table.group(1) if m_table else html

    pct = None
    count = None

    # Find 3-star stats
    m = re.search(
        r"<tr[^>]*>.*?<span class=\"sr-only\">★★★</span>.*?"
        r"<td[^>]*>([\d\s\u00a0\u202f]+)</td>\s*"
        r"<td[^>]*>([0-9]+(?:[,\.][0-9]+)?)\s*%</td>",
        search_area,
        re.DOTALL,
    )
    if m:
        count = int(re.sub(r"\s+", "", m.group(1)))
        pct = float(m.group(2).replace(",", "."))

    return pct, count, username


def assign_tier(pct: float) -> str:
    for name, min_val, max_val in TIERS:
        if min_val <= pct < max_val or (max_val == float("inf") and pct >= min_val):
            return name
    return TIERS[-1][0]


def generate_tier_list(players_data: List[Dict]) -> str:
    """Groups players into tiers and formats the tier list."""
    tier_groups: Dict[str, List[Dict]] = {name: [] for name, _, _ in TIERS}

    for p in players_data:
        tier = assign_tier(p["pct"])
        tier_groups[tier].append(p)

    # Sort each tier descending by percentage, then alphabetically by name
    for tier in tier_groups:
        tier_groups[tier].sort(key=lambda x: (-x["pct"], x["name"]))

    now = datetime.datetime.now()
    month_name = now.strftime("%b").lower()
    date_str = f"{month_name} {now.day} {now.year}"

    output_lines = [f"3-STAR LUCK TIER LIST (updated: {date_str})", ""]

    for tier_name, _, _ in TIERS:
        output_lines.append(tier_name)
        group = tier_groups[tier_name]
        for p in group:
            output_lines.append(f"{p['name']} {p['pct']:.2f}%")
        output_lines.append("")

    return "\n".join(output_lines).rstrip()


def main():
    if not os.path.exists(CONFIG_FILE):
        print(f"Error: {CONFIG_FILE} not found. Please create it first.")
        sys.exit(1)

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    active_players = {}
    missing_players = []

    for name, raw_id in config.items():
        if not raw_id or "PASTE_PLAYER_ID" in raw_id:
            missing_players.append(name)
        else:
            active_players[name] = extract_player_id(raw_id)

    if not active_players:
        print("No player IDs configured in players.json yet.")
        sys.exit(0)

    print(f"Fetching 3-star stats for {len(active_players)} players...")
    results = []

    for idx, (name, pid) in enumerate(active_players.items()):
        if idx > 0:
            time.sleep(0.5)
        pct, count, username = fetch_player_3star_stats(pid)
        if pct is not None:
            results.append({
                "name": name,
                "pct": pct,
                "count": count,
                "takara_username": username,
                "id": pid,
            })
            print(f"  ✓ {name}: {pct:.2f}% ({count} 3-stars)")
        else:
            print(f"  ✗ {name}: Failed to fetch stats for ID {pid}")

    print("\n" + "=" * 40)
    print("Tier list ready to copy into your chat:")
    print("=" * 40 + "\n")
    tier_list_text = generate_tier_list(results)
    print(tier_list_text)

    if missing_players:
        print("\n" + "-" * 40)
        print(f"Note: {len(missing_players)} friends are waiting for IDs in players.json:")
        print(", ".join(missing_players))


if __name__ == "__main__":
    main()
