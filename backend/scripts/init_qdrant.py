#!/usr/bin/env python
import sys
import os
import time
import random

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.qdrant_client import qdrant_manager
from src.services.embedding_service import embedding_service
from src.utils.geometry import SpatialIndex


def load_txt_files_from_folder(folder_path):
    txt_files = []
    for root, _, files in os.walk(folder_path):
        for file in files:
            if file.lower().endswith(".txt"):
                full_path = os.path.join(root, file)
                txt_files.append(full_path)

    return txt_files


def read_file_content(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        print(f"Skipping {file_path}: {e}")
        return None


def seed_from_folder(folder_path):
    txt_files = load_txt_files_from_folder(folder_path)

    if not txt_files:
        print("No .txt files found.")
        return

    memories = []

    for file_path in txt_files:
        content = read_file_content(file_path)

        if not content:
            continue

        # Optional: truncate very large files
        content = content[:2000]

        vector = embedding_service.embed_text(content)
        position = SpatialIndex.random_position_in_square(radius=25)

        stat = os.stat(file_path)

        payload = {
            "title": os.path.basename(file_path),
            "full_text": content,
            "file_path": file_path,

            # timestamps
            "timestamp": int(stat.st_ctime),

            # spatial
            "x_coord": position[0],
            "y_coord": position[1],

            # metadata
            "memory_type": "text",
            "memory_type": random.choice(["text", "photo", "audio"]),
            "emotion": random.choice(["joy", "calm", "nostalgia", "wonder"])
        }

        memories.append((vector, payload))

    if memories:
        qdrant_manager.insert_memories_batch(
            vectors=[m[0] for m in memories],
            payloads=[m[1] for m in memories]
        )

    print(f"Inserted {len(memories)} text memories from folder.")


if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memories")
    print(f"Seeding from folder: {folder}")
    seed_from_folder(folder)
    print("Done!")