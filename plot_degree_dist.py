import csv
import numpy as np
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

nodesFile = "output/nodes.csv"
edgesFile = "output/edges.csv"

name2idx = {}
with open(nodesFile) as f:
    for row in csv.DictReader(f):
        name2idx[row["Id"]] = len(name2idx)

G = nx.Graph()
G.add_nodes_from(range(len(name2idx)))
with open(edgesFile) as f:
    for row in csv.DictReader(f):
        G.add_edge(name2idx[row["Source"]], name2idx[row["Target"]])

degrees = [d for _, d in G.degree()]
meanDeg = float(np.mean(degrees))

fig, ax = plt.subplots(figsize=(8, 5))

ax.hist(degrees, bins=30, color="#4a90d9", edgecolor="white", linewidth=0.5)
ax.set_xlabel("Degree")
ax.set_ylabel("Frequency")
ax.set_title("Degree Distribution")
ax.axvline(meanDeg, color="red", linestyle="--", label=f"Mean = {meanDeg:.1f}")
ax.legend()

plt.tight_layout()
plt.savefig("output/degree_distribution.png", dpi=200, bbox_inches="tight")
plt.close(fig)
print(f"wrote output/degree_distribution.png")
print(f"{G.number_of_nodes()} nodes, {G.number_of_edges()} edges, "
      f"mean deg {meanDeg:.1f}, median {np.median(degrees):.1f}, max {max(degrees)}")
