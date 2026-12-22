import json
from pathlib import Path
from PIL import Image, ImageDraw

BASE = Path("datasets/processed/pilot")
OUTPUT = Path("outputs/review")

OUTPUT.mkdir(parents=True, exist_ok=True)

records = json.loads(
    (BASE / "candidate_manifest.json").read_text(
        encoding="utf-8"
    )
)

CLASSES = {
    0: "Deepsea Sole",
    1: "Sea Urchin"
}

PER_PAGE = 6

for start in range(0, len(records), PER_PAGE):

    sheet = Image.new("RGB", (1200, 1200), "#101820")
    draw = ImageDraw.Draw(sheet)

    for i, record in enumerate(records[start:start + PER_PAGE]):

        image_path = BASE / "images" / record["image"]

        img = Image.open(image_path).convert("RGB")
        img.thumbnail((580, 340))

        W, H = img.size
        annotation = ImageDraw.Draw(img)

        label_path = BASE / "labels" / (
            image_path.stem + ".txt"
        )

        for line in label_path.read_text().splitlines():

            if not line.strip():
                continue

            c, x, y, w, h = map(float, line.split())

            x1 = (x - w / 2) * W
            y1 = (y - h / 2) * H
            x2 = (x + w / 2) * W
            y2 = (y + h / 2) * H

            annotation.rectangle(
                (x1, y1, x2, y2),
                outline="lime",
                width=3
            )

            annotation.text(
                (x1, max(0, y1 - 15)),
                CLASSES[int(c)],
                fill="lime",
                stroke_width=1,
                stroke_fill="black"
            )

        col = i % 2
        row = i // 2

        px = col * 600 + 10
        py = row * 400 + 10

        sheet.paste(img, (px, py))

        draw.text(
            (px, py + 350),
            f"Image {start + i + 1}: {image_path.stem}",
            fill="white"
        )

    page = start // PER_PAGE + 1

    sheet.save(OUTPUT / f"review_{page}.png")

    print(f"Review sheet {page} created")

print("\nVisual review sheets completed!")