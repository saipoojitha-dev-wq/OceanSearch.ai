import json
from pathlib import Path
from urllib.parse import urlsplit
from collections import defaultdict

BASE = Path("datasets/processed/pilot")
manifest = json.loads(
    (BASE / "manifest.json").read_text(encoding="utf-8")
)

sessions = defaultdict(list)
review_count = 0

print("OceanSearch.ai - Recording Session Checker")
print("-" * 45)

for record in manifest:

    source = urlsplit(record["source"])

    session = source.netloc + source.path.rsplit("/", 1)[0]

    sessions[session].append(record)

    if record["needs_review"]:
        review_count += 1

for number, (session, records) in enumerate(
    sessions.items(), start=1
):
    print(f"\nSession candidate {number}")
    print("Source:", session)
    print("Images:", len(records))

print("\n" + "-" * 45)
print("Total images:", len(manifest))
print("Candidate recording groups:", len(sessions))
print("Images requiring review:", review_count)
print("Session checking completed!")
