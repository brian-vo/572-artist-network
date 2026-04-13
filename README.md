# Scripts
Do these in order - they build upon one another

`scrape_festivals.py` - Scrapes festival lists from API, filters for our 25 target festivals, scrapes lineups, cleans names, `festivals.json`.

`lookup_genres.py` - Scrapes Last.fm top tag for artists who appear at 2+ festivals, `artist_genres.json`.

`make_bucketed_genres.py` - Collapses tags into buckets + manual fixes,  `artist_genres_bucketed.json`.

`scrape_spotify_listeners.py` - Spotify monthly listeners, appends into `artist_genres_bucketed.json`

`export_csv.py` - Raw data into both `nodes.csv` / `edges.csv` for Gephi

`plot_degree_dist.py` - Simple matplotlib degree distro graph

`analysis.ipynb` - Analysis (communities, betweenness, cliques, etc)

`null_model.ipynb` - Configuration-model null on the graph

## Setup

```
pip install cloudscraper beautifulsoup4 lxml networkx matplotlib
```

Spotify step also needs:

```
pip install playwright && playwright install chromium
```