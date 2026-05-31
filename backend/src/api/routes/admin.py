from fastapi import APIRouter, BackgroundTasks
from src.database.qdrant_manager import qdrant_manager
import os
import random
import numpy as np

router = APIRouter()

SPREAD = 50.0
DBSCAN_EPS = 2.5
DBSCAN_MIN_SAMPLES = 4
SIM_THRESHOLD = 0.15
MAX_CONNECTIONS = 3

_UMAP_MODEL_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "umap_model.pkl")
)

_refit_running = False


def _compute_intensity(conn_count: int) -> float:
    base = 0.25 + (min(conn_count, MAX_CONNECTIONS) / MAX_CONNECTIONS) * 0.60
    noise = random.uniform(-0.08, 0.08)
    return round(max(0.2, min(1.0, base + noise)), 3)


def run_refit(seed: int):
    global _refit_running
    try:
        import umap
        import joblib
        from sklearn.cluster import DBSCAN
        from sklearn.metrics.pairwise import cosine_similarity as cos_sim
        from scipy.sparse.csgraph import minimum_spanning_tree
        from scipy.sparse import csr_matrix

        print(f"[refit] starting with seed={seed}")
        points = qdrant_manager.scroll_all_with_vectors()
        if not points:
            print("[refit] no points found")
            return

        ids = [p["id"] for p in points]
        vectors = [p["vector"] for p in points]
        arr = np.array(vectors)
        n = len(ids)

        # UMAP
        reducer = umap.UMAP(
            n_components=2, metric="cosine",
            n_neighbors=min(8, n - 1),
            min_dist=0.1, spread=2.0,
            random_state=seed,
        )
        coords = reducer.fit_transform(arr)

        lo = [float(np.percentile(coords[:, i], 1)) for i in range(2)]
        hi = [float(np.percentile(coords[:, i], 99)) for i in range(2)]
        for i in range(2):
            if hi[i] != lo[i]:
                coords[:, i] = (coords[:, i] - lo[i]) / (hi[i] - lo[i]) * 2 * SPREAD - SPREAD

        joblib.dump({"reducer": reducer, "lo": lo, "hi": hi, "spread": SPREAD}, _UMAP_MODEL_PATH)

        # DBSCAN
        labels = DBSCAN(eps=DBSCAN_EPS, min_samples=DBSCAN_MIN_SAMPLES).fit_predict(coords)
        n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
        print(f"[refit] {n_clusters} clusters")

        # MST per cluster
        cluster_indices: dict = {}
        for i, label in enumerate(labels):
            if label != -1:
                cluster_indices.setdefault(int(label), []).append(i)

        candidate_edges = []
        for idxs in cluster_indices.values():
            if len(idxs) < 2:
                continue
            sims = cos_sim(arr[idxs])
            dist = np.clip(1.0 - sims, 0, None)
            mst = minimum_spanning_tree(csr_matrix(dist)).toarray()
            for a in range(len(idxs)):
                for b in range(a + 1, len(idxs)):
                    w = mst[a][b] if mst[a][b] > 0 else mst[b][a]
                    if w > 0:
                        candidate_edges.append((w, idxs[a], idxs[b]))

        candidate_edges.sort()
        degree = {pid: 0 for pid in ids}
        adjacency: dict = {pid: [] for pid in ids}

        for w, i, j in candidate_edges:
            pid, cid = ids[i], ids[j]
            if degree[pid] >= MAX_CONNECTIONS or degree[cid] >= MAX_CONNECTIONS:
                continue
            adjacency[pid].append(cid)
            adjacency[cid].append(pid)
            degree[pid] += 1
            degree[cid] += 1

        # Update all payloads
        for i, pid in enumerate(ids):
            conn = adjacency[pid]
            qdrant_manager.update_payload(pid, {
                "x_coord": float(coords[i][0]),
                "y_coord": float(coords[i][1]),
                "cluster_id": int(labels[i]),
                "connections": conn,
                "intensity": _compute_intensity(len(conn)),
            })

        print(f"[refit] done — {n} stars, {n_clusters} clusters, seed={seed}")
    finally:
        _refit_running = False


@router.post("/refit")
async def refit_constellation(background_tasks: BackgroundTasks):
    global _refit_running
    if _refit_running:
        return {"status": "already_running"}
    seed = random.randint(0, 9999)
    _refit_running = True
    background_tasks.add_task(run_refit, seed)
    return {"status": "started", "seed": seed}


@router.get("/refit/status")
async def refit_status():
    return {"running": _refit_running}
