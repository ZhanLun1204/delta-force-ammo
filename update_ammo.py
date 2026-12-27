import json
import re
import urllib.request
from datetime import datetime

DB_FILE = "ammo_db.json"

WIKI_DOMAIN = "delta-force" + "." + "fandom" + "." + "com"
WIKI_SOURCES = [
    "https://" + WIKI_DOMAIN + "/wiki/Ammunition",
    "https://" + WIKI_DOMAIN + "/wiki/Ammo"
]

def load_current_db():
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"version": "AUTO.INIT", "ammos": []}

def fetch_wiki_ammos():
    found_items = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for url in WIKI_SOURCES:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
                matches = re.findall(
                    r'>\s*((?:\d+\.\d+[x×]\d+mmR?|\.\d+\s*(?:BLK|ACP|AE)|12\s*Gauge)\s+[A-Za-z0-9\-\+/\s]{2,25})\s*<',
                    html
                )
                for m in matches:
                    clean_name = re.sub(r'\s+', ' ', m).strip().replace('x', '×')
                    if 6 <= len(clean_name) <= 35:
                        found_items.append(clean_name)
            if found_items:
                break
        except Exception:
            continue
    return list(dict.fromkeys(found_items))

def detect_caliber_and_tier(name):
    cal_match = re.match(r'^(\d+\.\d+×\d+mmR?|\.\d+\s*(?:BLK|ACP|AE)|12\s*Gauge)', name)
    caliber = cal_match.group(1) if cal_match else "其他口徑"

    upper = name.upper()
    if any(k in upper for k in ["M995", "M62", "BS", "DVC12", "HYBRID", "AP SX", "SS190", "BT", "PS12B"]):
        return caliber, "5級金彈", 4000, 5200
    elif any(k in upper for k in ["M855", "BPZ", "PS", "DBP87", "PLY", "SP5", "AP6.3", "FMJ", "SUBSONIC", "L191"]):
        return caliber, "3級藍彈", 480, 820
    else:
        return caliber, "4級紫彈", 1600, 2450

def main():
    db = load_current_db()
    existing_ammos = db.get("ammos", [])
    existing_names = {item["name"].lower() for item in existing_ammos}

    wiki_names = fetch_wiki_ammos()
    added_count = 0

    for w_name in wiki_names:
        if w_name.lower() not in existing_names:
            caliber, tier, low, high = detect_caliber_and_tier(w_name)
            new_id = f"auto_{len(existing_ammos) + added_count + 1}"
            existing_ammos.append({
                "id": new_id,
                "caliber": caliber,
                "tier": tier,
                "name": w_name,
                "low": low,
                "high": high
            })
            existing_names.add(w_name.lower())
            added_count += 1

    today_str = datetime.utcnow().strftime("%Y.%m.%d")
    db["version"] = f"{today_str}.AUTO"
    db["ammos"] = existing_ammos

    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

    print(f"Sync complete. Added {added_count} new ammo types. Total: {len(existing_ammos)}")

if __name__ == "__main__":
    main()
