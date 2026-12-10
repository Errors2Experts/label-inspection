
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


# ============================= INSPECTION MODEL =============================

class Inspection(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        IMAGE_CAPTURE = "IMAGE_CAPTURE", "Image Capture"
        OCR_PROCESSING = "OCR_PROCESSING", "OCR Processing"
        OCR_COMPLETED = "OCR_COMPLETED", "OCR Completed"
        AI_PROCESSING = "AI_PROCESSING", "AI Processing"
        VERIFICATION_PENDING = "VERIFICATION_PENDING", "Verification Pending"
        VERIFIED = "VERIFIED", "Verified"
        EVALUATING = "EVALUATING", "Evaluating"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    inspection_number = models.CharField(
        max_length=30,
        unique=True,
    )

    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inspections",
    )

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.PROTECT,
        related_name="inspections",
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    remarks = models.TextField(blank=True, null=True)

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Inspection"
        verbose_name_plural = "Inspections"

    def __str__(self):
        return self.inspection_number


# =========================== INSPECTION IMAGE MODEL ===========================

class InspectionImage(models.Model):

    class ImageType(models.TextChoices):
        FRONT = "FRONT", "Front"
        BACK = "BACK", "Back"
        SIDE = "SIDE", "Side"
        INGREDIENTS = "INGREDIENTS", "Ingredients"
        NUTRITION = "NUTRITION", "Nutrition"
        OTHER = "OTHER", "Other"

    inspection = models.ForeignKey(
        Inspection,
        on_delete=models.CASCADE,
        related_name="images",
    )

    image = models.ImageField(
        upload_to="inspections/%Y/%m/%d/",
    )

    image_type = models.CharField(
        max_length=20,
        choices=ImageType.choices,
        default=ImageType.OTHER,
    )

    sequence = models.PositiveIntegerField(default=1)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sequence", "uploaded_at"]
        verbose_name = "Inspection Image"
        verbose_name_plural = "Inspection Images"
        constraints = [
            models.UniqueConstraint(
                fields=["inspection", "sequence"],
                name="unique_inspection_image_sequence",
            )
        ]

    def __str__(self):
        return (
            f"{self.inspection.inspection_number} - "
            f"{self.image_type} - Image {self.sequence}"
        )


# ================================ OCR RESULT MODEL ================================

class OCRResult(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    inspection_image = models.OneToOneField(
        InspectionImage,
        on_delete=models.CASCADE,
        related_name="ocr_result",
    )

    raw_text = models.TextField(blank=True)

    confidence = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1),
        ],
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    error_message = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"OCR - {self.inspection_image}"


# ================================ AI ANALYSIS MODEL ================================

class AIAnalysis(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    inspection = models.ForeignKey(
        Inspection,
        on_delete=models.CASCADE,
        related_name="ai_analyses",
    )

    structured_data = models.JSONField(default=dict, blank=True)

    confidence = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1),
        ],
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    error_message = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"AI Analysis - {self.inspection.inspection_number}"


# ========================= VERIFIED INSPECTION DATA MODEL =========================

class VerifiedInspectionData(models.Model):

    inspection = models.OneToOneField(
        Inspection,
        on_delete=models.CASCADE,
        related_name="verified_data",
    )

    product_name = models.CharField(max_length=255, blank=True)
    brand = models.CharField(max_length=255, blank=True)
    product_category = models.CharField(max_length=150,blank=True,help_text="Product category used for compliance evaluation.")
    product_type = models.CharField(
        max_length=20,
        choices=[
            ("FOOD", "Food"),
            ("NON_FOOD", "Non-Food"),
        ],
        blank=True,
        default="",
        help_text="Determines whether FSSAI compliance rules apply.",
    )


    # -------------------------------------------------
    # LEGAL METROLOGY - ADDITIONAL DECLARATIONS
    # -------------------------------------------------

    common_generic_name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Common or generic name of the commodity declared on the package.",
    )

    unit_sale_price = models.CharField(
        max_length=100,
        blank=True,
        help_text="Unit sale price declared on the package, where applicable.",
    )

    consumer_care_details = models.TextField(
        blank=True,
        help_text="Consumer care details such as name, address, phone number and email.",
    )

    country_of_origin = models.CharField(
        max_length=150,
        blank=True,
        help_text="Country of origin declared for imported commodities.",
    )

    packing_date = models.CharField(
        max_length=100,
        blank=True,
        help_text="Month and year or date of packing, as declared on the package.",
    )

    month_year_import = models.CharField(
        max_length=100,
        blank=True,
        help_text="Month and year of import, where applicable.",
    )

    import_date = models.CharField(
        max_length=100,
        blank=True,
        help_text="Import date declared on the package, where applicable.",
    )

    veg_non_veg = models.CharField(
        max_length=20,
        choices=[
            ('VEG', 'Vegetarian'),
            ('NON_VEG', 'Non-Vegetarian'),
            ('NOT_DETECTED', 'Symbol Not Detected'),
            ('UNCLEAR', 'Unclear'),
        ],
        blank=True,
        default='',
        help_text='Inspector-confirmed veg/non-veg symbol on the food package.',
    )

    mrp = models.CharField(
        max_length=50,
        blank=True,
        default=""
    )

    net_quantity = models.CharField(max_length=100, blank=True)
    manufacturing_date = models.CharField(max_length=100, blank=True)
    barcode = models.CharField(max_length=100, blank=True, null=True)
    barcode_type =models.CharField(max_length=50, blank=True, null=True)
    best_before = models.CharField(max_length=100, blank=True)
    expiry_date = models.CharField(max_length=100, blank=True)
    ingredients = models.TextField(blank=True)
    nutrition_information = models.JSONField(
        default=dict,
        blank=True,
        help_text="Inspector-verified nutrition information extracted from the food label.")
    fssai_license = models.CharField(max_length=100, blank=True)
    manufacturer = models.TextField(blank=True)
    packer = models.TextField(blank=True)
    importer = models.TextField(blank=True)
    other_declarations = models.TextField(blank=True)

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="verified_inspections",
    )

    verified_at = models.DateTimeField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Verified Data - {self.inspection.inspection_number}"


class InspectionProductCategory(models.Model):
    """
    Master list of product categories used by
    Gemini classification in the Inspection module.
    """

    name = models.CharField(
        max_length=150,
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Inspection Product Category"
        verbose_name_plural = "Inspection Product Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name
