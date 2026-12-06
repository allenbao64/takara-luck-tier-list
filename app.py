import streamlit as st
import datetime
from zoneinfo import ZoneInfo
import json
import os
import re
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Tuple

# Page configuration
st.set_page_config(
    page_title="Takara Luck Tier List",
    page_icon="🎴",
    layout="centered",
    initial_sidebar_state="collapsed",
)

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "players.json")
CACHE_FILE = os.path.join(os.path.dirname(__file__), "cached_stats.json")
TORONTO_TZ = ZoneInfo("America/Toronto")

CROWN_TIERS = [
    ("WTF LUCK (0.20%+)", 0.20, float("inf")),
    ("GOD LUCK (0.14%-0.20%)", 0.14, 0.20),
    ("GOOD LUCK (0.10%-0.13%)", 0.10, 0.14),
    ("MID LUCK (0.06%-0.09%)", 0.06, 0.10),
    ("ASS LUCK (0.00%-0.05%)", 0.00, 0.06),
]

THREE_STAR_TIERS = [
    ("WTF LUCK (0.60%+)", 0.60, float("inf")),
    ("GOD LUCK (0.52%-0.59%)", 0.52, 0.60),
    ("GOOD LUCK (0.46%-0.51%)", 0.46, 0.52),
    ("MID LUCK (0.40%-0.45%)", 0.40, 0.46),
    ("ASS LUCK (0.00%-0.39%)", 0.00, 0.40),
]


def load_players() -> Dict[str, str]:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_players(players_dict: Dict[str, str]) -> None:
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(players_dict, f, indent=2, ensure_ascii=False)


def load_cached_stats() -> Tuple[List[Dict], str]:
    """Loads previously saved stats so the page loads instantly with zero wait."""
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                obj = json.load(f)
                return obj.get("data", []), obj.get("updated_time", "Unknown")
        except Exception:
            pass
    return [], "Never (Click Refresh)"


def save_cached_stats(data: List[Dict], updated_time: str) -> None:
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"updated_time": updated_time, "data": data}, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def extract_player_id(identifier: str) -> str:
    match = re.search(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        identifier,
    )
    return match.group(0) if match else identifier.strip()


def parse_rarity_row(search_area: str, label: str) -> Tuple[Optional[float], Optional[int]]:
    """Extracts (percentage, count) for a given rarity label from the stats table."""
    pattern = (
        rf"<tr[^>]*>.*?<span class=\"sr-only\">{re.escape(label)}</span>.*?"
        r"<td[^>]*>([\d\s\u00a0\u202f]+)</td>\s*"
        r"<td[^>]*>([0-9]+(?:[,\.][0-9]+)?)\s*%</td>"
    )
    m = re.search(pattern, search_area, re.DOTALL)
    if not m:
        return None, None
    count = int(re.sub(r"\s+", "", m.group(1)))
    pct = float(m.group(2).replace(",", "."))
    return pct, count


def fetch_single_player(name_and_raw_id: Tuple[str, str]) -> Dict:
    name, raw_id = name_and_raw_id
    pid = extract_player_id(raw_id)
    if not pid or "PASTE_PLAYER_ID" in pid:
        return {"name": name, "crown_pct": None, "star3_pct": None}

    url = f"https://www.takara-cards.me/joueur/{pid}/stats"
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
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except Exception:
        return {"name": name, "crown_pct": None, "star3_pct": None}

    m_table = re.search(
        r"<thead><tr><th>Rareté</th><th>Tirées</th><th>Part</th><th>Médiane</th></tr></thead><tbody>(.*?)</tbody>",
        html,
        re.DOTALL,
    )
    search_area = m_table.group(1) if m_table else html

    c_pct, c_count = parse_rarity_row(search_area, "Couronne")
    s_pct, s_count = parse_rarity_row(search_area, "★★★")

    return {
        "name": name,
        "crown_pct": c_pct,
        "crown_count": c_count,
        "star3_pct": s_pct,
        "star3_count": s_count,
    }


def refresh_live_stats(players_dict: Dict[str, str]) -> Tuple[List[Dict], str]:
    """Fetches stats in parallel (takes ~2 seconds for 20 players) with live progress bar."""
    items = list(players_dict.items())
    total = len(items) if items else 1
    results = []

    progress_bar = st.progress(0, text="Connecting to Takara Cards...")
    
    # Run 5 concurrent threads
    with ThreadPoolExecutor(max_workers=5) as executor:
        for idx, res in enumerate(executor.map(fetch_single_player, items)):
            if res.get("crown_pct") is not None or res.get("star3_pct") is not None:
                results.append(res)
            progress_bar.progress((idx + 1) / total, text=f"Refreshing {res['name']} ({idx + 1}/{total})...")

    progress_bar.empty()
    now_toronto = datetime.datetime.now(TORONTO_TZ)
    month_name = now_toronto.strftime("%b").lower()
    updated_str = f"{month_name} {now_toronto.day} {now_toronto.year} at {now_toronto.strftime('%I:%M %p')} ET"
    
    save_cached_stats(results, updated_str)
    return results, updated_str


