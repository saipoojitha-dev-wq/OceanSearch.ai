import json
import hashlib
from pathlib import Path
from collections import Counter
import cv2

BASE = Path("datasets/raw/pilot")

seen = set()
species_counts = Counter()

valid = 0
duplicates = 0
invalid = 0

print("OceanSearch.ai - Dataset Validator")
print("-" * 45)

for json_file in BASE.rglob("*.json"):

    data = json.loads(json_file.read_text(encoding="utf-8"))
    image_path = json_file.parent / data["image"]

    img = cv2.imread(str(image_path))

    if img is None:
        invalid += 1
        continue

    H, W = img.shape[:2]

    if (W, H) != (data["width"], data["height"]):
        invalid += 1
        continue

    boxes = [
        box for box in data["annotations"]
        if box["review"] == "VERIFIED"
        and box.get("rejected") is not True
        and box["concept"] == data["species"]
    ]

    if not boxes:
        invalid += 1
        continue

    correct = all(
        box["x"] >= 0
        and box["y"] >= 0
        and box["width"] > 0
        and box["height"] > 0
        and box["x"] + box["width"] <= W
        and box["y"] + box["height"] <= H
        for box in boxes
    )

    if not correct:
        invalid += 1
        continue

    image_hash = hashlib.sha256(
        image_path.read_bytes()
    ).hexdigest()

    if image_hash in seen:
        duplicates += 1
        continue

    seen.add(image_hash)
    valid += 1
    species_counts[data["species"]] += 1

print("\nDATASET VALIDATION REPORT")
print("-" * 45)

print("Valid unique images:", valid)
print("Exact duplicate images:", duplicates)
print("Invalid images:", invalid)

print("\nSpecies distribution:")

for name, count in species_counts.items():
    print(f"{name}: {count}")

print("\nDataset validation completed!")