import json
import shutil
from pathlib import Path

BASE = Path("datasets/raw/pilot")
OUTPUT = Path("datasets/processed/pilot")

IMAGES = OUTPUT / "images"
LABELS = OUTPUT / "labels"

IMAGES.mkdir(parents=True, exist_ok=True)
LABELS.mkdir(parents=True, exist_ok=True)

CLASSES = {
    "Embassichthys bathybius": 0,
    "Strongylocentrotus fragilis": 1
}

count = 0
review_count = 0
manifest = []

print("OceanSearch.ai - YOLO Dataset Preparation")

for json_file in BASE.rglob("*.json"):

    data = json.loads(json_file.read_text(encoding="utf-8"))
    image_path = json_file.parent / data["image"]

    W = data["width"]
    H = data["height"]

    labels = []
    needs_review = False

    for box in data["annotations"]:

        if box["concept"] not in CLASSES:
            continue

        if box.get("rejected") is True:
            continue

        if box["review"] != "VERIFIED":
            needs_review = True
            continue

        class_id = CLASSES[box["concept"]]

        x = box["x"]
        y = box["y"]
        w = box["width"]
        h = box["height"]

        if not (
            x >= 0 and y >= 0
            and w > 0 and h > 0
            and x + w <= W
            and y + h <= H
        ):
            needs_review = True
            continue

        x_center = (x + w / 2) / W
        y_center = (y + h / 2) / H

        labels.append(
            f"{class_id} {x_center:.6f} "
            f"{y_center:.6f} {w/W:.6f} {h/H:.6f}"
        )

    if not labels:
        continue

    shutil.copy2(image_path, IMAGES / image_path.name)

    label_path = LABELS / (image_path.stem + ".txt")

    label_path.write_text(
        "\n".join(labels) + "\n",
        encoding="utf-8"
    )

    manifest.append({
        "image": image_path.name,
        "source": data["source"],
        "timestamp": data["timestamp"],
        "license": data["license"],
        "needs_review": needs_review
    })

    if needs_review:
        review_count += 1

    count += 1
    print(f"Prepared image: {count}")

(OUTPUT / "manifest.json").write_text(
    json.dumps(manifest, indent=4),
    encoding="utf-8"
)

print("\nTotal images prepared:", count)
print("Images requiring annotation review:", review_count)
print("YOLO dataset preparation completed!")