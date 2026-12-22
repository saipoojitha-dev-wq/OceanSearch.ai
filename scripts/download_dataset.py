from fathomnet.api import images
from pathlib import Path
from urllib.request import urlopen
from PIL import Image
from io import BytesIO
import json

species = [
    "Embassichthys bathybius",
    "Strongylocentrotus fragilis"
]

LIMIT = 20
BASE = Path("datasets/raw/pilot")

print("OceanSearch.ai - Dataset Downloader", flush=True)

for name in species:
    print(f"\nDownloading: {name}", flush=True)

    folder = BASE / name.replace(" ", "_")
    folder.mkdir(parents=True, exist_ok=True)

    data = images.find_by_concept(name)
    count = 0

    for record in data:

        if record.valid is False:
            continue

        boxes = [
            box for box in record.boundingBoxes
            if box.concept == name
            and getattr(box.reviewState, "value", box.reviewState) == "VERIFIED"
            and box.rejected is not True
        ]

        if not boxes:
            continue

        try:
            with urlopen(record.url, timeout=30) as response:
                content = response.read()

            with Image.open(BytesIO(content)) as img:
                extension = img.format.lower()
                width, height = img.size
                img.verify()

            if (width, height) != (record.width, record.height):
                continue

            filename = f"{record.uuid}.{extension}"
            (folder / filename).write_bytes(content)

            metadata = {
                "uuid": str(record.uuid),
                "species": name,
                "image": filename,
                "source": record.url,
                "license": record.imageLicense,
                "width": width,
                "height": height,
                "latitude": record.latitude,
                "longitude": record.longitude,
                "depth": record.depthMeters,
                "timestamp": record.timestamp,
                "annotations": [
                    {
                        "concept": box.concept,
                        "x": box.x,
                        "y": box.y,
                        "width": box.width,
                        "height": box.height,
                        "review": str(getattr(
                            box.reviewState, "value", box.reviewState
                        )),
                        "rejected": box.rejected,
                        "license": box.annotationLicense
                    }
                    for box in record.boundingBoxes
                ]
            }

            (folder / f"{record.uuid}.json").write_text(
                json.dumps(metadata, indent=4, default=str),
                encoding="utf-8"
            )

            count += 1
            print(f"Downloaded: {count}/{LIMIT}", flush=True)

            if count >= LIMIT:
                break

        except Exception as e:
            print(f"Download failed: {e}")

    print(f"Total downloaded: {count}")

print("\nDataset collection completed!")