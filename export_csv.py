# -> nodes.csv + edges.csv for Gephi import

import csv
import json
from collections import Counter, defaultdict
from itertools import combinations

import networkx as nx

inputFile = "output/festivals.json"
bucketedFile = "output/artist_genres_bucketed.json"
outputNodes = "output/nodes.csv"
outputEdges = "output/edges.csv"
minEdgeWeight = 2

FEST_META_FIELDS = [
    "region", "country", "state", "city", "month",
]

def joinField(meta, key):
    return "; ".join(sorted(meta[key]))

def main():
    with open(inputFile) as f:
        festivals = json.load(f)
    print(f"{len(festivals)} festivals")

    with open(bucketedFile) as f:
        bucketed = json.load(f)

    artistFestivals = Counter()
    artistToFests = defaultdict(list)
    artistMeta = defaultdict(lambda: defaultdict(set))

    edgeWeights = Counter()

    for fest in festivals:
        # Get unique artists for the festival
        artists = list(dict.fromkeys(fest["artists"]))
        # Append artist to the festival, and add the festival metadata to the artist
        for a in artists:
            artistFestivals[a] += 1
            artistToFests[a].append(fest["festival"])
            for field in FEST_META_FIELDS:
                val = fest.get(field)
                if val:
                    artistMeta[a][field].add(str(val))
            for tag in fest.get("genre_tags", []):
                artistMeta[a]["genre_tags"].add(tag)
        for pair in combinations(artists, 2):
            edgeWeights[frozenset(pair)] += 1

    G = nx.Graph()
    # Add nodes for each artist, with the number of festivals they appear in
    for artist, count in artistFestivals.items():
        G.add_node(artist, festival_count=count)
    for pair, weight in edgeWeights.items():
        a, b = tuple(pair)
        G.add_edge(a, b, weight=weight)

    multi = {a for a, c in artistFestivals.items() if c >= 2}
    H = G.subgraph(multi).copy()
    # Remove edges with weight less than 2.
    weak = [(u, v) for u, v, d in H.edges(data=True) if d["weight"] < minEdgeWeight]
    H.remove_edges_from(weak)
    H.remove_nodes_from(list(nx.isolates(H)))
    print(f"filtered network: {H.number_of_nodes()} nodes, {H.number_of_edges()} edges")

    weightedDegree = {
        n: sum(d["weight"] for _, _, d in H.edges(n, data=True))
        for n in H.nodes()
    }

    def mode(values):
        if not values:
            return ""
        return Counter(values).most_common(1)[0][0]

    MONTH_TO_SEASON = {
        "1": "Winter", "2": "Winter",
        "3": "Spring", "4": "Spring", "5": "Spring",
        "6": "Summer", "7": "Summer", "8": "Summer",
        "9": "Fall", "10": "Fall", "11": "Fall",
        "12": "Winter",
    }

    artistPrimaryRegion = {}
    artistPrimaryMonth = {}
    artistSeason = {}
    for node in H.nodes():
        meta = artistMeta[node]
        artistPrimaryRegion[node] = mode(list(meta["region"]))
        artistPrimaryMonth[node] = mode(list(meta["month"]))
        artistSeason[node] = MONTH_TO_SEASON.get(artistPrimaryMonth[node], "")

    with open(outputNodes, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Id", "Label",
            "genre_raw", "genre_bucketed",
            "spotify_monthly_listeners",
            "festival_count", "weighted_degree",
            "festivals",
            "regions", "countries", "states", "cities", "months",
            "festival_genre_tags",
            "primary_region", "primary_month", "season",
        ])
        for node in H.nodes():
            info = bucketed.get(node, {})
            meta = artistMeta[node]
            writer.writerow([
                node, node,
                info.get("raw", ""),
                info.get("bucketed", "Unknown"),
                info.get("spotify_monthly_listeners", ""),
                artistFestivals[node],
                weightedDegree[node],
                "; ".join(artistToFests[node]),
                joinField(meta, "region"),
                joinField(meta, "country"),
                joinField(meta, "state"),
                joinField(meta, "city"),
                joinField(meta, "month"),
                joinField(meta, "genre_tags"),
                artistPrimaryRegion[node],
                artistPrimaryMonth[node],
                artistSeason[node],
            ])
    print(f"wrote {outputNodes} ({H.number_of_nodes()} rows)")

    with open(outputEdges, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Source", "Target", "Weight"])
        for u, v, d in H.edges(data=True):
            writer.writerow([u, v, d["weight"]])
    print(f"wrote {outputEdges} ({H.number_of_edges()} rows)")


if __name__ == "__main__":
    main()
