# Memory Constellations

Hackathon project (May 2026). Personal memories (texts, photos, sounds) become stars in a night sky. Memories that mean similar things sit close together and are linked into constellations.

## How it works

1. **Embedding**: each memory is embedded with [ImageBind](https://github.com/facebookresearch/ImageBind), which maps text, images and audio into one shared vector space, so a photo and a text about the same place land near each other.
2. **Storage and search**: vectors are stored in **Qdrant** (a vector database) and searched there.
3. **2D map**: **UMAP** projects the vectors to 2D star positions. The fitted UMAP model is saved, so new memories can be placed on the map without recomputing it.
4. **Constellations**: **DBSCAN** groups nearby stars into clusters; stars outside any cluster stay as strays. Inside each cluster, a **minimum spanning tree** with edge weight `1 − cosine similarity` gives the constellation lines.
5. **Frontend**: React + TypeScript draws the sky on a canvas: pan and zoom, a telescope (focus) mode, memory upload, and a diary that finds memories related to what you write.

```
frontend (Vite, React, TS, canvas)
   │  /api, /files  (proxied to :8000)
backend (FastAPI)
   ├─ services/embedding_service.py   ImageBind (text / image / audio)
   ├─ database/qdrant_manager.py      Qdrant collections and similarity search
   ├─ scripts/init_qdrant.py          seed: embed → UMAP → DBSCAN → MST
   └─ api/routes/                     memories, viewport, diary, admin
Qdrant (Docker)
```

## Run it

You need Python 3.11, Node 18+ and Docker. ImageBind downloads its weights (several GB) the first time it runs. A GPU is used if one is available; otherwise it falls back to the CPU, which is slow.

```bash
# 1. Vector database
cd backend
docker compose up -d

# 2. Backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install git+https://github.com/facebookresearch/ImageBind.git
cp .env.example .env

# 3. Seed the sky from backend/memories/ (also writes umap_model.pkl)
python scripts/init_qdrant.py

# 4. Start the API
uvicorn src.main:app --reload --port 8000

# 5. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

`umap_model.pkl` is generated, not committed. Re-run step 3 after cloning, or call `POST /api/admin/refit` to recompute the layout (UMAP + DBSCAN + MST) from what is already in Qdrant.

## API

| Method | Route | What it does |
|---|---|---|
| POST | `/api/memories/upload` | Add a memory (text, image or audio); embed it and place it with the saved UMAP model |
| GET | `/api/memories/{id}` | Get one memory |
| POST | `/api/viewport/visible-stars` | Stars inside the current view |
| POST | `/api/viewport/nearby-stars` | Stars near a point |
| POST | `/api/diary/inject` | Memories similar to a diary entry |
| POST | `/api/diary/search` | Search memories related to a text and locate them on the map |
| POST | `/api/admin/refit` | Recompute the layout in the background |
| GET | `/api/admin/refit/status` | Is a refit running? |

Tests: `cd backend && pytest`

## Known limits (hackathon scope)

- CORS allows every origin. Restrict it before deploying.
- There are no users or authentication. Everyone shares one sky.
- New memories are placed with `umap.transform`, which drifts as the collection grows; a refit fixes the layout.
- The clustering thresholds (`DBSCAN_EPS`, `DBSCAN_MIN_SAMPLES`) are tuned by eye for the sample data.
