
from pathlib import Path

from inspections.barcode_services import extract_barcode_from_image


IMAGE_FOLDER = Path("test_images")

image_extensions = {".jpg", ".jpeg", ".png", ".webp"}

all_results = []

for image_path in IMAGE_FOLDER.iterdir():

    if image_path.suffix.lower() not in image_extensions:
        continue

    print(f"\nTesting image: {image_path.name}")

    results = extract_barcode_from_image(image_path)

    if results:
        for barcode in results:
            print("Barcode:", barcode["barcode"])
            print("Type:", barcode["barcode_type"])

            all_results.append({
                "product_image": image_path.name,
                **barcode
            })
    else:
        print("No barcode detected.")

print("\n========== FINAL SUMMARY ==========")

print("Images processed:", len([
    p for p in IMAGE_FOLDER.iterdir()
    if p.suffix.lower() in image_extensions
]))

print("Total barcodes detected:", len(all_results))

for result in all_results:
    print(result)
