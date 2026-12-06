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
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .block-container {
            max-width: 1100px;
            margin: 0 auto;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "players.json")
CACHE_FILE = os.path.join(os.path.dirname(__file__), "cached_stats.json")
TORONTO_TZ = ZoneInfo("America/Toronto")

# Tiers with MID LUCK centered around Takara Cards' real site-wide medians
# and remaining tiers spread out evenly:
# - Crown median: 0.10% -> MID centered at 0.09%-0.11%, step 0.03%
CROWN_TIERS = [
    ("WTF LUCK (0.18%+)", 0.18, float("inf")),
    ("GOD LUCK (0.15%-0.17%)", 0.15, 0.18),
    ("GOOD LUCK (0.12%-0.14%)", 0.12, 0.15),
    ("MID LUCK (0.09%-0.11%)", 0.09, 0.12),
    ("BAD LUCK (0.06%-0.08%)", 0.06, 0.09),
    ("ASS LUCK (0.00%-0.05%)", 0.00, 0.06),
]

# - 3-Star median: 0.47% -> MID centered at 0.45%-0.49%, step 0.05%
THREE_STAR_TIERS = [
    ("WTF LUCK (0.60%+)", 0.60, float("inf")),
    ("GOD LUCK (0.55%-0.59%)", 0.55, 0.60),
    ("GOOD LUCK (0.50%-0.54%)", 0.50, 0.55),
    ("MID LUCK (0.45%-0.49%)", 0.45, 0.50),
    ("BAD LUCK (0.40%-0.44%)", 0.40, 0.45),
    ("ASS LUCK (0.00%-0.39%)", 0.00, 0.40),
]

# - 2-Star median: 1.00% -> MID centered at 0.95%-1.04%, step 0.10%
TWO_STAR_TIERS = [
    ("WTF LUCK (1.25%+)", 1.25, float("inf")),
    ("GOD LUCK (1.15%-1.24%)", 1.15, 1.25),
    ("GOOD LUCK (1.05%-1.14%)", 1.05, 1.15),
    ("MID LUCK (0.95%-1.04%)", 0.95, 1.05),
    ("BAD LUCK (0.85%-0.94%)", 0.85, 0.95),
    ("ASS LUCK (0.00%-0.84%)", 0.00, 0.85),
]

# - Alt median: 191 boosters -> MID centered at 176-205, step 30 boosters (lower = luckier)
ALT_TIERS = [
    ("WTF LUCK (≤115 boosters)", 0, 116),
    ("GOD LUCK (116-145 boosters)", 116, 146),
    ("GOOD LUCK (146-175 boosters)", 146, 176),
    ("MID LUCK (176-205 boosters)", 176, 206),
    ("BAD LUCK (206-235 boosters)", 206, 236),
    ("ASS LUCK (236+ boosters)", 236, float("inf")),
]


def load_players() -> Dict[str, str]:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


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


def parse_rarity_row(search_area: str, label: str) -> Tuple[Optional[float], Optional[int], Optional[float]]:
    """Extracts (percentage, count, median_percentage) for a given rarity label."""
    pattern = (
        rf"<span class=\"sr-only\">{re.escape(label)}</span>.*?"
        r"<td[^>]*>([\d\s\u00a0\u202f]+)</td>.*?"
        r"<td[^>]*>([0-9]+(?:[,\.][0-9]+)?)\s*%</td>.*?"
        r"<td[^>]*>([0-9]+(?:[,\.][0-9]+)?)\s*%</td>"
    )
    m = re.search(pattern, search_area, re.DOTALL)
    if not m:
        return None, None, None
    count = int(re.sub(r"\s+", "", m.group(1)))
    pct = float(m.group(2).replace(",", "."))
    median_pct = float(m.group(3).replace(",", "."))
    return pct, count, median_pct


def parse_boosters_per_card(after_table: str, label_pattern: str) -> Tuple[Optional[int], Optional[int]]:
    """Extracts (boosters_per_card, median_boosters) from 'Une X tous les N boosters - médiane M'."""
    pattern = (
        rf"{label_pattern}.*?tous les.*?"
        r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>\s*boosters.*?"
        r"médiane\s*([\d\s\u00a0\u202f]+)"
    )
    m = re.search(pattern, after_table, re.DOTALL)
    if not m:
        return None, None
    val = int(re.sub(r"\s+", "", m.group(1)))
    med = int(re.sub(r"\s+", "", m.group(2)))
    return val, med


