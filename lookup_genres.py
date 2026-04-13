# -> output/artist_genres.json

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

inputFile = "output/festivals.json"
outputFile = "output/artist_genres.json"
lastfmApiKey = "LASTFM_API_KEY_HERE"

# Get genre given artist name
def get_genre(name):
    encoded = urllib.parse.quote(name)
    url = (
        f"http://ws.audioscrobbler.com/2.0/"
        f"?method=artist.getTopTags&artist={encoded}"
        f"&api_key={lastfmApiKey}&format=json"
    )
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"  Error: {name}: {e}")
        return None

    if "error" in data:
        return None
    tags = data.get("toptags", {}).get("tag", [])
    if isinstance(tags, dict):
        tags = [tags]
    if not tags:
        return None
    tag = tags[0]
    return tag.get("name") if isinstance(tag, dict) else tag


def main():
    with open(inputFile) as f:
        festivals = json.load(f)

    festivalCount = Counter(a for fest in festivals for a in fest["artists"])
    total = len(festivalCount)
    artists = [a for a, count in festivalCount.items() if count >= 2]
    filtered = total - len(artists)
    print(f"Total unique artists: {total}, filtered out (1 festival): {filtered}, looking up: {len(artists)}")

    genres = {}
    for i, artist in enumerate(artists):
        genre = get_genre(artist)
        genres[artist] = genre
        status = genre if genre else "NOT FOUND"
        print(f"  [{i+1}/{len(artists)}] {artist}: {status}")
        time.sleep(0.25)

    with open(outputFile, "w") as f:
        json.dump(genres, f, indent=2)

    found = sum(1 for v in genres.values() if v)
    print(f"\n{found}/{len(artists)} matched, wrote {len(genres)} rows -> {outputFile}")

if __name__ == "__main__":
    main()