from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    Range,
    PayloadSchemaType,
)
from qdrant_client.http.models.models import HnswConfigDiff
from src.config import settings
from typing import List, Dict, Any, Optional
import uuid


class QdrantManager:
    def __init__(self):
        self.client = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            grpc_port=settings.qdrant_grpc_port,
            prefer_grpc=True
        )
        self._init_collections()

    def _init_collections(self):
        collections = self.client.get_collections().collections
        existing = [c.name for c in collections]

        if settings.qdrant_collection_memories not in existing:
            self.client.create_collection(
                collection_name=settings.qdrant_collection_memories,
                vectors_config=VectorParams(
                    size=1024,
                    distance=Distance.COSINE,
                    on_disk=True
                ),
                hnsw_config=HnswConfigDiff(
                    m=16,
                    ef_construct=100,
                    full_scan_threshold=10000
                )
            )
            for field, schema in [
                ("x_coord", PayloadSchemaType.FLOAT),
                ("y_coord", PayloadSchemaType.FLOAT),
                ("timestamp", PayloadSchemaType.INTEGER),
                ("cluster_id", PayloadSchemaType.INTEGER),
            ]:
                self.client.create_payload_index(
                    collection_name=settings.qdrant_collection_memories,
                    field_name=field,
                    field_schema=schema,
                )

        if settings.qdrant_collection_clusters not in existing:
            self.client.create_collection(
                collection_name=settings.qdrant_collection_clusters,
                vectors_config=VectorParams(size=1024, distance=Distance.COSINE)
            )

    def clear_collection(self):
        """Drop and recreate the memories collection."""
        self.client.delete_collection(settings.qdrant_collection_memories)
        self._init_collections()

    def insert_memory(
        self,
        vector: List[float],
        payload: Dict[str, Any],
        point_id: Optional[str] = None,
    ) -> str:
        if not point_id:
            point_id = str(uuid.uuid4())
        self.client.upsert(
            collection_name=settings.qdrant_collection_memories,
            points=[PointStruct(id=point_id, vector=vector, payload=payload)]
        )
        return point_id

    def insert_memories_batch(
        self,
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
        point_ids: Optional[List[str]] = None,
    ) -> List[str]:
        if point_ids is None:
            point_ids = [str(uuid.uuid4()) for _ in vectors]
        points = [
            PointStruct(id=pid, vector=vec, payload=payload)
            for pid, vec, payload in zip(point_ids, vectors, payloads)
        ]
        self.client.upsert(
            collection_name=settings.qdrant_collection_memories,
            points=points
        )
        return point_ids

    def update_payload(self, point_id: str, payload: Dict[str, Any]):
        self.client.set_payload(
            collection_name=settings.qdrant_collection_memories,
            payload=payload,
            points=[point_id],
        )

    def search_in_cluster(
        self,
        vector: List[float],
        cluster_id: int,
        limit: int = 4,
        score_threshold: float = 0.60,
    ) -> List[Dict]:
        """Filtered vector search within a single DBSCAN cluster."""
        results = self.client.search(
            collection_name=settings.qdrant_collection_memories,
            query_vector=vector,
            query_filter=Filter(
                must=[FieldCondition(key="cluster_id", match=MatchValue(value=cluster_id))]
            ),
            limit=limit,
            score_threshold=score_threshold,
            with_payload=False,
            with_vectors=False,
        )
        return [{"id": str(r.id), "score": r.score} for r in results]

    def get_memories_in_bbox(
        self,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        limit: int = 500,
    ) -> List[Dict]:
        points = self.client.scroll(
            collection_name=settings.qdrant_collection_memories,
            scroll_filter=Filter(
                must=[
                    FieldCondition(key="x_coord", range=Range(gte=x_min, lte=x_max)),
                    FieldCondition(key="y_coord", range=Range(gte=y_min, lte=y_max)),
                ]
            ),
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )[0]
        return [
            {
                "id": str(point.id),
                "x": point.payload.get("x_coord"),
                "y": point.payload.get("y_coord"),
                "title": point.payload.get("title", "Memory"),
                "memory_type": point.payload.get("memory_type", "text"),
                "timestamp": point.payload.get("timestamp"),
                "intensity": point.payload.get("intensity", 0.5),
                "connections": point.payload.get("connections", []),
                "cluster_id": point.payload.get("cluster_id", -1),
            }
            for point in points
        ]

    def search_similar_memories(
        self,
        vector: List[float],
        limit: int = 10,
        score_threshold: float = 0.7,
    ) -> List[Dict]:
        results = self.client.search(
            collection_name=settings.qdrant_collection_memories,
            query_vector=vector,
            limit=limit,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False,
        )
        return [{"id": str(r.id), "score": r.score, **r.payload} for r in results]

    def count_memories(self) -> int:
        return self.client.count(collection_name=settings.qdrant_collection_memories).count

    def scroll_all_with_vectors(self) -> List[Dict]:
        all_ids: List[str] = []
        all_payloads: Dict[str, Any] = {}

        scroll_kwargs: Dict[str, Any] = dict(
            collection_name=settings.qdrant_collection_memories,
            limit=100,
            with_payload=True,
            with_vectors=False,
        )
        while True:
            raw = self.client.scroll(**scroll_kwargs)
            batch, next_offset = raw[0], raw[1]
            for p in batch:
                pid = str(p.id)
                all_ids.append(pid)
                all_payloads[pid] = dict(p.payload)
            if not next_offset:
                break
            scroll_kwargs["offset"] = next_offset

        print(f"[refit] scrolled {len(all_ids)} IDs")
        if not all_ids:
            return []

        # gRPC returns empty vectors; use a plain HTTP client for bulk vector fetch
        from qdrant_client import QdrantClient as _QC
        http_client = _QC(host=settings.qdrant_host, port=settings.qdrant_port, prefer_grpc=False)

        points: List[Dict] = []
        for i in range(0, len(all_ids), 100):
            batch_ids = all_ids[i:i + 100]
            records = http_client.retrieve(
                collection_name=settings.qdrant_collection_memories,
                ids=batch_ids,
                with_payload=False,
                with_vectors=True,
            )
            for r in records:
                pid = str(r.id)
                vec = r.vector
                if isinstance(vec, dict):
                    vec = list(vec.values())[0] if vec else None
                if vec is None or len(vec) == 0:
                    continue
                points.append({"id": pid, "vector": list(vec), **all_payloads.get(pid, {})})

        print(f"[refit] vectors fetched: {len(points)}")
        return points

    def get_memory_by_id(self, memory_id: str) -> Optional[Dict]:
        points = self.client.retrieve(
            collection_name=settings.qdrant_collection_memories,
            ids=[memory_id],
            with_payload=True,
            with_vectors=True,
        )
        if not points:
            return None
        point = points[0]
        return {"id": str(point.id), "vector": point.vector, **point.payload}


qdrant_manager = QdrantManager()
