# -> artist_genres_bucketed.json (saved after each row)
# THIS SCRIPT WILL TAKE ROUGHLY AN HOUR TO RUN FOR OUR DATASET
# Spotify API does not surface the monthly listeners, so we scrape directly from artist page using playwright

# ONE MNAUAL OVERRIDE - FGUKERS was set to FCUKERS, sized by hand to 2109280
import json
import re
import time
import random
import urllib.parse

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

bucketedFile = "output/artist_genres_bucketed.json"
delayMin = 3.5
delayMax = 5.5

def parse_listeners(text):
    m = re.search(r'([\d,]+)\s+monthly listener', text)
    if m: return int(m.group(1).replace(",", "")); return None

def scrape_artist(page, name):
    encoded = urllib.parse.quote(name)
    searchUrl = f"https://open.spotify.com/search/{encoded}/artists"

    try:
        page.goto(searchUrl, wait_until="domcontentloaded", timeout=20000)
        page.wait_for_selector('a[href*="/artist/"]', timeout=10000)
    except PlaywrightTimeout:
        print(f"search timeout: {name}")
        return None

    links = page.query_selector_all('a[href*="/artist/"]')
    artistUrl = None
    for link in links:
        href = link.get_attribute("href")
        if href and re.match(r'^/artist/[A-Za-z0-9]+$', href):
            artistUrl = "https://open.spotify.com" + href
            break

    if not artistUrl:
        print(f"no /artist/ link: {name}")
        return None

    try:
        page.goto(artistUrl, wait_until="domcontentloaded", timeout=20000)
        page.wait_for_selector('span:has-text("monthly listeners")', timeout=10000)
    except PlaywrightTimeout:
        print(f"artist page timeout: {name}")
        return None

    content = page.inner_text("body")
    return parse_listeners(content)


def main():
    with open(bucketedFile, encoding="utf-8") as f:
        artists = json.load(f)

    targets = [a for a, d in artists.items() if d.get("spotify_monthly_listeners") is None]
    print(f"{len(targets)} artists need listeners\n")

    ok = 0
    miss = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
            locale="en-US",
        )
        page = context.new_page()

        print("loading open.spotify.com ...")
        page.goto("https://open.spotify.com", wait_until="domcontentloaded", timeout=20000)
        time.sleep(3)

        for i, artist in enumerate(targets, 1):
            print(f"{i}/{len(targets)} {artist}", end=" -> ", flush=True)
            monthly = scrape_artist(page, artist)

            if monthly is not None:
                artists[artist]["spotify_monthly_listeners"] = monthly
                print(f"{monthly:,}")
                ok += 1
            else:
                print("—")
                miss += 1

            with open(bucketedFile, "w", encoding="utf-8") as f:
                json.dump(artists, f, indent=2, ensure_ascii=False)

            time.sleep(random.uniform(delayMin, delayMax))

        browser.close()

    filled = sum(1 for d in artists.values() if d.get("spotify_monthly_listeners") is not None)
    print(f"\nok {ok}, miss {miss}; {filled}/{len(artists)} have listeners now")


if __name__ == "__main__":
    main()
