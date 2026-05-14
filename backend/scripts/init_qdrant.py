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
DBSCAN_EPS = 2.5        # max 2D distance (world units) to be in the same cluster
DBSCAN_MIN_SAMPLES = 4   # minimum stars per constellation (smaller clusters become strays)
SIM_THRESHOLD = 0.15      # minimum cosine similarity to draw a constellation edge
MAX_CONNECTIONS = 3      # max edges per star


TEXT_EXTS = {".txt", ".md"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a"}


def load_memory_files(folder_path):
    files = []
    for root, _, names in os.walk(folder_path):
        for name in names:
            ext = os.path.splitext(name)[1].lower()
            if ext in TEXT_EXTS | IMAGE_EXTS | AUDIO_EXTS:
                files.append(os.path.join(root, name))
    return files


def read_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        print(f"  Skipping {file_path}: {e}")
        return None


SPREAD = 50.0
MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "umap_model.pkl")


def project_to_2d(vectors):
    import umap
    import joblib
    from sklearn.decomposition import PCA

    n = len(vectors)
    arr = np.array(vectors)

    if n < 4:
        coords = PCA(n_components=2).fit_transform(arr)
        lo = [float(np.percentile(coords[:, i], 1)) for i in range(2)]
        hi = [float(np.percentile(coords[:, i], 99)) for i in range(2)]
        reducer = None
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
        lo = [float(np.percentile(coords[:, i], 1)) for i in range(2)]
        hi = [float(np.percentile(coords[:, i], 99)) for i in range(2)]

    for i in range(2):
        if hi[i] != lo[i]:
            coords[:, i] = (coords[:, i] - lo[i]) / (hi[i] - lo[i]) * 2 * SPREAD - SPREAD

    joblib.dump({"reducer": reducer, "lo": lo, "hi": hi, "spread": SPREAD}, MODEL_PATH)
    print(f"  UMAP model saved to {MODEL_PATH}")

    return coords


def compute_intensity(connection_count):
    base = 0.25 + (min(connection_count, MAX_CONNECTIONS) / MAX_CONNECTIONS) * 0.60
    noise = random.uniform(-0.08, 0.08)
    return round(max(0.2, min(1.0, base + noise)), 3)


def seed_from_folder(folder_path):
    files = load_memory_files(folder_path)
    if not files:
        print("No memory files found.")
        return

    # 1. embed — text files via text encoder, images via vision encoder
    print(f"Embedding {len(files)} files...")
    items = []  # (file_path, content_or_None, vector)
    for fp in files:
        ext = os.path.splitext(fp)[1].lower()
        if ext in IMAGE_EXTS:
            try:
                vector = embedding_service.embed_image(fp)
            except Exception as e:
                print(f"  Skipping {fp}: {e}")
                continue
            items.append((fp, None, vector))
        elif ext in AUDIO_EXTS:
            try:
                vector = embedding_service.embed_audio(fp)
            except Exception as e:
                print(f"  Skipping {fp}: {e}")
                continue
            items.append((fp, None, vector))
        else:
            content = read_file(fp)
            if not content:
                continue
            vector = embedding_service.embed_text(content[:2000])
            items.append((fp, content, vector))

    n = len(items)
    vectors = [item[2] for item in items]

    # 2. UMAP → 2D
    print("Projecting to 2D with UMAP...")
    coords = project_to_2d(vectors)  # also saves umap_model.pkl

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
            "full_text": content or "",
            "file_path": fp,
            "timestamp": int(stat.st_ctime),
            "x_coord": float(coords[i][0]),
            "y_coord": float(coords[i][1]),
            "memory_type": {
                ".txt": "text", ".md": "text",
                ".jpg": "photo", ".jpeg": "photo", ".png": "photo", ".webp": "photo",
                ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".m4a": "audio",
                ".mp4": "video", ".webm": "video", ".mov": "video",
            }.get(os.path.splitext(fp)[1].lower(), "text"),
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

    # 6. MST per cluster → constellation edges
    # Build a minimum spanning tree for each cluster (weight = 1 - cosine_similarity),
    # then commit edges strongest-first while respecting the degree cap.
    # MST structure produces natural chains and branches instead of similarity cliques.
    print("Computing constellation edges (MST per cluster)...")
    from sklearn.metrics.pairwise import cosine_similarity as cos_sim
    from scipy.sparse.csgraph import minimum_spanning_tree
    from scipy.sparse import csr_matrix

    cluster_indices = {}
    for i, label in enumerate(labels):
        if label != -1:
            cluster_indices.setdefault(int(label), []).append(i)

    vecs = np.array(vectors)
    candidate_edges = []  # (weight, i, j) — lower weight = stronger similarity

    for idxs in cluster_indices.values():
        if len(idxs) < 2:
            continue
        sims = cos_sim(vecs[idxs])
        dist = np.clip(1.0 - sims, 0, None)
        mst = minimum_spanning_tree(csr_matrix(dist)).toarray()
        for a in range(len(idxs)):
            for b in range(a + 1, len(idxs)):
                w = mst[a][b] if mst[a][b] > 0 else mst[b][a]
                if w > 0:
                    candidate_edges.append((w, idxs[a], idxs[b]))

    candidate_edges.sort()  # ascending weight = strongest similarity first
    print(f"  {len(candidate_edges)} MST edges")

    degree = {pid: 0 for pid in point_ids}
    adjacency = {pid: [] for pid in point_ids}

    for w, i, j in candidate_edges:
        pid, cid = point_ids[i], point_ids[j]
        if degree[pid] >= MAX_CONNECTIONS or degree[cid] >= MAX_CONNECTIONS:
            continue
        adjacency[pid].append(cid)
        adjacency[cid].append(pid)
        degree[pid] += 1
        degree[cid] += 1

    n_edges = sum(len(v) for v in adjacency.values()) // 2
    print(f"  {n_edges} undirected edges committed")

    for pid in point_ids:
        conn = adjacency[pid]
        qdrant_manager.update_payload(pid, {
            "connections": conn,
            "intensity": compute_intensity(len(conn)),
        })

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
