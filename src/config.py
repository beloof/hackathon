from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_grpc_port: int = 6334
    qdrant_collection_memories: str = "memories"
    qdrant_collection_clusters: str = "clusters"
    embedding_model: str = "all-MiniLM-L6-v2"
    environment: str = "development"
    world_size: int = 100

    class Config:
        env_file = ".env"

settings = Settings()
