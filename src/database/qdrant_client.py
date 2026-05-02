from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    Range,
    PayloadSchemaType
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
        if not self.client.collection_exists(settings.qdrant_collection_memories):
            self.client.create_collection(
                collection_name=settings.qdrant_collection_memories,
                vectors_config=VectorParams(
                    size=384,
                    distance=Distance.COSINE,
                    on_disk=True
                ),
                hnsw_config=HnswConfigDiff(
                    m=16,
                    ef_construct=100,
                    full_scan_threshold=10000
                )
            )
            self.client.create_payload_index(
                collection_name=settings.qdrant_collection_memories,
                field_name="x_coord",
                field_schema=PayloadSchemaType.FLOAT
            )
            self.client.create_payload_index(
                collection_name=settings.qdrant_collection_memories,
                field_name="y_coord",
                field_schema=PayloadSchemaType.FLOAT
            )
            self.client.create_payload_index(
                collection_name=settings.qdrant_collection_memories,
                field_name="z_coord",
                field_schema=PayloadSchemaType.FLOAT
            )
            self.client.create_payload_index(
                collection_name=settings.qdrant_collection_memories,
                field_name="timestamp",
                field_schema=PayloadSchemaType.INTEGER
            )

        if not self.client.collection_exists(settings.qdrant_collection_clusters):
            self.client.create_collection(
                collection_name=settings.qdrant_collection_clusters,
                vectors_config=VectorParams(
                    size=384,
                    distance=Distance.COSINE
                )
            )

    def insert_memory(
        self,
        vector: List[float],
        payload: Dict[str, Any],
        point_id: str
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
        payloads: List[Dict[str, Any]]
    ) -> List[str]:
        points = [
            PointStruct(id=str(uuid.uuid4()), vector=vec, payload=payload)
            for vec, payload in zip(vectors, payloads)
        ]
        self.client.upsert(
            collection_name=settings.qdrant_collection_memories,
            points=points
        )
        return [str(point.id) for point in points]

    def get_memories_in_bbox(
        self,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        z_min: float = -50,
        z_max: float = 50,
        limit: int = 500,
        offset: int = 0
    ) -> List[Dict]:
        filter_conditions = Filter(
            must=[
                FieldCondition(
                    key="x_coord",
                    range=Range(gte=x_min, lte=x_max)
                ),
                FieldCondition(
                    key="y_coord",
                    range=Range(gte=y_min, lte=y_max)
                ),
                FieldCondition(
                    key="z_coord",
                    range=Range(gte=z_min, lte=z_max)
                )
            ]
        )
        points = self.client.scroll(
            collection_name=settings.qdrant_collection_memories,
            scroll_filter=filter_conditions,
            limit=limit,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )[0]
        return [
            {
                "id": point.id,
                "x": point.payload.get("x_coord"),
                "y": point.payload.get("y_coord"),
                "z": point.payload.get("z_coord"),
                "title": point.payload.get("title", "Memory"),
                "memory_type": point.payload.get("memory_type", "text"),
                "color": point.payload.get("color", "#FFD700"),
                "timestamp": point.payload.get("timestamp")
            }
            for point in points
        ]

    def search_similar_memories(
        self,
        vector: List[float],
        limit: int = 10,
        score_threshold: float = 0.7
    ) -> List[Dict]:
        results = self.client.search(
            collection_name=settings.qdrant_collection_memories,
            query_vector=vector,
            limit=limit,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False
        )
        return [
            {
                "id": result.id,
                "score": result.score,
                **result.payload
            }
            for result in results
        ]

    def get_memory_by_id(self, memory_id: str) -> Optional[Dict]:
        points = self.client.retrieve(
            collection_name=settings.qdrant_collection_memories,
            ids=[memory_id],
            with_payload=True,
            with_vectors=True
        )
        if not points:
            return None
        point = points[0]
        return {
            "id": point.id,
            "vector": point.vector,
            **point.payload
        }

qdrant_manager = QdrantManager()
