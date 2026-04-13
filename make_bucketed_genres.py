# -> output/artist_genres_bucketed.json

import json
from collections import Counter

# Manual mapping of raw Last.fm tags to general buckets
genreMap = {
    # Metal
    "metal": "Metal",
    "metalcore": "Metal",
    "deathcore": "Metal",
    "death metal": "Metal",
    "melodic death metal": "Metal",
    "Melodic Death Metal": "Metal",
    "thrash metal": "Metal",
    "crossover thrash": "Metal",
    "heavy metal": "Metal",
    "Nu Metal": "Metal",
    "black metal": "Metal",
    "doom metal": "Metal",
    "sludge metal": "Metal",
    "Sludge": "Metal",
    "groove metal": "Metal",
    "speed metal": "Metal",
    "folk metal": "Metal",
    "Power metal": "Metal",
    "symphonic metal": "Metal",
    "gothic metal": "Metal",
    "progressive metal": "Metal",
    "alternative metal": "Metal",
    "industrial metal": "Metal",
    "djent": "Metal",
    "Progressive Metalcore": "Metal",
    "Slamming Brutal Death Metal": "Metal",
    "industrial": "Metal",
    "Horrorcore": "Metal",

    # Hardcore / Punk
    "hardcore": "Hardcore / Punk",
    "hardcore punk": "Hardcore / Punk",
    "post-hardcore": "Hardcore / Punk",
    "post-punk": "Hardcore / Punk",
    "punk": "Hardcore / Punk",
    "punk rock": "Hardcore / Punk",
    "pop punk": "Hardcore / Punk",
    "emo": "Hardcore / Punk",
    "screamo": "Hardcore / Punk",
    "mathcore": "Hardcore / Punk",
    "grindcore": "Hardcore / Punk",
    "powerviolence": "Hardcore / Punk",
    "rapcore": "Hardcore / Punk",
    "ska": "Hardcore / Punk",
    "ska punk": "Hardcore / Punk",
    "riot grrrl": "Hardcore / Punk",
    "crossover": "Hardcore / Punk",
    "Garage Punk": "Hardcore / Punk",

    # Electronic
    "electronic": "Electronic",
    "electronica": "Electronic",
    "House": "Electronic",
    "deep house": "Electronic",
    "tech house": "Electronic",
    "electro house": "Electronic",
    "progressive house": "Electronic",
    "Melodic House": "Electronic",
    "techno": "Electronic",
    "minimal techno": "Electronic",
    "hard techno": "Electronic",
    "minimal": "Electronic",
    "dubstep": "Electronic",
    "melodic dubstep": "Electronic",
    "Brostep": "Electronic",
    "drum and bass": "Electronic",
    "Drum and bass": "Electronic",
    "trance": "Electronic",
    "psytrance": "Electronic",
    "hardstyle": "Electronic",
    "trap": "Electronic",
    "future bass": "Electronic",
    "bass music": "Electronic",
    "Grime": "Electronic",
    "uk garage": "Electronic",
    "UK Garage": "Electronic",
    "ghettotech": "Electronic",
    "jump up": "Electronic",
    "hands up": "Electronic",
    "idm": "Electronic",
    "ambient": "Electronic",
    "synthwave": "Electronic",
    "Electroclash": "Electronic",
    "Disco": "Electronic",
    "dance": "Electronic",
    "edm": "Electronic",
    "chillout": "Electronic",
    "cloud rap": "Electronic",

    # Hip-Hop / R&B
    "Hip-Hop": "Hip-Hop / R&B",
    "hip hop": "Hip-Hop / R&B",
    "rap": "Hip-Hop / R&B",
    "Gangsta Rap": "Hip-Hop / R&B",
    "emo rap": "Hip-Hop / R&B",
    "jazz rap": "Hip-Hop / R&B",
    "plugg": "Hip-Hop / R&B",
    "Reggaeton": "Hip-Hop / R&B",
    "rnb": "Hip-Hop / R&B",
    "soul": "Hip-Hop / R&B",
    "neo-soul": "Hip-Hop / R&B",
    "alternative rnb": "Hip-Hop / R&B",
    "gospel": "Hip-Hop / R&B",

    # Rock
    "rock": "Rock",
    "alternative rock": "Rock",
    "indie rock": "Rock",
    "alternative": "Rock",
    "hard rock": "Rock",
    "classic rock": "Rock",
    "garage rock": "Rock",
    "Garage Rock": "Rock",
    "stoner rock": "Rock",
    "noise rock": "Rock",
    "math rock": "Rock",
    "psychedelic rock": "Rock",
    "progressive rock": "Rock",
    "southern rock": "Rock",
    "Southern Rock": "Rock",
    "space rock": "Rock",
    "blues rock": "Rock",
    "blues": "Rock",
    "grunge": "Rock",
    "Grunge": "Rock",
    "jam band": "Rock",

    # Indie / Pop
    "indie": "Indie / Pop",
    "indie pop": "Indie / Pop",
    "pop": "Indie / Pop",
    "dream pop": "Indie / Pop",
    "bedroom pop": "Indie / Pop",
    "art pop": "Indie / Pop",
    "psychedelic pop": "Indie / Pop",
    "chamber pop": "Indie / Pop",
    "twee pop": "Indie / Pop",
    "power pop": "Indie / Pop",
    "pop rock": "Indie / Pop",
    "synth-pop": "Indie / Pop",
    "synthpop": "Indie / Pop",
    "electropop": "Indie / Pop",
    "hyperpop": "Indie / Pop",
    "new wave": "Indie / Pop",
    "shoegaze": "Indie / Pop",
    "Lo-Fi": "Indie / Pop",
    "singer-songwriter": "Indie / Pop",
    "j-pop": "Indie / Pop",
    "Korean": "Indie / Pop",
    "8-bit": "Indie / Pop",
    "experimental": "Indie / Pop",

    # Country / Folk
    "country": "Country / Folk",
    "Country": "Country / Folk",
    "Alt-country": "Country / Folk",
    "country pop": "Country / Folk",
    "folk": "Country / Folk",
    "indie folk": "Country / Folk",
    "neofolk": "Country / Folk",
    "americana": "Country / Folk",
    "bluegrass": "Country / Folk",

    # Funk / Soul
    "funk": "Funk / Soul",
    "jazz": "Funk / Soul",
    "acid jazz": "Funk / Soul",
    "nu jazz": "Funk / Soul",

    # junk / location tags -> unknown
    "australian": "Unknown",
    "american": "Unknown",
    "british": "Unknown",
    "irish": "Unknown",
    "french": "Unknown",
    "ivorian": "Unknown",
    "USA": "Unknown",
    "United States": "Unknown",
    "UK": "Unknown",
    "Israel": "Unknown",
    "Portugal": "Unknown",
    "spain": "Unknown",
    "curacao": "Unknown",
    "seen live": "Unknown",
    "my top songs": "Unknown",
    "female vocalists": "Unknown",
    "cover": "Unknown",
    "guitar": "Unknown",
}