def fetch_single_player(name_and_raw_id: Tuple[str, str]) -> Dict:
    name, raw_id = name_and_raw_id
    pid = extract_player_id(raw_id)
    if not pid or "PASTE_PLAYER_ID" in pid:
        return {"name": name, "crown_pct": None, "star3_pct": None, "alt_boosters": None}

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
        return {"name": name, "crown_pct": None, "star3_pct": None, "alt_boosters": None}

    m_table = re.search(
        r"<thead><tr><th>Rareté</th><th>Tirées</th><th>Part</th><th>Médiane</th></tr></thead><tbody>",
        html,
    )
    # Use from table start onward so React Suspense streaming chunks (e.g. ★★) are included
    table_area = html[m_table.start():] if m_table else html
    after_table = html[m_table.end():] if m_table else html

    c_pct, c_count, c_med = parse_rarity_row(table_area, "Couronne")
    s3_pct, s3_count, s3_med = parse_rarity_row(table_area, "★★★")
    s2_pct, s2_count, s2_med = parse_rarity_row(table_area, "★★")

    c_boosters, c_boosters_med = parse_boosters_per_card(after_table, r"<span class=\"sr-only\">Couronne</span>")
    s_boosters, s_boosters_med = parse_boosters_per_card(after_table, r"<span class=\"sr-only\">★★★</span>")
    a_boosters, a_boosters_med = parse_boosters_per_card(after_table, r"<b[^>]*>alt</b>")

    m_boosters = re.search(r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>(?:\s|<!--\s*-->)*boosters ouverts", html)
    boosters_opened = int(re.sub(r"\s+", "", m_boosters.group(1))) if m_boosters else None

    m_series = re.search(r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>(?:\s|<!--\s*-->)*licences? complètes?", html)
    series_completed = int(re.sub(r"\s+", "", m_series.group(1))) if m_series else 0

    m_sol = re.search(r"<dt[^>]*>Record Solitaire</dt><dd[^>]*>([^<]+)</dd>", html)
    solitaire_record = m_sol.group(1).strip() if m_sol else "-"

    return {
        "name": name,
        "crown_pct": c_pct,
        "crown_count": c_count,
        "crown_median_pct": c_med,
        "crown_boosters": c_boosters,
        "crown_boosters_median": c_boosters_med,
        "star3_pct": s3_pct,
        "star3_count": s3_count,
        "star3_median_pct": s3_med,
        "star3_boosters": s_boosters,
        "star3_boosters_median": s_boosters_med,
        "star2_pct": s2_pct,
        "star2_count": s2_count,
        "star2_median_pct": s2_med,
        "alt_boosters": a_boosters,
        "alt_boosters_median": a_boosters_med,
        "boosters_opened": boosters_opened,
        "series_completed": series_completed,
        "solitaire_record": solitaire_record,
    }


def refresh_live_stats(players_dict: Dict[str, str]) -> Tuple[List[Dict], str]:
    """Fetches stats in parallel with a live progress bar."""
    items = list(players_dict.items())
    total = len(items) if items else 1
    results = []

    progress_bar = st.progress(0, text="Connecting to Takara Cards...")

    with ThreadPoolExecutor(max_workers=5) as executor:
        for idx, res in enumerate(executor.map(fetch_single_player, items)):
            if (
                res.get("crown_pct") is not None
                or res.get("star3_pct") is not None
                or res.get("alt_boosters") is not None
            ):
                results.append(res)
            progress_bar.progress((idx + 1) / total, text=f"Refreshing {res['name']} ({idx + 1}/{total})...")

    progress_bar.empty()
    now_toronto = datetime.datetime.now(TORONTO_TZ)
    month_name = now_toronto.strftime("%b").lower()
    updated_str = f"{month_name} {now_toronto.day} {now_toronto.year} at {now_toronto.strftime('%I:%M %p')} ET"

    save_cached_stats(results, updated_str)
    return results, updated_str


TIER_CONFIG = {
    "crown": (CROWN_TIERS, "crown_pct", "crown_boosters", "CROWN LUCK TIER LIST"),
    "3star": (THREE_STAR_TIERS, "star3_pct", "star3_boosters", "3-STAR LUCK TIER LIST"),
    "2star": (TWO_STAR_TIERS, "star2_pct", None, "2-STAR LUCK TIER LIST"),
}


def format_pct_tier_list(data: List[Dict], tier_type: str) -> str:
    tiers, pct_key, boosters_key, header_name = TIER_CONFIG[tier_type]

    tier_groups: Dict[str, List[Tuple[str, float, Optional[int]]]] = {name: [] for name, _, _ in tiers}
    for p in data:
        pct = p.get(pct_key)
        if pct is None:
            continue
        boosters = p.get(boosters_key) if boosters_key else None
        assigned = False
        for name, min_val, max_val in tiers:
            if min_val <= pct < max_val or (max_val == float("inf") and pct >= min_val):
                tier_groups[name].append((p["name"], pct, boosters))
                assigned = True
                break
        if not assigned:
            tier_groups[tiers[-1][0]].append((p["name"], pct, boosters))

    for name in tier_groups:
        tier_groups[name].sort(key=lambda x: (-x[1], x[2] if x[2] is not None else 999999, x[0]))

    lines = [header_name, ""]
    for name, _, _ in tiers:
        lines.append(name)
        for player_name, pct, boosters in tier_groups[name]:
            if boosters is not None:
                lines.append(f"{player_name} {pct:.2f}% (1/{boosters} boosters)")
            else:
                lines.append(f"{player_name} {pct:.2f}%")
        lines.append("")

    return "\n".join(lines).rstrip()


def format_alt_tier_list(data: List[Dict]) -> str:
    tier_groups: Dict[str, List[Tuple[str, int]]] = {name: [] for name, _, _ in ALT_TIERS}
    for p in data:
        boosters = p.get("alt_boosters")
        if boosters is None:
            continue
        assigned = False
        for name, min_val, max_val in ALT_TIERS:
            if min_val <= boosters < max_val or (max_val == float("inf") and boosters >= min_val):
                tier_groups[name].append((p["name"], boosters))
                assigned = True
                break
        if not assigned:
            tier_groups[ALT_TIERS[-1][0]].append((p["name"], boosters))

    for name in tier_groups:
        tier_groups[name].sort(key=lambda x: (x[1], x[0]))

    lines = ["ALT LUCK TIER LIST", ""]
    for name, _, _ in ALT_TIERS:
        lines.append(name)
        for player_name, boosters in tier_groups[name]:
            lines.append(f"{player_name} 1/{boosters} boosters")
        lines.append("")

    return "\n".join(lines).rstrip()


def get_median_value(data: List[Dict], key: str, default):
    for p in data:
        val = p.get(key)
        if val is not None:
            return val
    return default


def parse_solitaire_seconds(record: str) -> int:
    """Converts '4 min 26 s' or '45 s' into total seconds for sorting (fastest first)."""
    if not record or record.strip() == "-":
        return 10**9
    mins = re.search(r"(\d+)\s*min", record)
    secs = re.search(r"(\d+)\s*s", record)
    if not mins and not secs:
        return 10**9
    return (int(mins.group(1)) * 60 if mins else 0) + (int(secs.group(1)) if secs else 0)


def format_numeric_leaderboard(data: List[Dict], key: str, header_name: str) -> str:
    rows = [
        (p["name"], p.get(key))
        for p in data
        if p.get(key) is not None
    ]
    rows.sort(key=lambda x: (-x[1], x[0]))
    lines = [header_name, ""]
    for i, (name, val) in enumerate(rows, 1):
        lines.append(f"{i}. {name} - {val:,}")
    return "\n".join(lines)


def format_solitaire_leaderboard(data: List[Dict]) -> str:
    rows = [
        (p["name"], p.get("solitaire_record") or "-", parse_solitaire_seconds(p.get("solitaire_record") or "-"))
        for p in data
    ]
    rows.sort(key=lambda x: (x[2], x[0]))
    lines = ["SOLITAIRE RECORD LEADERBOARD", ""]
    rank = 1
    for name, rec, secs in rows:
        if secs < 10**9:
            lines.append(f"{rank}. {name} - {rec}")
            rank += 1
        else:
            lines.append(f"- {name} - No record")
    return "\n".join(lines)


# Main UI
st.title("🎴 Takara Luck Tier List")
st.caption("Live Gacha Pull Luck for the Group Chat (centered around Takara's site-wide medians)")

players = load_players()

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

if not st.session_state.player_data:
    st.info("No stats cached yet. Click below to fetch the initial data.")
    if st.button("Fetch Initial Stats", type="primary"):
        new_data, new_time = refresh_live_stats(players)
        st.session_state.player_data = new_data
        st.session_state.last_updated = new_time
        st.rerun()
    st.stop()

data = st.session_state.player_data

# Main Tier Lists & Leaderboards
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "👑 Crown Luck",
    "★★★ 3-Star Luck",
    "★★ 2-Star Luck",
    "✨ Alt Luck",
    "📦 Boosters Opened",
    "📚 Series Completed",
    "🃏 Solitaire Record",
])

