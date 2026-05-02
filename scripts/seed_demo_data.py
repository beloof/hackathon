#!/usr/bin/env python
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.qdrant_client import qdrant_manager
from src.services.embedding_service import embedding_service
from src.utils.geometry import SpatialIndex
import time
import random


def seed_demo_data():
    demo_texts = [
        "Sunset walk through the city",
        "Sketching my first motorcycle design",
        "Quiet train ride to the coast",
        "Birthday party with strangers who became friends",
        "Camping under the stars after the concert"
    ]
    memories = []
    for text in demo_texts:
        for j in range(5):
            variant = f"{text} (memory {j + 1})"
            vector = embedding_service.embed_text(variant)
            position = SpatialIndex.random_position_in_cube(radius=20)
            payload = {
                "title": text[:40],
                "full_text": variant,
                "timestamp": int(time.time()) - random.randint(0, 86400 * 180),
                "x_coord": position[0],
                "y_coord": position[1],
                "z_coord": position[2],
                "memory_type": random.choice(["text", "photo", "audio"]),
                "color": random.choice(["#FFD700", "#87CEEB", "#FF6B6B", "#4ECDC4"]),
                "emotion": random.choice(["joy", "calm", "nostalgia", "wonder"])
            }
            memories.append((vector, payload))
    qdrant_manager.insert_memories_batch(
        vectors=[m[0] for m in memories],
        payloads=[m[1] for m in memories]
    )
    print(f"Inserted {len(memories)} seed memories")


if __name__ == "__main__":
    print("Seeding demo data into Qdrant...")
    seed_demo_data()
    print("Done!")
