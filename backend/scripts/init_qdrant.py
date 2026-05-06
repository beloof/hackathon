#!/usr/bin/env python
import sys
import os
import random
import uuid
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.qdrant_manager import qdrant_manager
from src.services.embedding_service import embedding_service

# --- tuning knobs ---
DBSCAN_EPS = 18         # max 2D distance (world units) to be in the same cluster
DBSCAN_MIN_SAMPLES = 2   # minimum stars to form a cluster (rest are strays)
SIM_THRESHOLD = 0.1    # minimum Qdrant cosine similarity to draw a constellation edge
MAX_CONNECTIONS = 3      # max edges per star


def load_txt_files(folder_path):
    files = []
    for root, _, names in os.walk(folder_path):
        for name in names:
            if name.lower().endswith(".txt"):
                files.append(os.path.join(root, name))
    return files


def read_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        print(f"  Skipping {file_path}: {e}")
        return None


def project_to_2d(vectors, spread=50.0):
    import umap
    from sklearn.decomposition import PCA

    n = len(vectors)
    arr = np.array(vectors)

    if n < 4:
        coords = PCA(n_components=2).fit_transform(arr)
    else:
        reducer = umap.UMAP(
            n_components=2,
            metric="cosine",
            n_neighbors=min(8, n - 1),
            min_dist=0.1,
            spread=2.0,
            random_state=42,
        )
        coords = reducer.fit_transform(arr)

    # percentile rescaling so outliers don't compress the map
    for i in range(2):
        lo, hi = np.percentile(coords[:, i], [1, 99])
        if hi != lo:
            coords[:, i] = (coords[:, i] - lo) / (hi - lo) * 2 * spread - spread

    return coords


def compute_intensity(connection_count):
    base = 0.25 + (min(connection_count, MAX_CONNECTIONS) / MAX_CONNECTIONS) * 0.60
    noise = random.uniform(-0.08, 0.08)
    return round(max(0.2, min(1.0, base + noise)), 3)


def seed_from_folder(folder_path):
    files = load_txt_files(folder_path)
    if not files:
        print("No .txt files found.")
        return

    # 1. embed
    print(f"Embedding {len(files)} files...")
    items = []  # (file_path, content, vector)
    for fp in files:
        content = read_file(fp)
        if not content:
            continue
        vector = embedding_service.embed_text(content[:2000])
        items.append((fp, content, vector))

    n = len(items)
    vectors = [item[2] for item in items]

    # 2. UMAP → 2D
    print("Projecting to 2D with UMAP...")
    coords = project_to_2d(vectors)

    # 3. DBSCAN → cluster labels (-1 = stray, 0/1/2/... = cluster)
    print("Clustering with DBSCAN...")
    from sklearn.cluster import DBSCAN
    labels = DBSCAN(eps=DBSCAN_EPS, min_samples=DBSCAN_MIN_SAMPLES).fit_predict(coords)
    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    n_strays = int(np.sum(labels == -1))
    print(f"  {n_clusters} clusters, {n_strays} stray stars")

    # 4. generate IDs upfront (needed so connections can reference them)
    point_ids = [str(uuid.uuid4()) for _ in items]

    # 5. insert everything — cluster_id stored, connections filled later
    print("Inserting stars into Qdrant...")
    payloads = []
    for i, (fp, content, _) in enumerate(items):
        stat = os.stat(fp)
        payloads.append({
            "title": os.path.basename(fp),
            "full_text": content,
            "file_path": fp,
            "timestamp": int(stat.st_ctime),
            "x_coord": float(coords[i][0]),
            "y_coord": float(coords[i][1]),
            "memory_type": random.choice(["text", "photo", "audio"]),
            "emotion": random.choice(["joy", "calm", "nostalgia", "wonder"]),
            "cluster_id": int(labels[i]),
            "connections": [],
            "intensity": 0.3,
        })

    qdrant_manager.insert_memories_batch(
        vectors=vectors,
        payloads=payloads,
        point_ids=point_ids,
    )

    # 6. compute constellation edges via Qdrant filtered similarity search
    # (points must be in Qdrant first so the search can find them)
    print("Computing constellation edges with Qdrant filtered search...")
    total_edges = 0
    for i, (pid, label) in enumerate(zip(point_ids, labels)):
        if label == -1:
            # stray star — no connections, dim intensity
            qdrant_manager.update_payload(pid, {"intensity": compute_intensity(0)})
            continue

        # search for similar stars within the same DBSCAN cluster
        results = qdrant_manager.search_in_cluster(
            vector=vectors[i],
            cluster_id=int(label),
            limit=MAX_CONNECTIONS + 1,   # +1 because self is included
            score_threshold=SIM_THRESHOLD,
        )
        # exclude self
        connections = [r["id"] for r in results if r["id"] != pid][:MAX_CONNECTIONS]
        total_edges += len(connections)

        qdrant_manager.update_payload(pid, {
            "connections": connections,
            "intensity": compute_intensity(len(connections)),
        })

    print(f"  {total_edges} directed edges (≈{total_edges // 2} visible lines)")
    print(f"Inserted {n} memories.")


if __name__ == "__main__":
    folder = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memories"
    )
    print("Clearing existing data...")
    qdrant_manager.clear_collection()
    print(f"Seeding from: {folder}")
    seed_from_folder(folder)
    print("Done!")
