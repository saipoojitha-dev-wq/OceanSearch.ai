
import cv2
import json
from pathlib import Path

BASE = Path("datasets/raw/pilot")
OUTPUT = Path("outputs/inspection")

OUTPUT.mkdir(parents=True, exist_ok=True)

count = 0

print("OceanSearch.ai - Dataset Inspector")

for json_file in BASE.rglob("*.json"):

    with open(json_file, encoding="utf-8") as file:
        data = json.load(file)

    image_path = json_file.parent / data["image"]
    img = cv2.imread(str(image_path))

    if img is None:
        print(f"Cannot read: {image_path}")
        continue

    for box in data["annotations"]:

        if box["review"] != "VERIFIED":
            continue

        if box.get("rejected") is True:
            continue

        if box["concept"] != data["species"]:
            continue

        x = int(box["x"])
        y = int(box["y"])
        w = int(box["width"])
        h = int(box["height"])

        cv2.rectangle(
            img,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

        cv2.putText(
            img,
            box["concept"],
            (x, max(15, y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (0, 255, 0),
            1
        )

    output_path = OUTPUT / (
        data["species"].replace(" ", "_")
        + "_" + data["uuid"] + ".png"
    )

    if cv2.imwrite(str(output_path), img):
        count += 1
        print(f"Inspected image: {count}")

print(f"\nTotal inspected images: {count}")
print("Dataset inspection completed!")
