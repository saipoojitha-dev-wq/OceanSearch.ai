
from fathomnet.api import images

species = [
    "Enteroctopus dofleini",
    "Embassichthys bathybius",
    "Strongylocentrotus fragilis"
]

print("OceanSearch.ai - Dataset Explorer")
print("-" * 45)

for name in species:
    data = images.find_by_concept(name)

    verified = sum(
        any(
            box.concept == name
            and getattr(box.reviewState, "value", box.reviewState) == "VERIFIED"
            and box.rejected is not True
            for box in image.boundingBoxes
        )
        for image in data
    )

    print(f"Species: {name}")
    print(f"Available images: {len(data)}")
    print(f"Images with verified species labels: {verified}")
    print("-" * 45)
