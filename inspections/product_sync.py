"""Add / update the Product Catalogue entry for an inspected product.

Called after the inspector verifies the label. Rules:
  - The inspection already has a product -> only fill that product's EMPTY fields (never overwrite catalogue data).
  - No product -> find one by barcode, otherwise create a new catalogue product from the verified label data.
  - The inspection is linked to the product so History / Reports show it.
Nothing here may break verification, so callers wrap it in try/except.
"""
import re
from decimal import Decimal, InvalidOperation

from products.gtin import is_valid_gtin, normalize_gtin, to_gtin14
from products.models import Product


def _price(value):
    match = re.search(r'\d+(?:\.\d+)?', str(value or '').replace(',', ''))
    if not match:
        return None
    try:
        return Decimal(match.group(0))
    except InvalidOperation:
        return None


def _find_existing(barcode):
    digits = normalize_gtin(barcode)
    if not digits:
        return None
    if is_valid_gtin(digits):
        found = Product.objects.filter(gtin14=to_gtin14(digits)).first()
        if found:
            return found
    return Product.objects.filter(barcode=digits).first()


def _fill_blank(product, values):
    changed = []
    for field, value in values.items():
        if value in (None, '', {}):
            continue
        if not getattr(product, field):
            setattr(product, field, value)
            changed.append(field)
    return changed


def sync_product_from_inspection(inspection, verified, user=None):
    values = {
        'name': (verified.product_name or '').strip(),
        'brand': (verified.brand or '').strip(),
        'category': (verified.product_category or '').strip(),
        'net_quantity': (verified.net_quantity or '').strip(),
        'mrp': _price(verified.mrp),
        'ingredients': (verified.ingredients or '').strip(),
        'manufacturer': (verified.manufacturer or '').strip()[:255],
        'fssai_license': (verified.fssai_license or '').strip()[:30],
    }

    product = inspection.product or _find_existing(verified.barcode)

    if product is None:
        if not values['name']:
            return None  # nothing meaningful to add
        digits = normalize_gtin(verified.barcode)
        product = Product(
            name=values['name'][:255],
            created_by=inspection.inspector,
            source_data={'from_inspection': inspection.inspection_number},
        )
        if digits and is_valid_gtin(digits):
            product.gtin = digits
        elif digits:
            product.barcode = digits[:100]
        _fill_blank(product, {k: v for k, v in values.items() if k != 'name'})
        product.save()
    else:
        changed = _fill_blank(product, values)
        if changed:
            product.updated_by = user or inspection.inspector
            product.save()

    # Use the first label photo as the catalogue front image when the product has none.
    if not product.front_image:
        image = inspection.images.order_by('sequence').first()
        if image and image.image:
            product.front_image.name = image.image.name
            product.save(update_fields=['front_image'])

    if inspection.product_id != product.pk:
        inspection.product = product
        inspection.save(update_fields=['product', 'updated_at'])
    return product
