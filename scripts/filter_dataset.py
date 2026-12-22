import json
from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import urlsplit

BASE = Path("datasets/processed/pilot")

manifest = json.loads(
    (BASE / "manifest.json").read_text(encoding="utf-8")
)

candidates = []
review = []

class_names = {
    0: "Deepsea Sole",
    1: "Sea Urchin"
}

class_counts = Counter()
class_sessions = defaultdict(set)

for record in manifest:

    if record["needs_review"]:
        review.append(record)
        continue

    candidates.append(record)

    label_file = BASE / "labels" / (
        Path(record["image"]).stem + ".txt"
    )

    class_ids = {
        int(line.split()[0])
        for line in label_file.read_text().splitlines()
        if line.strip()
    }

    source = urlsplit(record["source"])
    session = source.netloc + source.path.rsplit("/", 1)[0]

    for class_id in class_ids:
        class_counts[class_id] += 1
        class_sessions[class_id].add(session)

(BASE / "candidate_manifest.json").write_text(
    json.dumps(candidates, indent=4),
    encoding="utf-8"
)

(BASE / "review_manifest.json").write_text(
    json.dumps(review, indent=4),
    encoding="utf-8"
)

print("OceanSearch.ai - Dataset Filtering")
print("-" * 45)

print("Total images:", len(manifest))
print("Candidate images:", len(candidates))
print("Images requiring review:", len(review))

print("\nSpecies distribution:")

for class_id, name in class_names.items():
    print(f"{name}: {class_counts[class_id]} images")
    print(f"Recording groups: {len(class_sessions[class_id])}")

print("\nDataset filtering completed!")