# Manual fixes for artists with ambiguous OR incorrect genres based on our knowledge
# We looked up these artists and assigned the correct genre
manual = {
    "Fisher": "Electronic",
    "Polo & Pan": "Electronic",
    "Dope Lemon": "Indie / Pop",
    "Ocean Alley": "Rock",
    "Ben Sterling": "Electronic",
    "Torren Foot": "Electronic",
    "Dennis Cruz": "Electronic",
    "Adam Ten": "Electronic",
    "ISOxo": "Electronic",
    "Max Styler": "Electronic",
    "Sofia Camara": "Indie / Pop",
    "Saxsquatch": "Funk / Soul",
    "Shermanology": "Electronic",
    "Amble": "Indie / Pop",
    "Zinadelphia": "Hip-Hop / R&B",
    "Jev": "Electronic",

    "Badflower": "Rock",
    "Sarah Kinsley": "Indie / Pop",
    "Wasia Project": "Indie / Pop",

    # Last.fm mislabeled the genre
    "Dogpark": "Hardcore / Punk",     
    "Marilyn Manson": "Rock",         
    "Hozier": "Indie / Pop",         

    "Flyleaf with Lacey Sturm": "Rock",
    "Jack's Mannequin": "Indie / Pop",
    "Grace Bowers": "Rock",
    "The Criticals": "Rock",
    "Annicka": "Indie / Pop",
    "Raecola": "Electronic",
    "Linska": "Electronic",
    "The Stews": "Rock",
    "Alex Chapman + Zoe Gitter": "Electronic",
    "Dixon's Violin": "Electronic",
}


# Substring bucket the genre - this is a fallback for when the raw genre is not in our lookup table
def bucket(raw):
    if not raw:
        return "Other"

    mapped = genreMap.get(raw) or genreMap.get(raw.lower())
    if mapped:
        return mapped
        
    rl = raw.lower()
    if any(k in rl for k in ["metal", "djent", "deathcore"]):
        return "Metal"
    if any(k in rl for k in ["hardcore", "punk", "emo", "screamo"]):
        return "Hardcore / Punk"
    if any(k in rl for k in ["house", "techno", "electronic", "edm",
                              "dubstep", "trance", "bass", "drum and bass",
                              "dnb", "hardstyle", "garage", "minimal",
                              "electro", "disco"]):
        return "Electronic"
    if any(k in rl for k in ["hip-hop", "hip hop", "rap", "rnb", "r&b"]):
        return "Hip-Hop / R&B"
    if any(k in rl for k in ["country", "americana", "bluegrass", "folk",
                              "singer-songwriter"]):
        return "Country / Folk"
    if any(k in rl for k in ["indie", "pop", "synth", "shoegaze", "lo-fi", "dream"]):
        return "Indie / Pop"
    if any(k in rl for k in ["rock", "grunge", "alternative"]):
        return "Rock"
    if any(k in rl for k in ["funk", "soul", "jazz"]):
        return "Funk / Soul"
    if any(k in rl for k in ["reggaeton", "latin"]):
        return "Hip-Hop / R&B"
    if any(k in rl for k in ["industrial", "noise", "experimental"]):
        return "Rock"
    if any(k in rl for k in ["gospel", "blues", "neofolk"]):
        return "Country / Folk"
    return "Other"


def main():
    with open("output/artist_genres.json") as f:
        rawGenres = json.load(f)

    result = {}
    for artist, raw in rawGenres.items():
        bucketed = manual.get(artist) or bucket(raw)
        result[artist] = {"raw": raw, "bucketed": bucketed}

    with open("output/artist_genres_bucketed.json", "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    counts = Counter(v["bucketed"] for v in result.values())
    print(f"wrote {len(result)} rows -> artist_genres_bucketed.json")
    print("counts:")
    for genre, count in counts.most_common():
        print(f"  {genre}: {count}")

if __name__ == "__main__":
    main()
