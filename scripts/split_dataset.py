import json
import random
import shutil
from pathlib import Path
from collections import defaultdict
from urllib.parse import urlsplit

BASE = Path("datasets/processed/pilot")
OUTPUT = Path("datasets/processed/yolo")

records = json.loads(
    (BASE / "candidate_manifest.json").read_text(
        encoding="utf-8"
    )
)

groups = defaultdict(list)

for record in records:
    source = urlsplit(record["source"])
    session = source.netloc + source.path.rsplit("/", 1)[0]
    groups[session].append(record)

group_names = list(groups.keys())

# Read the species classes in each image
for record in records:
    label = BASE / "labels" / (
        Path(record["image"]).stem + ".txt"
    )

    record["classes"] = {
        int(line.split()[0])
        for line in label.read_text().splitlines()
        if line.strip()
    }

random.seed(42)

best_split = None
best_score = float("inf")

# Find a split containing both species in each set
for attempt in range(3000):

    random.shuffle(group_names)

    n = len(group_names)
    a = int(n * 0.70)
    b = int(n * 0.85)

    split_groups = {
        "train": group_names[:a],
        "val": group_names[a:b],
        "test": group_names[b:]
    }

    splits = {
        name: [
            record
            for group in selected
            for record in groups[group]
        ]
        for name, selected in split_groups.items()
    }

    if not all(
        set().union(*(r["classes"] for r in items))
        == {0, 1}
        for items in splits.values()
    ):
        continue

    targets = {"train": 0.70, "val": 0.15, "test": 0.15}

    score = sum(
        abs(len(splits[name]) / len(records) - ratio)
        for name, ratio in targets.items()
    )

    if score < best_score:
        best_score = score
        best_split = splits

if best_split is None:
    raise RuntimeError("Not enough independent groups.")

if OUTPUT.exists():
    raise RuntimeError("YOLO output folder already exists.")

print("OceanSearch.ai - Dataset Splitter")
print("-" * 45)

for split, items in best_split.items():

    image_folder = OUTPUT / "images" / split
    label_folder = OUTPUT / "labels" / split

    image_folder.mkdir(parents=True, exist_ok=True)
    label_folder.mkdir(parents=True, exist_ok=True)

    for record in items:

        image = BASE / "images" / record["image"]
        label = BASE / "labels" / (image.stem + ".txt")

        shutil.copy2(image, image_folder / image.name)
        shutil.copy2(label, label_folder / label.name)

    print(f"\n{split.upper()}: {len(items)} images")

    print("Deepsea Sole:", sum(
        0 in r["classes"] for r in items
    ))

    print("Sea Urchin:", sum(
        1 in r["classes"] for r in items
    ))

print("\nDataset splitting completed!")