with tab1:
    c_med_pct = get_median_value(data, "crown_median_pct", 0.10)
    c_med_boosters = get_median_value(data, "crown_boosters_median", 197)
    st.caption(f"Site-wide median: **{c_med_pct:.2f}%** · One Couronne every **{c_med_boosters}** boosters")
    st.code(format_pct_tier_list(data, "crown"), language="text")

with tab2:
    s_med_pct = get_median_value(data, "star3_median_pct", 0.47)
    s_med_boosters = get_median_value(data, "star3_boosters_median", 42)
    st.caption(f"Site-wide median: **{s_med_pct:.2f}%** · One ★★★ every **{s_med_boosters}** boosters")
    st.code(format_pct_tier_list(data, "3star"), language="text")

with tab3:
    s2_med_pct = get_median_value(data, "star2_median_pct", 1.00)
    st.caption(f"Site-wide median: **{s2_med_pct:.2f}%**")
    st.code(format_pct_tier_list(data, "2star"), language="text")

with tab4:
    a_med_boosters = get_median_value(data, "alt_boosters_median", 191)
    st.caption(f"Site-wide median: One alt every **{a_med_boosters}** boosters (lower = luckier)")
    st.code(format_alt_tier_list(data), language="text")

with tab5:
    st.code(format_numeric_leaderboard(data, "boosters_opened", "BOOSTERS OPENED LEADERBOARD"), language="text")

with tab6:
    st.code(format_numeric_leaderboard(data, "series_completed", "SERIES COMPLETED LEADERBOARD"), language="text")

with tab7:
    st.code(format_solitaire_leaderboard(data), language="text")