def format_tier_list(data: List[Dict], tier_type: str) -> str:
    tiers = CROWN_TIERS if tier_type == "crown" else THREE_STAR_TIERS
    pct_key = "crown_pct" if tier_type == "crown" else "star3_pct"
    header_name = "CROWN LUCK TIER LIST" if tier_type == "crown" else "3-STAR LUCK TIER LIST"

    tier_groups = {name: [] for name, _, _ in tiers}
    for p in data:
        pct = p.get(pct_key)
        if pct is None:
            continue
        assigned = False
        for name, min_val, max_val in tiers:
            if min_val <= pct < max_val or (max_val == float("inf") and pct >= min_val):
                tier_groups[name].append((p["name"], pct))
                assigned = True
                break
        if not assigned:
            tier_groups[tiers[-1][0]].append((p["name"], pct))

    for name in tier_groups:
        tier_groups[name].sort(key=lambda x: (-x[1], x[0]))

    lines = [header_name, ""]
    for name, _, _ in tiers:
        lines.append(name)
        for player_name, pct in tier_groups[name]:
            lines.append(f"{player_name} {pct:.2f}%")
        lines.append("")

    return "\n".join(lines).rstrip()


# Main UI
st.title("🎴 Takara Luck Tier List")
st.caption("Live Gacha Pull Luck for the Group Chat")

players = load_players()

# Initialize session state with cached data on startup
if "player_data" not in st.session_state or "last_updated" not in st.session_state:
    cached_data, cached_time = load_cached_stats()
    st.session_state.player_data = cached_data
    st.session_state.last_updated = cached_time

# Controls row
col1, col2 = st.columns([3, 1])
with col2:
    if st.button("🔄 Refresh Data", use_container_width=True):
        new_data, new_time = refresh_live_stats(players)
        st.session_state.player_data = new_data
        st.session_state.last_updated = new_time
        st.rerun()

with col1:
    st.markdown(f"**Last updated:** `{st.session_state.last_updated}`")

# If no data exists at all (e.g. first time before any cache), offer one-click fetch
if not st.session_state.player_data:
    st.info("No stats cached yet. Click below to fetch the initial data.")
    if st.button("Fetch Initial Stats", type="primary"):
        new_data, new_time = refresh_live_stats(players)
        st.session_state.player_data = new_data
        st.session_state.last_updated = new_time
        st.rerun()
    st.stop()

# Main Tier Lists
tab1, tab2 = st.tabs(["👑 Crown Luck", "★★★ 3-Star Luck"])

with tab1:
    crown_text = format_tier_list(st.session_state.player_data, "crown")
    st.code(crown_text, language="text")

with tab2:
    star3_text = format_tier_list(st.session_state.player_data, "3star")
    st.code(star3_text, language="text")

# Player Management Section
st.write("---")
with st.expander("⚙️ Manage Players List (Add / Edit / Remove)"):
    st.write("Modify the player roster below. You can paste either the full Takara profile URL or just the player UUID.")
    
    table_data = [
        {"Name": name, "Profile URL or ID": pid}
        for name, pid in players.items()
    ]
    
    edited_data = st.data_editor(
        table_data,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Name": st.column_config.TextColumn("Player Name", required=True),
            "Profile URL or ID": st.column_config.TextColumn(
                "Takara URL or Player UUID",
                required=True,
                help="Paste the full URL (e.g. https://www.takara-cards.me/joueur/<id>/stats) or raw UUID"
            ),
        },
        key="player_editor"
    )

    if st.button("💾 Save Changes", type="primary"):
        new_players = {}
        for row in edited_data:
            name = (row.get("Name") or "").strip()
            raw_id = (row.get("Profile URL or ID") or "").strip()
            if name and raw_id:
                clean_id = extract_player_id(raw_id)
                new_players[name] = clean_id

        save_players(new_players)
        # Refresh data for new roster
        new_data, new_time = refresh_live_stats(new_players)
        st.session_state.player_data = new_data
        st.session_state.last_updated = new_time
        st.success("Player roster updated successfully!")
        st.rerun()
