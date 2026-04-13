# MFW lineups + metadata via their map AJAX + lineup pages -> output/festivals.json

import os
import re
import json
import time
import cloudscraper
from bs4 import BeautifulSoup

ajaxUrl = "https://www.musicfestivalwizard.com/wp-admin/admin-ajax.php?action=load_map_data"
outputFile = "output/festivals.json"
requestDelay = 2

targetFestivals = [
    "coachella",
    "summerfest",
    "edc las vegas",
    "lollapalooza",
    "austin city limits",
    "louder than life",
    "welcome to rockville",
    "rolling loud cali",
    "outside lands",
    "stagecoach",
    "sonic temple",
    "bonnaroo",
    "ultra music festival miami",
    "aftershock",
    "governors ball",
    "osheaga",
    "bottlerock",
    "tortuga",
    "electric forest",
    "movement detroit",
    "hard summer",
    "when we were young",
    "shaky knees",
    "riot fest",
    "camp flog gnaw",
]

# Lookup tables for region, country, month
STATE_TO_REGION = {
    "WA": "West",      "OR": "West",      "CA": "West",      "NV": "West",
    "ID": "West",      "MT": "West",      "WY": "West",      "CO": "West",
    "UT": "West",      "AZ": "West",      "NM": "West",      "AK": "West",      "HI": "West",
    "ND": "Midwest",   "SD": "Midwest",   "NE": "Midwest",   "KS": "Midwest",
    "MN": "Midwest",   "IA": "Midwest",   "MO": "Midwest",   "WI": "Midwest",
    "IL": "Midwest",   "MI": "Midwest",   "IN": "Midwest",   "OH": "Midwest",
    "TX": "South",     "OK": "South",     "AR": "South",     "LA": "South",
    "KY": "South",     "TN": "South",     "MS": "South",     "AL": "South",
    "FL": "Southeast", "GA": "Southeast", "SC": "Southeast", "NC": "Southeast",
    "VA": "Southeast", "WV": "Southeast",
    "ME": "Northeast", "NH": "Northeast", "VT": "Northeast", "MA": "Northeast",
    "RI": "Northeast", "CT": "Northeast", "NY": "Northeast", "NJ": "Northeast",
    "PA": "Northeast", "MD": "Northeast", "DE": "Northeast", "DC": "Northeast",
}

CA_PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}

MONTH_ABBR = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

NON_GENRE_TAGS = {
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "spring", "summer", "fall", "winter",
}


def derive_country(state):
    if state in CA_PROVINCES:
        return "Canada"
    return "USA"


def derive_region(state, country):
    if country == "Canada":
        return "Canada"
    return STATE_TO_REGION.get(state, "Unknown")


def parse_date_range(date_str):
    # e.g. Apr 11–20, 2025 or Jun 26 – Jul 6, 2025
    date_str = date_str.replace("\u2013", "-").replace("\u2014", "-").strip()
    m = re.match(r"(\w{3})\s+(\d+)\s*[-–]\s*(\d+)", date_str)
    if m:
        month = MONTH_ABBR.get(m.group(1).lower())
        duration = int(m.group(3)) - int(m.group(2)) + 1
        return month, duration
    m = re.match(r"(\w{3})\s+(\d+)\s*[-–]\s*\w{3}\s+(\d+)", date_str)
    if m:
        month = MONTH_ABBR.get(m.group(1).lower())
        return month, None
    return None, None


# Parse festival item returned by AJAX index
def parse_festival_item(item):
    soup = BeautifulSoup(item["info"], "lxml")
    h2 = soup.find("h2")
    if not h2:
        return None
    a = h2.find("a")
    if not a:
        return None

    name = a.get_text(strip=True)
    url = a["href"]

    # Location + date from .search-meta ("Indio, CA\nApr 11–20, 2025")
    city, state, country, region = "", "", "", ""
    month, duration_days = None, None

    meta_div = soup.select_one(".search-meta")
    if meta_div:
        lines = [l.strip() for l in meta_div.get_text("\n").split("\n") if l.strip()]
        if lines:
            loc_parts = lines[0].split(",")
            city = loc_parts[0].strip()
            state = loc_parts[1].strip() if len(loc_parts) > 1 else ""
            country = derive_country(state)
            region = derive_region(state, country)
        if len(lines) > 1:
            month, duration_days = parse_date_range(lines[1])

    # Genre tags (exclude season/month labels)
    genre_tags = [
        a_tag.get_text(strip=True)
        for a_tag in soup.select(".festival-tags .heading-breadcrumb a")
        if a_tag.get_text(strip=True).lower() not in NON_GENRE_TAGS
    ]

    return {
        "name": name,
        "url": url,
        "city": city,
        "state": state,
        "country": country,
        "region": region,
        "lat": item.get("lat", ""),
        "lng": item.get("lng", ""),
        "month": month,
        "duration_days": duration_days,
        "genre_tags": genre_tags,
    }


