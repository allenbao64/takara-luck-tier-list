import streamlit as st
import datetime
import json
import os
import re
import time
import urllib.request
import urllib.error
from typing import Dict, List, Optional, Tuple

# Page configuration
st.set_page_config(
    page_title="Takara Luck Tier List",
    page_icon="👑",
    layout="centered",
    initial_sidebar_state="collapsed",
)

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "players.json")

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


def extract_player_id(identifier: str) -> str:
    match = re.search(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        identifier,
    )
    return match.group(0) if match else identifier.strip()


def fetch_stats(player_id: str) -> Tuple[Optional[float], Optional[int], Optional[float], Optional[int]]:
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
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None, None, None, None

    idx = html.rfind("Cartes tirées par rareté")
    search_area = html[idx:] if idx != -1 else html

    # Crown stats
    crown_pct, crown_count = None, None
    m_crown = re.search(r"Couronne.*?(\d+)\s*\(([0-9]+[,\.][0-9]+)\s*%\)", search_area, re.DOTALL)
    if m_crown:
        crown_count = int(m_crown.group(1))
        crown_pct = float(m_crown.group(2).replace(",", "."))

    # 3-star stats
    star3_pct, star3_count = None, None
    m_star = re.search(r"★★★.*?(\d+)\s*\(([0-9]+[,\.][0-9]+)\s*%\)", search_area, re.DOTALL)
    if m_star:
        star3_count = int(m_star.group(1))
        star3_pct = float(m_star.group(2).replace(",", "."))

    return crown_pct, crown_count, star3_pct, star3_count


@st.cache_data(ttl=900, show_spinner=False)
def get_all_player_data(players_dict: Dict[str, str]) -> Tuple[List[Dict], str]:
    results = []
    progress_bar = st.progress(0, text="Fetching live stats from Takara Cards...")
    total = len(players_dict)

    for i, (name, raw_id) in enumerate(players_dict.items()):
        pid = extract_player_id(raw_id)
        if pid and "PASTE_PLAYER_ID" not in pid:
            c_pct, c_count, s_pct, s_count = fetch_stats(pid)
            if c_pct is not None or s_pct is not None:
                results.append({
                    "name": name,
                    "crown_pct": c_pct,
                    "crown_count": c_count,
                    "star3_pct": s_pct,
                    "star3_count": s_count,
                })
        progress_bar.progress((i + 1) / total, text=f"Fetched {name} ({i + 1}/{total})")
        time.sleep(0.15)

    progress_bar.empty()
    now = datetime.datetime.now()
    month_name = now.strftime("%b").lower()
    updated_str = f"{month_name} {now.day} {now.year} at {now.strftime('%I:%M %p')}"
    return results, updated_str


def format_tier_list(data: List[Dict], tier_type: str, date_str: str) -> str:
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

    lines = [f"{header_name} (updated: {date_str})", ""]
    for name, _, _ in tiers:
        lines.append(name)
        for player_name, pct in tier_groups[name]:
            lines.append(f"{player_name} {pct:.2f}%")
        lines.append("")

    return "\n".join(lines).rstrip()


# Main UI
st.title("🎴 Takara Luck Tier List")
st.caption("Live Gacha Pull Luck for the Group Chat")

if not os.path.exists(CONFIG_FILE):
    st.error(f"Configuration file `{CONFIG_FILE}` not found.")
    st.stop()

with open(CONFIG_FILE, "r", encoding="utf-8") as f:
    players = json.load(f)

# Controls row
col1, col2 = st.columns([3, 1])
with col2:
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

data, updated_time = get_all_player_data(players)

with col1:
    st.markdown(f"**Last updated:** `{updated_time}`")

tab1, tab2 = st.tabs(["👑 Crown Luck", "★★★ 3-Star Luck"])

with tab1:
    crown_text = format_tier_list(data, "crown", updated_time.split(" at ")[0])
    st.code(crown_text, language="text")

with tab2:
    star3_text = format_tier_list(data, "3star", updated_time.split(" at ")[0])
    st.code(star3_text, language="text")
