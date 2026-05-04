from src.database.qdrant_client import qdrant_manager
from src.services.embedding_service import embedding_service


def get_qdrant_manager():
    return qdrant_manager


def get_embedding_service():
    return embedding_service