def match_slug(name):
    name_lower = name.lower()
    return next((slug for slug in targetFestivals if slug in name_lower), None)


# Find idx items for each region
def fetch_festival_index(scraper, region):
    data = {
        "action": "load_map_data",
        "location": region,
        "festivalmonth": "", "festgenre": "", "festtype": "",
        "festorganizer": "", "festcamping": "", "festlength": "",
        "festsize": "", "festage": "",
        "sdate": "2025-01-01",
        "edate": "20251231",
    }
    resp = scraper.post(ajaxUrl, data=data)
    resp.raise_for_status()
    return resp.json()


# Scrape lineup from festival page
def scrape_lineup(scraper, url):
    resp = scraper.get(url)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    lineupBlock = soup.select_one(".lineupblock")
    if not lineupBlock:
        return []

    # Normalize artist name - remove punctuation, etc
    def normalize(name):
        return (
            name.replace("\u2019", "'").replace("\u2018", "'")
            .replace("\u201c", '"').replace("\u201d", '"')
            .replace("\u2013", "-").replace("\u2014", "-")
            .replace("\u00e9", "e").replace("\u00e8", "e")
            .replace("\u00f8", "o").replace("\u00d8", "O")
            .replace("\u00eb", "e").replace("\u00fc", "u")
            .replace("\u00e0", "a").replace("\u00e1", "a")
            .strip()
        )

    artists = []
    for li in lineupBlock.find_all("li"):
        name = normalize(li.get_text(strip=True))
        if not name:
            continue
        # Filter out filler names
        skipPatterns = [
            r"^&\s*more", r"^tba$", r"^tbd$", r"^special\s+guest",
            r"^more\s+to\s+be\s+announced", r"^and\s+more", r"^\.\.\.",
            r"^plus\s+more", r"^many\s+more",
        ]
        if any(re.match(p, name, re.IGNORECASE) for p in skipPatterns):
            continue
        artists.append(name)

    return artists


def main():
    scraper = cloudscraper.create_scraper()

    print("US index ...")
    usItems = fetch_festival_index(scraper, "us-festivals")
    print(f"  {len(usItems)} rows")

    time.sleep(requestDelay)

    print("Canada index ...")
    caItems = fetch_festival_index(scraper, "canada-festivals")
    print(f"  {len(caItems)} rows")

    seenUrls = set()
    targetEntries = []
    # Filter target festivals from index items
    for item in usItems + caItems:
        entry = parse_festival_item(item)
        if not entry:
            continue
        slug = match_slug(entry["name"])
        if slug and entry["url"] not in seenUrls:
            seenUrls.add(entry["url"])
            entry["slug"] = slug
            targetEntries.append(entry)

    print(f"Matched {len(targetEntries)}/{len(targetFestivals)} target festivals:")
    for e in targetEntries:
        print(f"  {e['name']}  [{e['city']}, {e['state']} | month={e['month']} | {e['genre_tags']}]")

    results = []
    # Scrape lineup for each target festival
    for i, entry in enumerate(targetEntries, 1):
        print(f"{i}/{len(targetEntries)} {entry['name']}", end=" ", flush=True)
        try:
            time.sleep(requestDelay)
            artists = scrape_lineup(scraper, entry["url"])
            if artists:
                results.append({
                    "festival": entry["name"],
                    "city": entry["city"],
                    "state": entry["state"],
                    "country": entry["country"],
                    "region": entry["region"],
                    "lat": entry["lat"],
                    "lng": entry["lng"],
                    "month": entry["month"],
                    "duration_days": entry["duration_days"],
                    "genre_tags": entry["genre_tags"],
                    "artists": artists,
                })
                print(f"{len(artists)} artists")
            else:
                print("no lineup found")
        except Exception as e:
            print(f"error: {e}")

    os.makedirs(os.path.dirname(outputFile), exist_ok=True)
    with open(outputFile, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nwrote {len(results)} festivals -> {outputFile}")
    for r in results:
        print(f"  {r['festival']}: {len(r['artists'])} artists")


if __name__ == "__main__":
    main()
