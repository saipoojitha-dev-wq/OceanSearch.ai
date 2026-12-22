
from ultralytics import YOLO
from pathlib import Path
from collections import Counter
import cv2
import time

print("OceanSearch.ai - Marine AI Explorer")

model = YOLO("models/mbari_315k_yolov8.pt")

print("Supported classes:", len(model.names))

image_path = "datasets/raw/octopus_sample.png"

start = time.perf_counter()

results = model.predict(
    source=image_path,
    conf=0.25,
    imgsz=640,
    device="cpu"
)

elapsed = time.perf_counter() - start

counts = Counter()

for result in results:
    for box in result.boxes:
        name = model.names[int(box.cls.item())]
        confidence = box.conf.item()

        counts[name] += 1

        print(f"{name} - Confidence: {confidence:.2%}")

    output = Path("outputs/pretrained_prediction.png")
    output.parent.mkdir(parents=True, exist_ok=True)

    cv2.imwrite(str(output), result.plot())

print("\nSpecies and Group Summary")

for name, count in counts.items():
    print(f"{name}: {count}")

print("Total detections:", sum(counts.values()))
print(f"Processing time: {elapsed:.2f} seconds")
print("Marine image analysis completed!")
