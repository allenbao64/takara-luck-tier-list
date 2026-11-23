# Takara Cards Crown Luck Tier List

This automated script fetches live stats from Takara Cards profiles, extracts each player's crown card draw rate from the "Cards drawn by rarity" section, and generates a formatted tier list.

---

## Files

- [generate_tier_list.py](file:///Users/allenbao/Library/CloudStorage/GoogleDrive-allenbao06@gmail.com/My%20Drive/Computer%20Files/Documents%20(Sync)/Code%20Projects/takara%20stuff/generate_tier_list.py) - The main Python script that scrapes stats and formats the tier list.
- [players.json](file:///Users/allenbao/Library/CloudStorage/GoogleDrive-allenbao06@gmail.com/My%20Drive/Computer%20Files/Documents%20(Sync)/Code%20Projects/takara%20stuff/players.json) - Configuration file mapping friend names to their Takara player IDs or profile URLs.

---

## Setup & Adding Friends

Open [players.json](file:///Users/allenbao/Library/CloudStorage/GoogleDrive-allenbao06@gmail.com/My%20Drive/Computer%20Files/Documents%20(Sync)/Code%20Projects/takara%20stuff/players.json) and replace `"PASTE_PLAYER_ID_OR_URL_HERE"` with each friend's player ID or their full profile URL.

You can paste either format:
- Raw UUID: `"a1aded13-304b-4c43-8250-bc5b8bc83c6e"`
- Full URL: `"https://www.takara-cards.me/joueur/a1aded13-304b-4c43-8250-bc5b8bc83c6e/stats"`

The script automatically detects and extracts the UUID from full URLs.

---

## Running the Script

Run in your terminal:

```bash
python3 generate_tier_list.py
```

It will fetch each friend's crown draw percentage, categorize everyone into your tiers, and print the message ready to copy and paste into your group chat.
