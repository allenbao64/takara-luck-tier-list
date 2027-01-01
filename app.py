import streamlit as st
import datetime
from zoneinfo import ZoneInfo
import html as html_lib
import json
import os
import re
import threading
import time
import urllib.parse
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
            max-width: 1320px;
            margin: 0 auto;
            padding-top: 3.75rem;
            padding-bottom: 3rem;
        }
        .hero-title {
            font-size: 2.2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            background: linear-gradient(90deg, #fbbf24 0%, #f472b6 50%, #60a5fa 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.15rem;
        }
        .hero-sub {
            color: #9ca3af;
            font-size: 0.95rem;
            margin-bottom: 1rem;
        }
        .updated-pill {
            display: inline-flex;
            align-items: center;
            height: 38px;
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 999px;
            padding: 0 0.9rem;
            font-size: 0.84rem;
            color: #d1d5db;
            margin: 0;
        }
        div[data-testid="stMarkdownContainer"]:has(.updated-pill),
        div[data-testid="stMarkdownContainer"]:has(.hero-title) {
            margin-bottom: 0 !important;
        }
        .takara-card {
            background: rgba(24, 24, 27, 0.72);
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 12px;
            padding: 0.7rem 0.85rem;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
            margin-bottom: 0.6rem;
        }
        .card-header {
            font-size: 0.95rem;
            font-weight: 700;
            color: #f9fafb;
            margin-bottom: 0.15rem;
        }
        .card-median {
            font-size: 0.72rem;
            color: #9ca3af;
            margin-bottom: 0.55rem;
            padding-bottom: 0.45rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        }
        .tier-block {
            margin-bottom: 0.55rem;
        }
        .tier-block:last-child {
            margin-bottom: 0;
        }
        .tier-badge {
            display: inline-block;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            padding: 0.14rem 0.45rem;
            border-radius: 5px;
            margin-bottom: 0.2rem;
        }
        .tier-wtf  { background: rgba(251, 191, 36, 0.16); color: #fcd34d; border: 1px solid rgba(251, 191, 36, 0.35); }
        .tier-god  { background: rgba(167, 139, 250, 0.16); color: #c4b5fd; border: 1px solid rgba(167, 139, 250, 0.35); }
        .tier-good { background: rgba(52, 211, 153, 0.15); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, 0.32); }
        .tier-mid  { background: rgba(56, 189, 248, 0.15); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.32); }
        .tier-bad  { background: rgba(251, 146, 60, 0.15); color: #fdba74; border: 1px solid rgba(251, 146, 60, 0.32); }
        .tier-ass  { background: rgba(244, 63, 94, 0.15); color: #fda4af; border: 1px solid rgba(244, 63, 94, 0.32); }
        .player-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.13rem 0.28rem;
            border-radius: 5px;
            font-size: 0.78rem;
            line-height: 1.25;
        }
        .player-row:hover {
            background: rgba(255, 255, 255, 0.04);
        }
        .player-name {
            color: #f3f4f6;
            font-weight: 500;
        }
        .player-val {
            color: #e5e7eb;
            font-variant-numeric: tabular-nums;
            font-weight: 600;
        }
        .player-sub {
            color: #9ca3af;
            font-size: 0.7rem;
            font-weight: 400;
            margin-left: 0.2rem;
        }
        .rank-num {
            color: #9ca3af;
            font-size: 0.72rem;
            font-weight: 600;
            min-width: 1.45rem;
            display: inline-block;
        }
        .empty-tier {
            color: #52525b;
            font-size: 0.72rem;
            font-style: italic;
            padding-left: 0.28rem;
        }
        .players-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
            gap: 0.65rem;
        }
        .player-link-card {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(24, 24, 27, 0.72);
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 10px;
            padding: 0.65rem 0.9rem;
            text-decoration: none !important;
            color: #f3f4f6 !important;
            font-weight: 600;
            font-size: 0.9rem;
            transition: border-color 0.15s ease, background 0.15s ease;
        }
        .player-link-card:hover {
            border-color: rgba(96, 165, 250, 0.55);
            background: rgba(39, 39, 42, 0.85);
        }
        .player-link-arrow {
            color: #60a5fa;
            font-size: 0.85rem;
            font-weight: 500;
        }
        .player-link-left {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }
        .badge-pill {
            display: inline-block;
            width: fit-content;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.12rem 0.45rem;
            border-radius: 999px;
        }
        .badge-bronze   { background: rgba(205, 127, 50, 0.18); color: #e5a973; border: 1px solid rgba(205, 127, 50, 0.35); }
        .badge-silver   { background: rgba(203, 213, 225, 0.15); color: #e2e8f0; border: 1px solid rgba(203, 213, 225, 0.35); }
        .badge-gold     { background: rgba(251, 191, 36, 0.16); color: #fcd34d; border: 1px solid rgba(251, 191, 36, 0.35); }
        .badge-emerald  { background: rgba(52, 211, 153, 0.15); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, 0.35); }
        .badge-platinum { background: rgba(125, 211, 252, 0.15); color: #bae6fd; border: 1px solid rgba(125, 211, 252, 0.35); }
        .badge-sapphire { background: rgba(59, 130, 246, 0.16); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.35); }
        .badge-ruby     { background: rgba(244, 63, 94, 0.16); color: #fda4af; border: 1px solid rgba(244, 63, 94, 0.35); }
        .badge-diamond  { background: rgba(192, 132, 252, 0.16); color: #e9d5ff; border: 1px solid rgba(192, 132, 252, 0.35); }
        .search-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
            gap: 0.7rem;
            margin-top: 0.5rem;
        }
        .search-card {
            background: rgba(24, 24, 27, 0.72);
            border: 1px solid rgba(255, 255, 255, 0.09);
            border-radius: 12px;
            padding: 0.75rem 0.85rem;
        }
        .search-card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 0.45rem;
            margin-bottom: 0.45rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        }
        .search-player-name {
            font-weight: 700;
            font-size: 0.95rem;
            color: #f9fafb;
        }
        .search-dex-link {
            font-size: 0.76rem;
            color: #60a5fa !important;
            text-decoration: none !important;
            font-weight: 500;
        }
        .search-dex-link:hover {
            text-decoration: underline !important;
        }
        .search-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
            padding: 0.25rem 0;
            font-size: 0.8rem;
        }
        .search-item-title {
            color: #f3f4f6;
            font-weight: 500;
        }
        .search-item-series {
            color: #9ca3af;
            font-size: 0.72rem;
        }
        .search-item-meta {
            text-align: right;
            white-space: nowrap;
            font-size: 0.75rem;
            color: #d1d5db;
            font-variant-numeric: tabular-nums;
        }
        .status-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.25rem;
            margin-top: 0.2rem;
        }
        .status-pill {
            display: inline-block;
            font-size: 0.67rem;
            font-weight: 600;
            padding: 0.08rem 0.38rem;
            border-radius: 999px;
        }
        .status-trade    { background: rgba(52, 211, 153, 0.16); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, 0.35); }
        .status-unlocked { background: rgba(56, 189, 248, 0.16); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.35); }
        .status-locked   { background: rgba(161, 161, 170, 0.14); color: #a1a1aa; border: 1px solid rgba(161, 161, 170, 0.28); }
        .status-alt      { background: rgba(167, 139, 250, 0.18); color: #ddd6fe; border: 1px solid rgba(167, 139, 250, 0.42); }
        .badge-default  { background: rgba(161, 161, 170, 0.15); color: #d4d4d8; border: 1px solid rgba(161, 161, 170, 0.3); }
        .spotlight-card {
            border-radius: 12px;
            padding: 0.75rem 1rem;
            margin-bottom: 0.85rem;
        }
        .spotlight-lucky {
            background: linear-gradient(135deg, rgba(251, 191, 36, 0.12), rgba(52, 211, 153, 0.08));
            border: 1px solid rgba(251, 191, 36, 0.35);
        }
        .spotlight-unlucky {
            background: linear-gradient(135deg, rgba(244, 63, 94, 0.12), rgba(167, 139, 250, 0.08));
            border: 1px solid rgba(244, 63, 94, 0.35);
        }
        .spotlight-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.25rem;
        }
        .spotlight-label {
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .spotlight-lucky .spotlight-label { color: #fcd34d; }
        .spotlight-unlucky .spotlight-label { color: #fda4af; }
        .spotlight-score {
            font-size: 0.74rem;
            font-weight: 600;
            color: #d1d5db;
            background: rgba(255, 255, 255, 0.07);
            padding: 0.12rem 0.45rem;
            border-radius: 999px;
        }
        .spotlight-name {
            font-size: 1.15rem;
            font-weight: 800;
            color: #f9fafb;
            margin-bottom: 0.25rem;
        }
        .spotlight-desc {
            font-size: 0.75rem;
            font-weight: 600;
            color: #e5e7eb;
            line-height: 1.35;
        }
        .spotlight-runners {
            display: flex;
            flex-wrap: wrap;
            gap: 0.85rem;
            margin-top: 0.5rem;
            padding-top: 0.45rem;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
            font-size: 0.76rem;
            color: #d1d5db;
        }
        .spotlight-runner b {
            color: #f9fafb;
        }
        .spotlight-runner span {
            color: #9ca3af;
            font-variant-numeric: tabular-nums;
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
PCT_TIER_SPECS = {
    # (median_key, default_median, step, mid_below_offset, header_name, pct_key, boosters_key)
    "crown": ("crown_median_pct", 0.10, 0.03, 0.01, "CROWN LUCK TIER LIST", "crown_pct", "crown_boosters"),
    "3star": ("star3_median_pct", 0.47, 0.05, 0.02, "3-STAR LUCK TIER LIST", "star3_pct", "star3_boosters"),
    "2star": ("star2_median_pct", 1.00, 0.10, 0.05, "2-STAR LUCK TIER LIST", "star2_pct", None),
}


def build_pct_tiers(tier_type: str, data: List[Dict]) -> List[Tuple[str, float, float]]:
    med_key, default_med, step, offset, _, _, _ = PCT_TIER_SPECS[tier_type]
    med = float(get_median_value(data, med_key, default_med))
    mid_low = max(0.0, round(med - offset, 2))
    good_low = round(mid_low + step, 2)
    god_low = round(mid_low + 2 * step, 2)
    wtf_low = round(mid_low + 3 * step, 2)
    bad_low = max(0.0, round(mid_low - step, 2))
    return [
        (f"WTF LUCK ({wtf_low:.2f}%+)", wtf_low, float("inf")),
        (f"GOD LUCK ({god_low:.2f}%-{round(wtf_low - 0.01, 2):.2f}%)", god_low, wtf_low),
        (f"GOOD LUCK ({good_low:.2f}%-{round(god_low - 0.01, 2):.2f}%)", good_low, god_low),
        (f"MID LUCK ({mid_low:.2f}%-{round(good_low - 0.01, 2):.2f}%)", mid_low, good_low),
        (f"BAD LUCK ({bad_low:.2f}%-{round(mid_low - 0.01, 2):.2f}%)", bad_low, mid_low),
        (f"ASS LUCK (0.00%-{round(bad_low - 0.01, 2):.2f}%)", 0.00, bad_low),
    ]


def build_alt_tiers(data: List[Dict]) -> List[Tuple[str, int, float]]:
    med = int(round(get_median_value(data, "alt_boosters_median", 191)))
    step = 30
    mid_low = max(1, med - 15)
    good_low = max(1, mid_low - step)
    god_low = max(1, mid_low - 2 * step)
    wtf_max = max(0, god_low - 1)
    bad_low = mid_low + step
    ass_low = mid_low + 2 * step
    return [
        (f"WTF LUCK (≤{wtf_max} boosters)", 0, god_low),
        (f"GOD LUCK ({god_low}-{good_low - 1} boosters)", god_low, good_low),
        (f"GOOD LUCK ({good_low}-{mid_low - 1} boosters)", good_low, mid_low),
        (f"MID LUCK ({mid_low}-{bad_low - 1} boosters)", mid_low, bad_low),
        (f"BAD LUCK ({bad_low}-{ass_low - 1} boosters)", bad_low, ass_low),
        (f"ASS LUCK ({ass_low}+ boosters)", ass_low, float("inf")),
    ]


def load_players() -> Dict[str, str]:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


RUNTIME_CACHE_DIR = os.path.join("/tmp", "takara_cache")


def _load_json_cache(repo_path: str, filename: str) -> Tuple[List[Dict], str]:
    runtime_path = os.path.join(RUNTIME_CACHE_DIR, filename)
    candidates = []
    for p in (runtime_path, repo_path):
        if os.path.exists(p):
            try:
                candidates.append((os.path.getmtime(p), p))
            except Exception:
                pass
    for _, path in sorted(candidates, reverse=True):
        try:
            with open(path, "r", encoding="utf-8") as f:
                obj = json.load(f)
                return obj.get("data", []), obj.get("updated_time", "Unknown")
        except Exception:
            pass
    return [], "Never (Click Refresh)"


def _save_json_cache(filename: str, data: List[Dict], updated_time: str) -> None:
    try:
        os.makedirs(RUNTIME_CACHE_DIR, exist_ok=True)
        runtime_path = os.path.join(RUNTIME_CACHE_DIR, filename)
        with open(runtime_path, "w", encoding="utf-8") as f:
            json.dump({"updated_time": updated_time, "data": data}, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def load_cached_stats() -> Tuple[List[Dict], str]:
    """Loads previously saved stats so the page loads instantly with zero wait."""
    return _load_json_cache(CACHE_FILE, "cached_stats.json")


def save_cached_stats(data: List[Dict], updated_time: str) -> None:
    _save_json_cache("cached_stats.json", data, updated_time)


WISHLIST_CACHE_FILE = os.path.join(os.path.dirname(__file__), "cached_wishlists.json")


def load_cached_wishlists() -> Tuple[List[Dict], str]:
    return _load_json_cache(WISHLIST_CACHE_FILE, "cached_wishlists.json")


def save_cached_wishlists(data: List[Dict], updated_time: str) -> None:
    _save_json_cache("cached_wishlists.json", data, updated_time)


SERIES_CACHE_FILE = os.path.join(os.path.dirname(__file__), "cached_series.json")


def load_cached_series() -> Tuple[List[Dict], str]:
    return _load_json_cache(SERIES_CACHE_FILE, "cached_series.json")


def save_cached_series(data: List[Dict], updated_time: str) -> None:
    _save_json_cache("cached_series.json", data, updated_time)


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
    """Extracts (boosters_per_card, median_boosters) from 'Une X tous les N boosters - (joueur médian|médiane) M'."""
    pattern = (
        rf"{label_pattern}(?:(?!tous les).)*?tous les.*?"
        r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>\s*boosters.*?"
        r"(?:joueur\s+)?médian(?:e)?\s*([\d\s\u00a0\u202f]+)"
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
            ),
            "Accept-Language": "fr-FR,fr;q=0.9",
        },
    )

    html = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="replace")
            break
        except Exception:
            if attempt < 2:
                time.sleep(0.5 * (attempt + 1))
    if html is None:
        return {"name": name, "crown_pct": None, "star3_pct": None, "alt_boosters": None}

    m_table = re.search(
        r"<thead><tr><th>Rareté</th><th>Tirées</th><th>Part</th><th>Médiane</th></tr></thead><tbody>",
        html,
    )
    # Use from table start onward so React Suspense streaming chunks (e.g. ★★) are included
    table_area = html[m_table.start():] if m_table else html
    tbody_end = html.find("</tbody>", m_table.end()) if m_table else -1
    after_table = html[tbody_end:] if tbody_end != -1 else html

    c_pct, c_count, c_med = parse_rarity_row(table_area, "Couronne")
    s3_pct, s3_count, s3_med = parse_rarity_row(table_area, "★★★")
    s2_pct, s2_count, s2_med = parse_rarity_row(table_area, "★★")

    c_boosters, c_boosters_med = parse_boosters_per_card(after_table, r"<span class=\"sr-only\">Couronne</span>")
    s_boosters, s_boosters_med = parse_boosters_per_card(after_table, r"<span class=\"sr-only\">★★★</span>")
    a_boosters, a_boosters_med = parse_boosters_per_card(after_table, r"<b[^>]*>(?:alt|carte alternative)</b>")

    m_boosters = re.search(r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>(?:\s|<!--\s*-->)*boosters ouverts", html)
    boosters_opened = int(re.sub(r"\s+", "", m_boosters.group(1))) if m_boosters else None

    m_cards = re.search(r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>(?:\s|<!--\s*-->)*cartes?\b", html)
    cards_count = int(re.sub(r"\s+", "", m_cards.group(1))) if m_cards else None

    m_dex = re.search(r"<b[^>]*>([\d,\.\s\u00a0\u202f]+)%</b>(?:\s|<!--\s*-->)*du Takaradex", html)
    takaradex_pct = float(re.sub(r"\s+", "", m_dex.group(1)).replace(",", ".")) if m_dex else None

    m_awakening3 = re.search(
        r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>(?:\s|<!--\s*-->)*cartes?\s+en(?:\s|<!--\s*-->)*<b[^>]*>Éveil III</b>",
        html,
    )
    awakening3_cards = int(re.sub(r"\s+", "", m_awakening3.group(1))) if m_awakening3 else 0

    m_series = re.search(r"<b[^>]*>([\d\s\u00a0\u202f]+)</b>(?:\s|<!--\s*-->)*licences? complètes?", html)
    series_completed = int(re.sub(r"\s+", "", m_series.group(1))) if m_series else 0

    m_sol = re.search(r"<dt[^>]*>Record Solitaire</dt><dd[^>]*>([^<]+)</dd>", html)
    solitaire_record = m_sol.group(1).strip() if m_sol else "-"

    m_mem = re.search(r"<dt[^>]*>Record Memory</dt><dd[^>]*>([^<]+)</dd>", html)
    memory_record = m_mem.group(1).strip() if m_mem else "-"

    m_badge = re.search(r"Badge\s+([^<\"\\]+)", html)
    badge = m_badge.group(1).strip() if m_badge else None

    french_months = {
        "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4,
        "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
        "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
    }
    member_since = None
    m_membre = re.search(r"Membre depuis le (\d{1,2})(?:er)?\s+([a-zA-Zéû]+)\s+(\d{4})", html)
    if m_membre:
        mo = french_months.get(m_membre.group(2).lower())
        if mo:
            member_since = f"{int(m_membre.group(3)):04d}-{mo:02d}-{int(m_membre.group(1)):02d}"

    def parse_dt_int(label: str) -> Optional[int]:
        m = re.search(rf"<dt[^>]*>{re.escape(label)}</dt><dd[^>]*>(.*?)</dd>", html, re.DOTALL)
        if not m:
            return None
        txt = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        digits = re.sub(r"[^\d]", "", txt)
        return int(digits) if digits else 0

    trades = parse_dt_int("Échanges")
    cards_sold = parse_dt_int("Cartes vendues")
    best_sale = parse_dt_int("Meilleure vente")
    auctions_won = parse_dt_int("Enchères gagnées")

    m_days_played = re.search(r">([\d\s\u00a0\u202f]+)\s+jours?\s+de\s+jeu</p>", html)
    days_played = int(re.sub(r"\s+", "", m_days_played.group(1))) if m_days_played else None

    m_xp = re.search(r">([\d,\s\u00a0\u202f]+)\s*XP</div>", html)
    if not m_xp:
        m_xp = re.search(r'"children":"([\d,\s\u00a0\u202f]+)\s*XP"', html.replace('\\"', '"'))
    xp = int(re.sub(r"[^\d]", "", m_xp.group(1))) if m_xp else None

    crown_pity_hits = None
    crown_pity_count = None
    star3_pity_hits = None
    star3_pity_count = None
    clean_html = html.replace('\\"', '"')
    pity_idx = clean_html.find('"pity":{')
    if pity_idx != -1:
        try:
            pity_obj, _ = json.JSONDecoder().raw_decode(clean_html, pity_idx + len('"pity":'))
            c_pity = pity_obj.get("crown") or {}
            r_pity = pity_obj.get("rare") or {}
            if c_pity.get("hits") is not None and c_pity.get("count") is not None:
                crown_pity_hits = int(c_pity["hits"])
                crown_pity_count = int(c_pity["count"])
            if r_pity.get("hits") is not None and r_pity.get("count") is not None:
                star3_pity_hits = int(r_pity["hits"])
                star3_pity_count = int(r_pity["count"])
        except Exception:
            pass

    return {
        "name": name,
        "badge": badge,
        "member_since": member_since,
        "days_played": days_played,
        "crown_pct": c_pct,
        "crown_count": c_count,
        "crown_median_pct": c_med,
        "crown_boosters": c_boosters,
        "crown_boosters_median": c_boosters_med,
        "crown_pity_hits": crown_pity_hits,
        "crown_pity_count": crown_pity_count,
        "star3_pct": s3_pct,
        "star3_count": s3_count,
        "star3_median_pct": s3_med,
        "star3_boosters": s_boosters,
        "star3_boosters_median": s_boosters_med,
        "star3_pity_hits": star3_pity_hits,
        "star3_pity_count": star3_pity_count,
        "star2_pct": s2_pct,
        "star2_count": s2_count,
        "star2_median_pct": s2_med,
        "alt_boosters": a_boosters,
        "alt_boosters_median": a_boosters_med,
        "boosters_opened": boosters_opened,
        "cards_count": cards_count,
        "takaradex_pct": takaradex_pct,
        "awakening3_cards": awakening3_cards,
        "series_completed": series_completed,
        "solitaire_record": solitaire_record,
        "memory_record": memory_record,
        "trades": trades,
        "cards_sold": cards_sold,
        "best_sale": best_sale,
        "auctions_won": auctions_won,
        "xp": xp,
    }


def _fetch_url_with_retries(url: str) -> Optional[str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "fr-FR,fr;q=0.9",
        },
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if attempt < 4:
                retry_after = e.headers.get("Retry-After") if e.headers else None
                wait = float(retry_after) if (retry_after and retry_after.isdigit()) else min(8.0, 1.0 * (2 ** attempt))
                time.sleep(wait)
        except Exception:
            if attempt < 4:
                time.sleep(min(6.0, 1.0 * (attempt + 1)))
    return None


def _decode_next_chunk_list(html: str, key_name: str) -> List[Dict]:
    for m in re.finditer(r"self\.__next_f\.push\(\[1,(\".*?\")\]\)</script>", html, re.DOTALL):
        s = m.group(1)
        if key_name in s:
            try:
                decoded_str = json.loads(s)
                idx = decoded_str.find(f'"{key_name}":[')
                if idx != -1:
                    arr, _ = json.JSONDecoder().raw_decode(decoded_str, idx + len(f'"{key_name}":'))
                    return arr
            except Exception:
                continue
    return []


def fetch_single_player_wishlist(name_and_raw_id: Tuple[str, str]) -> Dict:
    name, raw_id = name_and_raw_id
    pid = extract_player_id(raw_id)
    if not pid or "PASTE_PLAYER_ID" in pid:
        return {"name": name, "pid": pid, "items": [], "ok": False}

    html = _fetch_url_with_retries(f"https://www.takara-cards.me/joueur/{pid}")
    if html is None:
        return {"name": name, "pid": pid, "items": [], "ok": False}

    clean = html.replace('\\"', '"')
    m = re.search(r'"id":"wishlist".*?"node":"\$L([0-9a-zA-Z]+)"', clean)
    if not m:
        return {"name": name, "pid": pid, "items": [], "ok": True}
    chunk_id = m.group(1)
    c_idx = clean.find(f"{chunk_id}:[")
    if c_idx == -1:
        return {"name": name, "pid": pid, "items": [], "ok": True}
    items_idx = clean.find('"items":[', c_idx)
    if items_idx == -1:
        return {"name": name, "pid": pid, "items": [], "ok": True}
    try:
        raw_items, _ = json.JSONDecoder().raw_decode(clean, items_idx + len('"items":'))
    except Exception:
        return {"name": name, "pid": pid, "items": [], "ok": True}

    wl_items = []
    for it in raw_items:
        e = it.get("entry") or {}
        cid = e.get("id")
        cname = e.get("name")
        if cid is None or not cname:
            continue
        rar = e.get("rarity") or e.get("best_rarity") or 0
        rank_letter = e.get("rank_letter") or ""
        is_alt = bool(rank_letter) or (isinstance(cid, int) and cid < 0)
        wl_items.append({
            "name": cname,
            "series": e.get("media_title") or "",
            "rarity": int(rar),
            "rank": e.get("rank"),
            "rank_letter": rank_letter,
            "is_alt": is_alt,
        })
    return {"name": name, "pid": pid, "items": wl_items, "ok": True}


def fetch_single_player_series(name_and_raw_id: Tuple[str, str]) -> Dict:
    name, raw_id = name_and_raw_id
    pid = extract_player_id(raw_id)
    if not pid or "PASTE_PLAYER_ID" in pid:
        return {"name": name, "pid": pid, "completed": [], "missing": [], "missing_total": 0, "ok": False}

    completed = []
    seen_completed = set()
    first_comp_ok = False
    for page in range(1, 11):
        comp_url = f"https://www.takara-cards.me/takaradex?j={pid}&v=licences" + (f"&p={page}" if page > 1 else "")
        html_comp = _fetch_url_with_retries(comp_url)
        if html_comp is None:
            break
        first_comp_ok = True
        rows = _decode_next_chunk_list(html_comp, "rows")
        if rows:
            page_comp_count = 0
            for it in rows:
                title = it.get("media_title")
                owned = int(it.get("owned") or 0)
                total = int(it.get("total") or 0)
                is_comp = (total > 0 and owned >= total) or bool(it.get("completed_at"))
                if is_comp:
                    page_comp_count += 1
                    if title and title not in seen_completed:
                        seen_completed.add(title)
                        completed.append({"title": title, "cards": total or owned})
            if len(rows) < 60 or page_comp_count < 60:
                break
        else:
            legacy = _decode_next_chunk_list(html_comp, "licences")
            for it in legacy:
                title = it.get("media_title")
                if title and title not in seen_completed:
                    seen_completed.add(title)
                    completed.append({"title": title, "cards": int(it.get("cards") or 0)})
            break

    html_miss_p1 = _fetch_url_with_retries(f"https://www.takara-cards.me/takaradex?j={pid}&v=licences&f=missing")
    html_miss_p2 = _fetch_url_with_retries(f"https://www.takara-cards.me/takaradex?j={pid}&v=licences&f=missing&p=2")
    if not first_comp_ok and html_miss_p1 is None:
        return {"name": name, "pid": pid, "completed": [], "missing": [], "missing_total": 0, "ok": False}

    missing = []
    missing_total = 0
    seen_titles = set()
    for html_miss in (html_miss_p1, html_miss_p2):
        if not html_miss:
            continue
        if not missing_total:
            m_tot = re.search(r'"children":\["(\d+)"," ","licences"\]', html_miss.replace('\\"', '"'))
            if m_tot:
                missing_total = int(m_tot.group(1))
        for it in _decode_next_chunk_list(html_miss, "rows"):
            title = it.get("media_title")
            if title and title not in seen_titles:
                seen_titles.add(title)
                owned = int(it.get("owned") or 0)
                total = int(it.get("total") or 0)
                missing.append({"title": title, "owned": owned, "total": total, "missing": max(0, total - owned)})
    missing = missing[:100]
    if not missing_total:
        missing_total = len(missing)

    return {
        "name": name,
        "pid": pid,
        "completed": completed,
        "missing": missing,
        "missing_total": missing_total,
        "ok": True,
    }


def fetch_single_player_last_active(pid: str) -> Optional[str]:
    """Fetches the latest card acquisition timestamp (UTC ISO) from Takaradex."""
    if not pid or "PASTE_PLAYER_ID" in pid:
        return None
    html = _fetch_url_with_retries(f"https://www.takara-cards.me/takaradex?j={pid}")
    if not html:
        return None
    ts = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", html)
    return max(ts) if ts else None


def format_time_ago(iso_str: Optional[str]) -> Tuple[str, str]:
    """Returns (human_label, hex_dot_color) for time since a UTC ISO timestamp."""
    if not iso_str:
        return "Unknown", "#71717a"
    try:
        dt = datetime.datetime.fromisoformat(iso_str).replace(tzinfo=datetime.timezone.utc)
        now = datetime.datetime.now(datetime.timezone.utc)
        secs = max(0, (now - dt).total_seconds())
        if secs < 60:
            return "Just now", "#34d399"
        if secs < 3600:
            return f"{int(secs // 60)}m ago", "#34d399"
        if secs < 86400:
            hrs = secs / 3600
            return (f"{int(hrs)}h ago" if hrs >= 2 else f"{hrs:.1f}h ago"), "#fbbf24"
        days = int(secs // 86400)
        return f"{days}d ago", "#9ca3af"
    except Exception:
        return "Unknown", "#71717a"


def _fetch_all_for_player(name_and_raw_id: Tuple[str, str]) -> Tuple[Dict, Dict, Dict]:
    st_r = fetch_single_player(name_and_raw_id)
    return (
        st_r,
        fetch_single_player_wishlist(name_and_raw_id),
        fetch_single_player_series(name_and_raw_id),
    )


def fetch_all_last_active(players_dict: Dict[str, str]) -> Dict[str, Optional[str]]:
    items = list(players_dict.items())

    def _fetch_one(item: Tuple[str, str]) -> Tuple[str, Optional[str]]:
        name, raw_id = item
        return name, fetch_single_player_last_active(extract_player_id(raw_id))

    with ThreadPoolExecutor(max_workers=4) as executor:
        return dict(executor.map(_fetch_one, items))


def refresh_all_data(
    players_dict: Dict[str, str],
    show_progress: bool = False,
    prev_stats_list: Optional[List[Dict]] = None,
    prev_wl_list: Optional[List[Dict]] = None,
    prev_ser_list: Optional[List[Dict]] = None,
) -> Tuple[List[Dict], List[Dict], List[Dict], str]:
    """Refreshes stats, wishlists, and series for all players with retries and cached fallback."""
    items = list(players_dict.items())
    total = len(items) if items else 1

    prev_stats_list_loaded, prev_time_loaded = load_cached_stats()
    prev_stats = {p["name"]: p for p in (prev_stats_list if prev_stats_list is not None else prev_stats_list_loaded)}
    prev_wl = {p["name"]: p for p in (prev_wl_list if prev_wl_list is not None else load_cached_wishlists()[0])}
    prev_ser = {p["name"]: p for p in (prev_ser_list if prev_ser_list is not None else load_cached_series()[0])}

    stats_res, wl_res, ser_res = [], [], []
    stats_ok_count = 0
    progress_bar = st.progress(0, text="Connecting to Takara Cards...") if show_progress else None

    with ThreadPoolExecutor(max_workers=2) as executor:
        for idx, (st_r, wl_r, sr_r) in enumerate(executor.map(_fetch_all_for_player, items)):
            pname = st_r["name"]
            if (
                st_r.get("crown_pct") is not None
                or st_r.get("star3_pct") is not None
                or st_r.get("alt_boosters") is not None
            ):
                stats_res.append(st_r)
                stats_ok_count += 1
            elif pname in prev_stats:
                stats_res.append(prev_stats[pname])

            if wl_r.get("ok"):
                wl_res.append({"name": wl_r["name"], "pid": wl_r["pid"], "items": wl_r["items"]})
            elif pname in prev_wl:
                wl_res.append(prev_wl[pname])

            if sr_r.get("ok"):
                ser_res.append({
                    "name": sr_r["name"],
                    "pid": sr_r["pid"],
                    "completed": sr_r["completed"],
                    "missing": sr_r["missing"],
                    "missing_total": sr_r["missing_total"],
                })
            elif pname in prev_ser:
                ser_res.append(prev_ser[pname])

            if progress_bar is not None:
                progress_bar.progress((idx + 1) / total, text=f"Refreshing {pname} ({idx + 1}/{total})...")

    if progress_bar is not None:
        progress_bar.empty()

    if stats_ok_count > 0:
        now_toronto = datetime.datetime.now(TORONTO_TZ)
        month_name = now_toronto.strftime("%b").lower()
        updated_str = f"{month_name} {now_toronto.day} {now_toronto.year} at {now_toronto.strftime('%I:%M %p')} ET"
    else:
        updated_str = prev_time_loaded

    save_cached_stats(stats_res, updated_str)
    save_cached_wishlists(wl_res, updated_str)
    save_cached_series(ser_res, updated_str)
    return stats_res, wl_res, ser_res, updated_str


@st.cache_resource
def get_shared_store() -> Dict:
    c_stats, c_time = load_cached_stats()
    c_wl, _ = load_cached_wishlists()
    c_ser, _ = load_cached_series()
    initial_active = {p["name"]: p.get("last_active") for p in c_stats if p.get("last_active")}
    store = {
        "stats": c_stats,
        "wishlists": c_wl,
        "series": c_ser,
        "last_updated": c_time,
        "last_active": initial_active,
        "last_full_ts": 0.0,
        "last_active_ts": 0.0,
        "version": 1,
        "lock": threading.Lock(),
    }

    def _bg_loop() -> None:
        while True:
            try:
                now = time.time()
                p_dict = load_players()
                if now - store["last_full_ts"] >= 1800:
                    if store["lock"].acquire(blocking=False):
                        try:
                            new_st, new_wl, new_sr, new_t = refresh_all_data(
                                p_dict,
                                show_progress=False,
                                prev_stats_list=store["stats"],
                                prev_wl_list=store["wishlists"],
                                prev_ser_list=store["series"],
                            )
                            new_act = fetch_all_last_active(p_dict)
                            store["stats"] = new_st
                            store["wishlists"] = new_wl
                            store["series"] = new_sr
                            store["last_updated"] = new_t
                            for k, v in new_act.items():
                                if v:
                                    store["last_active"][k] = v
                            t_done = time.time()
                            store["last_full_ts"] = t_done
                            store["last_active_ts"] = t_done
                            store["version"] += 1
                        finally:
                            store["lock"].release()
                elif now - store["last_active_ts"] >= 300:
                    if store["lock"].acquire(blocking=False):
                        try:
                            new_act = fetch_all_last_active(p_dict)
                            for k, v in new_act.items():
                                if v:
                                    store["last_active"][k] = v
                            store["last_active_ts"] = time.time()
                            store["version"] += 1
                        finally:
                            store["lock"].release()
            except Exception:
                pass
            time.sleep(30)

    t = threading.Thread(target=_bg_loop, daemon=True)
    t.start()
    return store


def format_pct_tier_list(data: List[Dict], tier_type: str) -> str:
    _, _, _, _, header_name, pct_key, boosters_key = PCT_TIER_SPECS[tier_type]
    tiers = build_pct_tiers(tier_type, data)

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
    alt_tiers = build_alt_tiers(data)
    tier_groups: Dict[str, List[Tuple[str, int]]] = {name: [] for name, _, _ in alt_tiers}
    for p in data:
        boosters = p.get("alt_boosters")
        if boosters is None:
            continue
        assigned = False
        for name, min_val, max_val in alt_tiers:
            if min_val <= boosters < max_val or (max_val == float("inf") and boosters >= min_val):
                tier_groups[name].append((p["name"], boosters))
                assigned = True
                break
        if not assigned:
            tier_groups[alt_tiers[-1][0]].append((p["name"], boosters))

    for name in tier_groups:
        tier_groups[name].sort(key=lambda x: (x[1], x[0]))

    lines = ["ALT LUCK TIER LIST", ""]
    for name, _, _ in alt_tiers:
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


MEMORY_DIFFICULTY_RANK = {
    "légende": (0, "Legend"),
    "maître": (1, "Master"),
    "expert": (2, "Expert"),
    "confirmé": (3, "Confirmed"),
    "initié": (4, "Initiate"),
    "débutant": (5, "Beginner"),
}


def parse_memory_record(record: str) -> Tuple[Tuple[int, int], str, bool]:
    """Returns (sort_key, display_text, has_record) for Memory Record."""
    if not record or record.strip() == "-":
        return (99, 10**9), "No record", False
    parts = [p.strip() for p in record.split(",", 1)]
    time_part = parts[0]
    diff_raw = parts[1].lower() if len(parts) > 1 else ""
    diff_rank, diff_en = MEMORY_DIFFICULTY_RANK.get(diff_raw, (50, parts[1] if len(parts) > 1 else ""))
    secs = parse_solitaire_seconds(time_part)
    display = f"{time_part} · {diff_en}" if diff_en else time_part
    return (diff_rank, secs), display, True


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


TIER_CSS = {
    "WTF": "tier-wtf",
    "GOD": "tier-god",
    "GOOD": "tier-good",
    "MID": "tier-mid",
    "BAD": "tier-bad",
    "ASS": "tier-ass",
}


def get_tier_class(tier_name: str) -> str:
    prefix = tier_name.split()[0]
    return TIER_CSS.get(prefix, "tier-mid")


def render_tier_card(
    title: str,
    subtitle: str,
    grouped_rows: List[Tuple[str, List[Tuple[str, str, Optional[str]]]]],
    copy_text: str,
) -> None:
    blocks_html = []
    for tier_name, items in grouped_rows:
        t_cls = get_tier_class(tier_name)
        if items:
            rows_html = "".join(
                f'<div class="player-row">'
                f'<span class="player-name">{html_lib.escape(name)}</span>'
                f'<span class="player-val">{html_lib.escape(main_val)}'
                f'{f"<span class=player-sub>{html_lib.escape(sub_val if sub_val.startswith(chr(40)) else chr(40) + sub_val + chr(41))}</span>" if sub_val else ""}'
                f'</span></div>'
                for name, main_val, sub_val in items
            )
        else:
            rows_html = '<div class="empty-tier">—</div>'
        blocks_html.append(
            f'<div class="tier-block">'
            f'<div class="tier-badge {t_cls}">{html_lib.escape(tier_name)}</div>'
            f'{rows_html}'
            f'</div>'
        )

    card_html = (
        f'<div class="takara-card">'
        f'<div class="card-header">{html_lib.escape(title)}</div>'
        f'<div class="card-median">{html_lib.escape(subtitle)}</div>'
        f'{"".join(blocks_html)}'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def build_pct_groups(data: List[Dict], tier_type: str) -> List[Tuple[str, List[Tuple[str, str, Optional[str]]]]]:
    _, _, _, _, _, pct_key, boosters_key = PCT_TIER_SPECS[tier_type]
    tiers = build_pct_tiers(tier_type, data)
    groups: Dict[str, List[Tuple[str, float, Optional[int], Optional[str]]]] = {name: [] for name, _, _ in tiers}
    for p in data:
        pct = p.get(pct_key)
        if pct is None:
            continue
        boosters = p.get(boosters_key) if boosters_key else None
        pity_str = None
        if tier_type in ("crown", "3star"):
            pity_prefix = "star3" if tier_type == "3star" else "crown"
            ph = p.get(f"{pity_prefix}_pity_hits")
            pc = p.get(f"{pity_prefix}_pity_count")
            if ph is not None and pc is not None:
                pity_str = f"Pity {ph}/{pc}"
        assigned = False
        for name, min_val, max_val in tiers:
            if min_val <= pct < max_val or (max_val == float("inf") and pct >= min_val):
                groups[name].append((p["name"], pct, boosters, pity_str))
                assigned = True
                break
        if not assigned:
            groups[tiers[-1][0]].append((p["name"], pct, boosters, pity_str))

    result = []
    for name, _, _ in tiers:
        groups[name].sort(key=lambda x: (-x[1], x[2] if x[2] is not None else 999999, x[0]))
        formatted = []
        for pname, pct, b, pity_str in groups[name]:
            parts = []
            if b is not None:
                parts.append(f"(1/{b})")
            if pity_str:
                parts.append(f"({pity_str})")
            sub_val = " ".join(parts) if parts else None
            formatted.append((pname, f"{pct:.2f}%", sub_val))
        result.append((name, formatted))
    return result


def build_alt_groups(data: List[Dict]) -> List[Tuple[str, List[Tuple[str, str, Optional[str]]]]]:
    alt_tiers = build_alt_tiers(data)
    groups: Dict[str, List[Tuple[str, int]]] = {name: [] for name, _, _ in alt_tiers}
    for p in data:
        boosters = p.get("alt_boosters")
        if boosters is None:
            continue
        assigned = False
        for name, min_val, max_val in alt_tiers:
            if min_val <= boosters < max_val or (max_val == float("inf") and boosters >= min_val):
                groups[name].append((p["name"], boosters))
                assigned = True
                break
        if not assigned:
            groups[alt_tiers[-1][0]].append((p["name"], boosters))

    result = []
    for name, _, _ in alt_tiers:
        groups[name].sort(key=lambda x: (x[1], x[0]))
        formatted = [(pname, f"1/{b} boosters", None) for pname, b in groups[name]]
        result.append((name, formatted))
    return result


def render_leaderboard_card(
    title: str,
    subtitle: str,
    rows: List[Tuple[str, str, bool]],
    copy_text: str,
) -> None:
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    rows_html = []
    rank = 1
    for name, val_str, has_rank in rows:
        if has_rank:
            badge = medals.get(rank, f"#{rank}")
            rank += 1
        else:
            badge = "—"
        rows_html.append(
            f'<div class="player-row">'
            f'<span><span class="rank-num">{badge}</span>'
            f'<span class="player-name">{html_lib.escape(name)}</span></span>'
            f'<span class="player-val">{html_lib.escape(val_str)}</span>'
            f'</div>'
        )

    header_style = "" if subtitle else ' style="margin-bottom:0.45rem;padding-bottom:0.4rem;border-bottom:1px solid rgba(255,255,255,0.08);"'
    sub_html = f'<div class="card-median">{html_lib.escape(subtitle)}</div>' if subtitle else ""
    card_html = (
        f'<div class="takara-card">'
        f'<div class="card-header"{header_style}>{html_lib.escape(title)}</div>'
        f'{sub_html}'
        f'{"".join(rows_html)}'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


OVERALL_TIERS = [
    ("INSANE LUCK (1.15x+)", "YOU ARE NOT ALLOWED TO COMPLAIN EVER YOU MUST SHUT UP OR WE'LL BEAT YOU UP IN AN ALLEY", "tier-wtf", 1.15, float("inf")),
    ("GOOD LUCK (1.05x-1.14x)", "YOU CAN COMPLAIN A LITTLE BIT. JUST A BIT. WE'RE WATCHING YOU.", "tier-good", 1.05, 1.15),
    ("MID LUCK (0.95x-1.04x)", "mid", "tier-mid", 0.95, 1.05),
    ("BAD LUCK (0.85x-0.94x)", "POOR BABY IT'S OKAY WE LOVE YOU YOU CAN COMPLAIN OKAY JUST NOT TOO MUCH", "tier-bad", 0.85, 0.95),
    ("DOGSHIT LUCK (<0.85x)", "YOU POOR BABY YOU MAY COMPLAIN AS MUCH AS YOU WANT FOREVER AND EVER WE LOVE YOU", "tier-ass", 0.0, 0.85),
]


def compute_overall_scores(data: List[Dict]) -> List[Tuple[str, float]]:
    """Computes each player's average luck ratio normalized to site-wide medians."""
    c_med = get_median_value(data, "crown_median_pct", 0.10)
    s3_med = get_median_value(data, "star3_median_pct", 0.47)
    s2_med = get_median_value(data, "star2_median_pct", 1.00)
    a_med = get_median_value(data, "alt_boosters_median", 191)

    scores: List[Tuple[float, str]] = []
    for p in data:
        ratios = []
        if p.get("crown_pct") is not None and c_med:
            ratios.append(p["crown_pct"] / c_med)
        if p.get("star3_pct") is not None and s3_med:
            ratios.append(p["star3_pct"] / s3_med)
        if p.get("star2_pct") is not None and s2_med:
            ratios.append(p["star2_pct"] / s2_med)
        if p.get("alt_boosters"):
            ratios.append(a_med / p["alt_boosters"])
        elif (p.get("boosters_opened") or 0) >= a_med:
            ratios.append(0.0)
        if ratios:
            scores.append((sum(ratios) / len(ratios), p["name"]))

    scores.sort(key=lambda x: (-x[0], x[1]))
    return [(name, val) for val, name in scores]


# Main UI
players = load_players()
store = get_shared_store()

data = []
for p in store["stats"]:
    p_copy = dict(p)
    la = store["last_active"].get(p_copy["name"])
    if la:
        p_copy["last_active"] = la
    data.append(p_copy)

st.session_state.player_data = data
st.session_state.wishlist_data = store["wishlists"]
st.session_state.series_data = store["series"]
st.session_state.last_updated = store["last_updated"]
st.session_state.seen_version = store["version"]

if hasattr(st, "fragment"):
    @st.fragment(run_every=60)
    def _auto_sync_watcher() -> None:
        if store["version"] != st.session_state.get("seen_version"):
            st.rerun()

    _auto_sync_watcher()


def _run_manual_refresh() -> None:
    with store["lock"]:
        new_st, new_wl, new_sr, new_t = refresh_all_data(
            players,
            show_progress=True,
            prev_stats_list=store["stats"],
            prev_wl_list=store["wishlists"],
            prev_ser_list=store["series"],
        )
        new_act = fetch_all_last_active(players)
        store["stats"] = new_st
        store["wishlists"] = new_wl
        store["series"] = new_sr
        store["last_updated"] = new_t
        for k, v in new_act.items():
            if v:
                store["last_active"][k] = v
        now_done = time.time()
        store["last_full_ts"] = now_done
        store["last_active_ts"] = now_done
        store["version"] += 1
    st.rerun()


# Header + top-right controls row
h_title, h_updated, h_btn = st.columns([5, 3, 1.4], vertical_alignment="center")
with h_title:
    st.markdown('<div class="hero-title" style="margin-bottom:0;">🎴 Takara Luck Tier List</div>', unsafe_allow_html=True)
with h_updated:
    st.markdown(
        f'<div style="display:flex;justify-content:flex-end;align-items:center;height:38px;">'
        f'<span class="updated-pill">🕒 Last updated: <b style="margin-left:0.25rem;">{html_lib.escape(st.session_state.last_updated)}</b></span>'
        f'</div>',
        unsafe_allow_html=True,
    )
with h_btn:
    if st.button("🔄 Refresh Data", use_container_width=True, type="primary"):
        _run_manual_refresh()

if not data:
    st.info("No stats cached yet. Click below to fetch the initial data.")
    if st.button("Fetch Initial Stats", type="primary"):
        _run_manual_refresh()
    st.stop()

# Eight main tabs
tab_luck, tab_overall, tab_stats, tab_games, tab_search, tab_wishlists, tab_series, tab_players = st.tabs([
    "🎲 Pull Luck",
    "🏆 Overall Luck",
    "📊 Player Stats",
    "🎮 Mini-Games",
    "🔍 Card Search",
    "💝 Wishlists",
    "📚 Completed Series",
    "👥 Players",
])

with tab_luck:
    c1, c2, c3, c4 = st.columns(4, gap="medium")

    with c1:
        c_med_pct = get_median_value(data, "crown_median_pct", 0.10)
        c_med_b = get_median_value(data, "crown_boosters_median", 197)
        render_tier_card(
            "👑 Crown Luck",
            f"Median: {c_med_pct:.2f}% · 1 every {c_med_b} boosters",
            build_pct_groups(data, "crown"),
            format_pct_tier_list(data, "crown"),
        )

    with c2:
        s3_med_pct = get_median_value(data, "star3_median_pct", 0.47)
        s3_med_b = get_median_value(data, "star3_boosters_median", 42)
        render_tier_card(
            "★★★ 3-Star Luck",
            f"Median: {s3_med_pct:.2f}% · 1 every {s3_med_b} boosters",
            build_pct_groups(data, "3star"),
            format_pct_tier_list(data, "3star"),
        )

    with c3:
        s2_med_pct = get_median_value(data, "star2_median_pct", 1.00)
        render_tier_card(
            "★★ 2-Star Luck",
            f"Median: {s2_med_pct:.2f}%",
            build_pct_groups(data, "2star"),
            format_pct_tier_list(data, "2star"),
        )

    with c4:
        a_med_b = get_median_value(data, "alt_boosters_median", 191)
        render_tier_card(
            "✨ Alt Luck",
            f"Median: 1 every {a_med_b} boosters",
            build_alt_groups(data),
            format_alt_tier_list(data),
        )

with tab_overall:
    overall_scores = compute_overall_scores(data)
    tier_buckets: Dict[str, List[Tuple[int, str, float]]] = {t[0]: [] for t in OVERALL_TIERS}
    for rank_idx, (pname, score) in enumerate(overall_scores, 1):
        assigned = False
        for tname, _, _, min_v, max_v in OVERALL_TIERS:
            if min_v <= score < max_v or (max_v == float("inf") and score >= min_v):
                tier_buckets[tname].append((rank_idx, pname, score))
                assigned = True
                break
        if not assigned:
            tier_buckets[OVERALL_TIERS[-1][0]].append((rank_idx, pname, score))

    blocks_html = []
    for tname, tdesc, tcls, _, _ in OVERALL_TIERS:
        items = tier_buckets[tname]
        if items:
            rows_html = "".join(
                f'<div class="player-row">'
                f'<span><span class="rank-num">#{rk}</span>'
                f'<span class="player-name">{html_lib.escape(pname)}</span></span>'
                f'<span class="player-val">{score:.2f}x</span>'
                f'</div>'
                for rk, pname, score in items
            )
        else:
            rows_html = '<div class="empty-tier">—</div>'
        blocks_html.append(
            f'<div class="tier-block" style="margin-bottom:0.9rem;">'
            f'<div class="tier-badge {tcls}">{html_lib.escape(tname)}</div>'
            f'<div style="font-size:0.73rem;color:#9ca3af;font-weight:600;margin:0.1rem 0 0.35rem 0.1rem;">'
            f'{html_lib.escape(tdesc)}'
            f'</div>'
            f'{rows_html}'
            f'</div>'
        )

    _, mid_col, _ = st.columns([1, 2.4, 1])
    with mid_col:
        overall_html = (
            f'<div class="takara-card">'
            f'<div class="card-header">🏆 Overall Luck Tier List</div>'
            f'<div class="card-median">Combined luck across Crown, 3-Star, 2-Star &amp; Alt (1.00x = site median)</div>'
            f'{"".join(blocks_html)}'
            f'</div>'
        )
        st.markdown(overall_html, unsafe_allow_html=True)

with tab_stats:
    s1, s2, s3, s4 = st.columns(4, gap="small")

    with s1:
        b_rows = sorted(
            [(p["name"], p.get("boosters_opened")) for p in data if p.get("boosters_opened") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "📦 Boosters Opened",
            "",
            [(n, f"{v:,}", True) for n, v in b_rows],
            format_numeric_leaderboard(data, "boosters_opened", "BOOSTERS OPENED LEADERBOARD"),
        )

    with s2:
        c_rows = sorted(
            [
                (p["name"], p.get("cards_count"), p.get("takaradex_pct"))
                for p in data
                if p.get("cards_count") is not None
            ],
            key=lambda x: (-x[1], -(x[2] or 0.0), x[0]),
        )
        render_leaderboard_card(
            "🃏 Cards (Takaradex Completion)",
            "",
            [
                (n, f"{c:,} ({d:.1f}%)" if d is not None else f"{c:,}", True)
                for n, c, d in c_rows
            ],
            format_numeric_leaderboard(data, "cards_count", "CARDS LEADERBOARD"),
        )

    with s3:
        ser_rows = sorted(
            [(p["name"], p.get("series_completed")) for p in data if p.get("series_completed") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "📚 Series Completed",
            "",
            [(n, f"{v:,}", True) for n, v in ser_rows],
            format_numeric_leaderboard(data, "series_completed", "SERIES COMPLETED LEADERBOARD"),
        )

    with s4:
        xp_rows = sorted(
            [(p["name"], p.get("xp")) for p in data if p.get("xp") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "⚡ XP",
            "",
            [(n, f"{v:,}", True) for n, v in xp_rows],
            format_numeric_leaderboard(data, "xp", "XP LEADERBOARD"),
        )

    t1, t2, t3, t4 = st.columns(4, gap="small")

    with t1:
        a3_rows = sorted(
            [(p["name"], p.get("awakening3_cards")) for p in data if p.get("awakening3_cards") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "✨ Awakening III Cards",
            "",
            [(n, f"{v:,}", True) for n, v in a3_rows],
            format_numeric_leaderboard(data, "awakening3_cards", "AWAKENING III CARDS LEADERBOARD"),
        )

    with t2:
        tr_rows = sorted(
            [(p["name"], p.get("trades")) for p in data if p.get("trades") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "🤝 Trades",
            "",
            [(n, f"{v:,}", True) for n, v in tr_rows],
            format_numeric_leaderboard(data, "trades", "TRADES LEADERBOARD"),
        )

    with t3:
        cs_rows = sorted(
            [(p["name"], p.get("cards_sold")) for p in data if p.get("cards_sold") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "🏷️ Cards Sold",
            "",
            [(n, f"{v:,}", True) for n, v in cs_rows],
            format_numeric_leaderboard(data, "cards_sold", "CARDS SOLD LEADERBOARD"),
        )

    with t4:
        bs_rows = sorted(
            [(p["name"], p.get("best_sale")) for p in data if p.get("best_sale") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "💰 Best Sale",
            "",
            [(n, f"{v:,} K" if v > 0 else "No sales", v > 0) for n, v in bs_rows],
            format_numeric_leaderboard(data, "best_sale", "BEST SALE LEADERBOARD"),
        )

    u1, u2, u3, u4 = st.columns(4, gap="small")

    with u1:
        aw_rows = sorted(
            [(p["name"], p.get("auctions_won")) for p in data if p.get("auctions_won") is not None],
            key=lambda x: (-x[1], x[0]),
        )
        render_leaderboard_card(
            "🔨 Auctions Won",
            "",
            [(n, f"{v:,}", True) for n, v in aw_rows],
            format_numeric_leaderboard(data, "auctions_won", "AUCTIONS WON LEADERBOARD"),
        )

with tab_games:
    g1, g2 = st.columns(2, gap="medium")

    with g1:
        sol_rows = sorted(
            [
                (
                    p["name"],
                    p.get("solitaire_record") or "-",
                    parse_solitaire_seconds(p.get("solitaire_record") or "-"),
                )
                for p in data
            ],
            key=lambda x: (x[2], x[0]),
        )
        render_leaderboard_card(
            "🃏 Solitaire Record",
            "",
            [(n, rec if secs < 10**9 else "No record", secs < 10**9) for n, rec, secs in sol_rows],
            format_solitaire_leaderboard(data),
        )

    with g2:
        mem_rows = sorted(
            [
                (p["name"], *parse_memory_record(p.get("memory_record") or "-"))
                for p in data
            ],
            key=lambda x: (x[1], x[0]),
        )
        render_leaderboard_card(
            "🧠 Memory Record",
            "",
            [(n, disp, has_rec) for n, _, disp, has_rec in mem_rows],
            "",
        )

RARITY_LABELS = {
    8: "👑 Crown",
    7: "★★★",
    6: "★★",
    5: "★",
    4: "◆◆◆◆",
    3: "◆◆◆",
    2: "◆◆",
    1: "◆",
}


def search_single_player_cards(args: Tuple[str, str, str]) -> Dict:
    name, raw_id, query = args
    pid = extract_player_id(raw_id)
    if not pid or "PASTE_PLAYER_ID" in pid:
        return {"name": name, "pid": pid, "cards": []}

    url = f"https://www.takara-cards.me/takaradex?j={pid}&q={urllib.parse.quote(query)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "fr-FR,fr;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except Exception:
        return {"name": name, "pid": pid, "cards": [], "error": True}

    if "Aucune carte avec ces filtres." in html:
        return {"name": name, "pid": pid, "cards": []}

    clean = html.replace('\\"', '"')
    cg_idx = clean.find('"CardGrid"')
    if cg_idx == -1:
        return {"name": name, "pid": pid, "cards": []}
    items_idx = clean.find('"items":[', cg_idx)
    if items_idx == -1:
        return {"name": name, "pid": pid, "cards": []}
    try:
        items, _ = json.JSONDecoder().raw_decode(clean, items_idx + len('"items":'))
    except Exception:
        return {"name": name, "pid": pid, "cards": []}

    seen = set()
    cards = []
    for it in items:
        e = it.get("entry") or {}
        cid = e.get("id")
        cname = e.get("name")
        if cid is None or not cname:
            continue
        owned_list = e.get("owned") or []
        o0 = owned_list[0] if owned_list else {}
        rar = e.get("rarity") or e.get("best_rarity") or o0.get("rarity") or 0
        key = (cid, rar)
        if key not in seen:
            seen.add(key)
            owned = int(e.get("owned_count") or 0)
            dupes = int(e.get("duplicate_count") or 0)
            locked_cnt = len(o0.get("locked_levels") or [])
            tradable_cnt = len(o0.get("tradable_levels") or [])
            total_cnt = max(owned, len(o0.get("copy_levels") or []))
            unlocked_cnt = max(0, total_cnt - locked_cnt - tradable_cnt)
            rank_num = e.get("rank")
            rank_letter = e.get("rank_letter") or ""
            is_alt = bool(rank_letter) or (isinstance(cid, int) and cid < 0)
            cards.append({
                "name": cname,
                "series": e.get("media_title") or "",
                "rarity": int(rar),
                "rank": rank_num,
                "rank_letter": rank_letter,
                "is_alt": is_alt,
                "owned": owned,
                "dupes": dupes,
                "locked_cnt": locked_cnt,
                "tradable_cnt": tradable_cnt,
                "unlocked_cnt": unlocked_cnt,
            })
    cards.sort(key=lambda c: (-c["rarity"], -int(c["is_alt"]), -c["owned"], c["name"]))
    return {"name": name, "pid": pid, "cards": cards}


with tab_search:
    with st.form("card_search_form"):
        sc1, sc2, sc3 = st.columns([2.2, 2.2, 1], vertical_alignment="bottom")
        with sc1:
            search_query = st.text_input(
                "Character / card name",
                placeholder="Character name (optional, e.g. Yukino)...",
                label_visibility="collapsed",
            )
        with sc2:
            series_query = st.text_input(
                "Series (optional)",
                placeholder="Series name (optional, e.g. Fairy Tail)...",
                label_visibility="collapsed",
            )
        with sc3:
            submitted = st.form_submit_button("🔍 Search Players", type="primary", use_container_width=True)

    exclude_locked = st.toggle("Exclude locked cards", value=True)

    if submitted:
        c_clean = search_query.strip()
        s_input = series_query.strip()
        q_clean = c_clean or s_input
        if not q_clean:
            st.warning("Enter a character name, a series name, or both to search.")
        else:
            items = [(name, raw_id, q_clean) for name, raw_id in players.items()]
            total = len(items) if items else 1
            progress_bar = st.progress(0, text=f"Searching for '{q_clean}'...")
            matches = []
            with ThreadPoolExecutor(max_workers=8) as executor:
                for idx, res in enumerate(executor.map(search_single_player_cards, items)):
                    if res["cards"]:
                        matches.append(res)
                    progress_bar.progress((idx + 1) / total, text=f"Checked {res['name']} ({idx + 1}/{total})...")
            progress_bar.empty()

            matches.sort(key=lambda r: (-max(c["rarity"] for c in r["cards"]), -sum(c["owned"] for c in r["cards"]), r["name"]))
            st.session_state.last_search_query = q_clean
            st.session_state.last_search_char = c_clean
            st.session_state.last_search_matches = matches

    if "last_search_matches" in st.session_state:
        q_shown = st.session_state.last_search_query
        c_shown = st.session_state.get("last_search_char", q_shown)
        s_clean = series_query.strip().lower()
        raw_matches = st.session_state.last_search_matches
        matches = []
        for m in raw_matches:
            filtered_cards = [
                c for c in m["cards"]
                if (not exclude_locked or (c.get("tradable_cnt", 0) > 0 or c.get("unlocked_cnt", 0) > 0))
                and (not s_clean or s_clean in (c.get("series") or "").lower())
            ]
            if filtered_cards:
                matches.append({**m, "cards": filtered_cards})

        if c_shown and s_clean:
            desc_text = f"**{c_shown}** from **{series_query.strip()}**"
        elif s_clean:
            desc_text = f"**{series_query.strip()}**"
        else:
            desc_text = f"**{q_shown}**"

        if not matches:
            if raw_matches and (exclude_locked or s_clean):
                st.info(f"No matching cards for {desc_text} with the current filters.")
            else:
                st.info(f"No players own a card matching {desc_text}.")
        else:
            st.caption(f"Found **{len(matches)}** player(s) with cards matching {desc_text}:")
            active_by_name = {p["name"]: p.get("last_active") for p in data}
            cards_html = []
            for m in matches:
                dex_url = f"https://www.takara-cards.me/takaradex?j={m['pid']}&q={urllib.parse.quote(q_shown)}"
                ago_label, dot_color = format_time_ago(active_by_name.get(m["name"]))
                activity_html = (
                    f'<span style="font-size:0.72rem;font-weight:400;color:#9ca3af;display:inline-flex;align-items:center;gap:0.28rem;margin-left:0.45rem;">'
                    f'<span style="width:7px;height:7px;border-radius:50%;background:{dot_color};display:inline-block;"></span>'
                    f'{html_lib.escape(ago_label)}</span>'
                )
                items_html = []
                for c in m["cards"]:
                    rar_lbl = RARITY_LABELS.get(c["rarity"], f"R{c['rarity']}")
                    dupe_txt = f" · {c['dupes']} dupe{'s' if c['dupes'] != 1 else ''}" if c["dupes"] > 0 else ""
                    card_num = f"#{c['rank']}{c['rank_letter']}" if c.get("rank") is not None else ""
                    series_line = f"{card_num} · {c['series']}" if card_num and c["series"] else (card_num or c["series"])
                    statuses = []
                    if c.get("is_alt"):
                        statuses.append('<span class="status-pill status-alt">✨ Alt Art</span>')
                    t_cnt = c.get("tradable_cnt", 0)
                    u_cnt = c.get("unlocked_cnt", 0)
                    l_cnt = c.get("locked_cnt", 0)
                    multi = c["owned"] > 1
                    if t_cnt > 0:
                        lbl = f"🤝 {t_cnt} for trade" if multi else "🤝 For trade"
                        statuses.append(f'<span class="status-pill status-trade">{lbl}</span>')
                    if u_cnt > 0:
                        lbl = f"🔓 {u_cnt} unlocked" if multi else "🔓 Unlocked"
                        statuses.append(f'<span class="status-pill status-unlocked">{lbl}</span>')
                    if l_cnt > 0:
                        lbl = f"🔒 {l_cnt} locked" if multi else "🔒 Locked"
                        statuses.append(f'<span class="status-pill status-locked">{lbl}</span>')
                    status_html = f'<div class="status-row">{"".join(statuses)}</div>' if statuses else ""
                    items_html.append(
                        f'<div class="search-item">'
                        f'<div><div class="search-item-title">{html_lib.escape(c["name"])}</div>'
                        f'<div class="search-item-series">{html_lib.escape(series_line)}</div>'
                        f'{status_html}</div>'
                        f'<div class="search-item-meta"><div><b>{html_lib.escape(rar_lbl)}</b></div>'
                        f'<div>{c["owned"]} owned{dupe_txt}</div></div>'
                        f'</div>'
                    )
                cards_html.append(
                    f'<div class="search-card">'
                    f'<div class="search-card-header">'
                    f'<span class="search-player-name" style="display:inline-flex;align-items:center;">{html_lib.escape(m["name"])}{activity_html}</span>'
                    f'<a class="search-dex-link" href="{html_lib.escape(dex_url)}" target="_blank" rel="noopener noreferrer">Takaradex ↗</a>'
                    f'</div>'
                    f'{"".join(items_html)}'
                    f'</div>'
                )
            st.markdown(f'<div class="search-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)


with tab_wishlists:
    wl_filter = st.text_input(
        "Filter wishlists",
        placeholder="Filter by player, character, or series...",
        label_visibility="collapsed",
    )

    wl_data = st.session_state.wishlist_data
    if not wl_data:
        st.info("No wishlists cached yet. Click **🔄 Refresh Data** at the top right to load them.")
    else:
        fq = wl_filter.strip().lower()
        filtered_wl = []
        for entry in sorted(wl_data, key=lambda x: x["name"].lower()):
            items_list = entry.get("items") or []
            if fq:
                player_match = fq in entry["name"].lower()
                matched_items = items_list if player_match else [
                    it for it in items_list
                    if fq in it["name"].lower() or fq in (it.get("series") or "").lower()
                ]
            else:
                matched_items = items_list
            if matched_items or (not fq and items_list):
                filtered_wl.append({**entry, "items": matched_items})

        if not filtered_wl:
            st.info(f"No wishlists match **{wl_filter.strip()}**.")
        else:
            cards_html = []
            for entry in filtered_wl:
                prof_url = f"https://www.takara-cards.me/joueur/{entry['pid']}"
                items_html = []
                for it in entry["items"]:
                    rar_lbl = RARITY_LABELS.get(it["rarity"], f"R{it['rarity']}")
                    card_num = f"#{it['rank']}{it.get('rank_letter', '')}" if it.get("rank") is not None else ""
                    series_line = f"{card_num} · {it['series']}" if card_num and it["series"] else (card_num or it["series"])
                    alt_pill = '<span class="status-pill status-alt" style="margin-left:0.3rem;">✨ Alt</span>' if it.get("is_alt") else ""
                    items_html.append(
                        f'<div class="search-item">'
                        f'<div><div class="search-item-title">{html_lib.escape(it["name"])}{alt_pill}</div>'
                        f'<div class="search-item-series">{html_lib.escape(series_line)}</div></div>'
                        f'<div class="search-item-meta"><b>{html_lib.escape(rar_lbl)}</b></div>'
                        f'</div>'
                    )
                cards_html.append(
                    f'<div class="search-card">'
                    f'<div class="search-card-header">'
                    f'<span class="search-player-name">{html_lib.escape(entry["name"])} <span style="color:#9ca3af;font-weight:500;font-size:0.78rem;">({len(entry["items"])})</span></span>'
                    f'<a class="search-dex-link" href="{html_lib.escape(prof_url)}" target="_blank" rel="noopener noreferrer">Profile ↗</a>'
                    f'</div>'
                    f'{"".join(items_html)}'
                    f'</div>'
                )
            st.markdown(f'<div class="search-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)


with tab_series:
    ser_filter = st.text_input(
        "Filter series",
        placeholder="Filter by player or series name...",
        label_visibility="collapsed",
    )

    ser_data = st.session_state.series_data
    if not ser_data:
        st.info("No series cached yet. Click **🔄 Refresh Data** at the top right to load them.")
    else:
        fq = ser_filter.strip().lower()
        sorted_ser = sorted(ser_data, key=lambda x: (-len(x.get("completed") or []), x["name"].lower()))
        shown_count = 0
        for entry in sorted_ser:
            comp_list = entry.get("completed") or []
            miss_list = entry.get("missing") or []
            if fq:
                player_match = fq in entry["name"].lower()
                if not player_match:
                    comp_list = [c for c in comp_list if fq in c["title"].lower()]
                    miss_list = [m for m in miss_list if fq in m["title"].lower()]
                    if not comp_list and not miss_list:
                        continue

            shown_count += 1
            miss_tot = entry.get("missing_total", len(miss_list))
            exp_label = f"{entry['name']} — {len(entry.get('completed') or [])} completed"
            with st.expander(exp_label, expanded=False):
                col_c, col_m = st.columns(2, gap="medium")
                url_c = f"https://www.takara-cards.me/takaradex?j={entry['pid']}&v=licences"
                url_m = f"https://www.takara-cards.me/takaradex?j={entry['pid']}&v=licences&f=missing"

                with col_c:
                    if comp_list:
                        rows_html = "".join(
                            f'<div class="player-row">'
                            f'<span class="player-name">{html_lib.escape(c["title"])}</span>'
                            f'<span class="player-val">{c["cards"]} cards</span>'
                            f'</div>'
                            for c in comp_list
                        )
                    else:
                        rows_html = '<div class="empty-tier">No completed series</div>'
                    st.markdown(
                        f'<div class="takara-card">'
                        f'<div class="search-card-header">'
                        f'<span class="search-player-name">✅ Completed ({len(comp_list)})</span>'
                        f'<a class="search-dex-link" href="{html_lib.escape(url_c)}" target="_blank" rel="noopener noreferrer">View all ↗</a>'
                        f'</div>'
                        f'{rows_html}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                with col_m:
                    if miss_list:
                        rows_html = "".join(
                            f'<div class="player-row">'
                            f'<span class="player-name">{html_lib.escape(m["title"])}</span>'
                            f'<span class="player-val">{m["owned"]}/{m["total"]} <span class="player-sub">({m["missing"]} missing)</span></span>'
                            f'</div>'
                            for m in miss_list
                        )
                    else:
                        rows_html = '<div class="empty-tier">No missing series</div>'
                    st.markdown(
                        f'<div class="takara-card">'
                        f'<div class="search-card-header">'
                        f'<span class="search-player-name">⏳ Missing / In Progress (Top {len(miss_list)} of {miss_tot})</span>'
                        f'<a class="search-dex-link" href="{html_lib.escape(url_m)}" target="_blank" rel="noopener noreferrer">View all ↗</a>'
                        f'</div>'
                        f'{rows_html}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

        if not shown_count:
            st.info(f"No players or series match **{ser_filter.strip()}**.")

BADGE_STYLES = {
    "Bronze": ("🥉", "Bronze", "badge-bronze"),
    "Argent": ("🥈", "Silver", "badge-silver"),
    "Or": ("🥇", "Gold", "badge-gold"),
    "Platine": ("💿", "Platinum", "badge-platinum"),
    "Émeraude": ("💚", "Emerald", "badge-emerald"),
    "Saphir": ("💙", "Sapphire", "badge-sapphire"),
    "Rubis": ("❤️", "Ruby", "badge-ruby"),
    "Diamant": ("💎", "Diamond", "badge-diamond"),
}

BADGE_ORDER = {
    "Diamant": 0,
    "Rubis": 1,
    "Saphir": 2,
    "Émeraude": 3,
    "Platine": 4,
    "Or": 5,
    "Argent": 6,
    "Bronze": 7,
}

with tab_players:
    badge_by_name = {p["name"]: p.get("badge") for p in data}
    active_by_name = {p["name"]: p.get("last_active") for p in data}
    joined_by_name = {p["name"]: p.get("member_since") for p in data}
    days_played_by_name = {p["name"]: p.get("days_played") for p in data}

    p_left, p_right = st.columns([2.5, 1])
    with p_left:
        st.caption("Activity shows time since each player's latest card pull (🟢 < 1h · 🟡 < 24h · ⚪ 24h+)")
    with p_right:
        player_sort = st.selectbox(
            "Sort players by",
            ["Alphabetical", "Last Active", "Badge Type", "First Day", "Days Played"],
            index=0,
            key="players_sort",
            label_visibility="collapsed",
        )

    if player_sort == "Last Active":
        sorted_players = sorted(
            players.items(),
            key=lambda x: (active_by_name.get(x[0]) or "", x[0].lower()),
            reverse=True,
        )
    elif player_sort == "Badge Type":
        sorted_players = sorted(
            players.items(),
            key=lambda x: (BADGE_ORDER.get(badge_by_name.get(x[0]) or "", 99), x[0].lower()),
        )
    elif player_sort == "First Day":
        sorted_players = sorted(
            players.items(),
            key=lambda x: (joined_by_name.get(x[0]) or "9999-99-99", x[0].lower()),
        )
    elif player_sort == "Days Played":
        sorted_players = sorted(
            players.items(),
            key=lambda x: (
                0 if days_played_by_name.get(x[0]) is not None else 1,
                -(days_played_by_name.get(x[0]) or 0),
                x[0].lower(),
            ),
        )
    else:
        sorted_players = sorted(players.items(), key=lambda x: x[0].lower())

    cards_html = []
    for name, raw_id in sorted_players:
        pid = extract_player_id(raw_id)
        if not pid or "PASTE_PLAYER_ID" in pid:
            continue
        profile_url = f"https://www.takara-cards.me/joueur/{pid}"
        raw_badge = badge_by_name.get(name)
        if raw_badge:
            icon, label, cls = BADGE_STYLES.get(raw_badge, ("🏅", raw_badge, "badge-default"))
            badge_html = f'<span class="badge-pill {cls}">{icon} {html_lib.escape(label)}</span>'
        else:
            badge_html = ""
        ago_label, dot_color = format_time_ago(active_by_name.get(name))
        activity_html = (
            f'<span style="font-size:0.72rem;color:#9ca3af;display:inline-flex;align-items:center;gap:0.3rem;">'
            f'<span style="width:7px;height:7px;border-radius:50%;background:{dot_color};display:inline-block;"></span>'
            f'{html_lib.escape(ago_label)}</span>'
        )
        joined_iso = joined_by_name.get(name)
        joined_html = ""
        if joined_iso:
            try:
                j_date = datetime.datetime.strptime(joined_iso, "%Y-%m-%d").date()
                date_label = f"{j_date.strftime('%b')} {j_date.day}, {j_date.year}"
                joined_html += (
                    f'<span style="font-size:0.70rem;color:#6b7280;line-height:1.25;">'
                    f'Member since {html_lib.escape(date_label)}</span>'
                )
            except Exception:
                pass
        days_played = days_played_by_name.get(name)
        if days_played is not None:
            day_word = "day" if days_played == 1 else "days"
            joined_html += (
                f'<span style="font-size:0.70rem;color:#6b7280;line-height:1.25;">'
                f'{days_played} {day_word} played</span>'
            )
        cards_html.append(
            f'<a class="player-link-card" href="{html_lib.escape(profile_url)}" '
            f'target="_blank" rel="noopener noreferrer">'
            f'<span class="player-link-left"><span>{html_lib.escape(name)}</span>'
            f'<span style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;">{badge_html}{activity_html}</span>'
            f'{joined_html}</span>'
            f'<span class="player-link-arrow">Profile ↗</span>'
            f'</a>'
        )
    st.markdown(f'<div class="players-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)
