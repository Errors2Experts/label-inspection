import zxingcpp
from PIL import Image



def extract_barcode_from_image(image_file):
    """
    Extract barcode values and barcode formats
    from a Django image file.
    """

    try:
        with image_file.open("rb") as file:
            image = Image.open(file).convert("RGB")

            barcodes = zxingcpp.read_barcodes(image)

            results = []

            for barcode in barcodes:
                results.append({
                    "barcode": barcode.text,
                    "barcode_type": str(barcode.format),
                })

            return results

    except Exception as e:
        print(f"Barcode extraction error: {e}")
        return []

def extract_inspection_barcodes(inspection):
    """
    Extract barcodes from all images belonging to an inspection.
    """

    detected_barcodes = []

    for inspection_image in inspection.images.all():

        barcodes = extract_barcode_from_image(
            inspection_image.image
        )

        detected_barcodes.extend(barcodes)

    # Remove duplicate barcode values
    unique_barcodes = []
    seen_barcodes = set()

    for barcode in detected_barcodes:

        barcode_value = barcode["barcode"]

        if barcode_value not in seen_barcodes:
            seen_barcodes.add(barcode_value)
            unique_barcodes.append(barcode)

    return unique_barcodes