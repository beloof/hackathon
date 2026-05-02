#!/usr/bin/env python
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.qdrant_client import qdrant_manager
from src.services.embedding_service import embedding_service
from src.utils.geometry import SpatialIndex
import time
import random


def seed_demo_memories():
    demo_texts = [
        "First day learning to surf in Santa Cruz",
        "My grandmother's homemade apple pie recipe",
        "Late night coding session that fixed the bug",
        "Rainy morning coffee at that tiny cafe",
        "Proposal at the Golden Gate Bridge at sunset",
        "Failed attempt at baking sourdough bread",
        "Phone call with an old friend after 5 years",
        "Discovering my favorite band at a small venue",
        "Moving to a new city with one suitcase",
        "The smell of jasmine in summer evenings"
    ]
    memories = []
    for text in demo_texts:
        for j in range(10):
            variant = f"{text} (memory {j + 1})"
            vector = embedding_service.embed_text(variant)
            position = SpatialIndex.random_position_in_cube(radius=30)
            payload = {
                "title": text[:40],
                "full_text": variant,
                "timestamp": int(time.time()) - random.randint(0, 86400 * 365),
                "x_coord": position[0],
                "y_coord": position[1],
                "z_coord": position[2],
                "memory_type": random.choice(["text", "photo", "audio"]),
                "color": random.choice(["#FFD700", "#87CEEB", "#FF6B6B", "#4ECDC4"]),
                "emotion": random.choice(["joy", "nostalgia", "excitement", "calm"])
            }
            memories.append((vector, payload))
    qdrant_manager.insert_memories_batch(
        vectors=[m[0] for m in memories],
        payloads=[m[1] for m in memories]
    )
    print(f"Inserted {len(memories)} demo memories")


if __name__ == "__main__":
    print("Initializing Qdrant collections...")
    print("Seeding demo data...")
    seed_demo_memories()
    print("Done!")
