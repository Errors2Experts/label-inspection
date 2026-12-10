import logging

from accounts.permissions import scope_by_owner
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import *
from .serializers import *
from .ocr_service import extract_text
from .ai_service import extract_label_data
from .compliance_service import evaluate_inspection_compliance
from compliance.services import ComplianceError
from .barcode_services import extract_inspection_barcodes
from .product_sync import sync_product_from_inspection

logger = logging.getLogger(__name__)



from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import parser_classes

# This is for postman testing remove after the testing
@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def test_ocr(request):
    image = request.FILES.get("image")

    if not image:
        return Response(
            {"detail": "Upload an image using the 'image' field."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if image.size > 10 * 1024 * 1024:
        return Response(
            {"detail": "Image size must not exceed 10 MB."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        result = extract_text(image)

        return Response({
            "raw_text": result["raw_text"],
            "confidence": result["confidence"],
        })

    except Exception:
        logger.exception("Temporary OCR test failed")
        return Response(
            {"detail": "OCR processing failed. Check server logs."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

# This is for postman testing remove after the testing
@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def test_ai_extraction(request):
    image = request.FILES.get("image")

    if not image:
        return Response(
            {"detail": "Upload an image using the 'image' field."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if image.size > 10 * 1024 * 1024:
        return Response(
            {"detail": "Image size must not exceed 10 MB."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Step 1: Extract text from the uploaded image.
    try:
        ocr_result = extract_text(image)
        raw_text = ocr_result["raw_text"].strip()

        if not raw_text:
            return Response(
                {"detail": "OCR did not extract any text."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    except Exception:
        logger.exception("AI test: OCR failed")
        return Response(
            {"detail": "OCR processing failed. Check server logs."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Step 2: Pass OCR text to the existing Gemini extraction service.
    try:
        structured_data = extract_label_data(raw_text)

        return Response(
            {
                "raw_text": raw_text,
                "ocr_confidence": ocr_result["confidence"],
                "structured_data": structured_data,
            },
            status=status.HTTP_200_OK,
        )

    except Exception as exc:
        logger.exception("Standalone AI extraction test failed")

        return Response(
            {
                "detail": "AI extraction failed.",
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

class InspectionViewSet(viewsets.ModelViewSet):
    """
    Handles inspection CRUD operations and related workflow APIs.
    """

    serializer_class = InspectionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            scope_by_owner(Inspection.objects.all(), self.request.user, "inspector")
            .select_related("product", "inspector")
            .prefetch_related("images", "ai_analyses")
        )

    def perform_create(self, serializer):
        serializer.save(inspector=self.request.user)

    # ======================== INSPECTION IMAGES ========================

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="images",
    )
    def images(self, request, pk=None):
        inspection = self.get_object()

        if request.method == "GET":
            images = inspection.images.all()

            serializer = InspectionImageSerializer(
                images,
                many=True,
                context={"request": request},
            )

            return Response(serializer.data)

        if "image" not in request.FILES:
            return Response(
                {"detail": "Upload an image using the 'image' field."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = InspectionImageSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            last_sequence = (
                InspectionImage.objects
                .filter(inspection=inspection)
                .order_by("-sequence")
                .values_list("sequence", flat=True)
                .first()
            )

            next_sequence = (last_sequence or 0) + 1

            image = serializer.save(
                inspection=inspection,
                sequence=next_sequence,
            )

            # Record the inspection start time only once,
            # after the first image has been uploaded successfully.
            if inspection.started_at is None:
                inspection.started_at = timezone.now()

            if inspection.status == Inspection.Status.DRAFT:
                inspection.status = Inspection.Status.IMAGE_CAPTURE

            inspection.save(
                update_fields=["started_at", "status", "updated_at"]
            )

        return Response(
            InspectionImageSerializer(
                image,
                context={"request": request},
            ).data,
            status=status.HTTP_201_CREATED,
        )

    # ============================ OCR ============================
    
    @action(
        detail=True,
        methods=["get", "post"],
        url_path="ocr",
    )
    def ocr(self, request, pk=None):
        inspection = self.get_object()

        # GET: Return OCR results already stored in the database.
        if request.method == "GET":
            results = OCRResult.objects.filter(
                inspection_image__inspection=inspection
            ).select_related("inspection_image")

            serializer = OCRResultSerializer(
                results,
                many=True,
            )

            return Response(serializer.data)

        # POST: Actually process the uploaded images.
        images = list(inspection.images.all())

        if not images:
            return Response(
                {
                    "detail": (
                        "Upload at least one inspection image "
                        "before starting OCR."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
                
        inspection.status = Inspection.Status.OCR_PROCESSING
        inspection.save(update_fields=["status", "updated_at"])

        results = []
        succeeded = 0
        failed = 0

        for image in images:
            # One OCRResult per image, as defined by your model.
            ocr_result, _ = OCRResult.objects.get_or_create(
                inspection_image=image,
            )

            ocr_result.status = OCRResult.Status.PROCESSING
            ocr_result.error_message = ""
            ocr_result.processed_at = None
            ocr_result.save(
                update_fields=[
                    "status",
                    "error_message",
                    "processed_at",
                ]
            )

            try:
                extraction = extract_text(image.image)

                ocr_result.raw_text = extraction["raw_text"]
                ocr_result.confidence = extraction["confidence"]
                ocr_result.status = OCRResult.Status.COMPLETED
                ocr_result.error_message = ""
                ocr_result.processed_at = timezone.now()

                ocr_result.save(
                    update_fields=[
                        "raw_text",
                        "confidence",
                        "status",
                        "error_message",
                        "processed_at",
                    ]
                )

                succeeded += 1

            except Exception:
                # Keep technical details in server logs rather than
                # returning internal errors to the API caller.
                logger.exception(
                    "OCR failed for inspection %s, image %s",
                    inspection.inspection_number,
                    image.pk,
                )

                ocr_result.status = OCRResult.Status.FAILED
                ocr_result.error_message = (
                    "OCR processing failed. Check server logs."
                )
                ocr_result.processed_at = timezone.now()

                ocr_result.save(
                    update_fields=[
                        "status",
                        "error_message",
                        "processed_at",
                    ]
                )

                failed += 1

            results.append(ocr_result)

        # Mark the stage as completed only if every image succeeds.
        inspection.status = (
            Inspection.Status.OCR_COMPLETED
            if failed == 0
            else Inspection.Status.FAILED
        )
        inspection.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "detail": "OCR processing finished.",
                "inspection_number": inspection.inspection_number,
                "inspection_status": inspection.status,
                "total_images": len(images),
                "succeeded": succeeded,
                "failed": failed,
                "results": OCRResultSerializer(
                    results,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )

 
    # ======================== AI ANALYSIS ========================

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="ai_analysis",
    )


    def ai_analysis(self, request, pk=None):
        inspection = self.get_object()

        if request.method == "GET":
            analysis = (
                AIAnalysis.objects
                .filter(inspection=inspection)
                .order_by("-id")
                .first()
            )

            if analysis is None:
                return Response(
                    {"detail": "No AI analysis exists for this inspection."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            return Response(AIAnalysisSerializer(analysis).data)

        # POST: Allow AI extraction only after OCR is completed,
        # or when retrying a failed inspection.
        if inspection.status not in [
            Inspection.Status.OCR_COMPLETED,
            Inspection.Status.FAILED,
        ]:
            return Response(
                {
                    "detail": (
                        "AI extraction is allowed only after OCR completion "
                        "or when retrying a failed inspection."
                    ),
                    "inspection_status": inspection.status,
                },
                status=status.HTTP_409_CONFLICT,
            )

        # Ensure the Gemini key is configured.
        if not settings.GEMINI_API_KEY:
            return Response(
                {"detail": "Gemini API key is not configured on the server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Retrieve successfully completed OCR results.
        ocr_results = (
            OCRResult.objects
            .filter(
                inspection_image__inspection=inspection,
                status="COMPLETED",
            )
            .select_related("inspection_image")
            .order_by("inspection_image__sequence")
        )

        ocr_section = []

        for result in ocr_results:
            if result.raw_text and result.raw_text.strip():
                ocr_section.append(
                    f"Image sequence {result.inspection_image.sequence}:\n"
                    f"{result.raw_text.strip()}"
                )

        if not ocr_section:
            return Response(
                {
                    "detail": (
                        "No completed OCR text was found. "
                        "Run OCR successfully before AI extraction."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Retrieve all uploaded inspection images in sequence order.
        inspection_images = list(
            inspection.images.order_by("sequence", "uploaded_at")
        )

        if not inspection_images:
            return Response(
                {
                    "detail": (
                        "No uploaded inspection images were found. "
                        "Upload images before AI extraction."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Create a record so processing failures can also be tracked.
        analysis = AIAnalysis.objects.create(
            inspection=inspection,
            status="PROCESSING",
            error_message="",
        )

        inspection.status = "AI_PROCESSING"
        inspection.save(update_fields=["status", "updated_at"])

        try:
            combined_ocr_text = "\n\n".join(ocr_section)

            # Pass both OCR text and actual uploaded images to Gemini.
            structured_data = extract_label_data(
                combined_ocr_text,
                image_files=[
                    inspection_image.image
                    for inspection_image in inspection_images
                ],
            )

            analysis.structured_data = structured_data
            analysis.status = "COMPLETED"
            analysis.error_message = ""
            analysis.processed_at = timezone.now()

            # A re-run replaces the earlier analyses instead of piling up rows.
            AIAnalysis.objects.filter(inspection=inspection).exclude(
                pk=analysis.pk
            ).delete()

            analysis.save(
                update_fields=[
                    "structured_data",
                    "status",
                    "error_message",
                    "processed_at",
                ]
            )

            inspection.status = Inspection.Status.VERIFICATION_PENDING
            inspection.save(update_fields=["status", "updated_at"])

            return Response(
                AIAnalysisSerializer(analysis).data,
                status=status.HTTP_200_OK,
            )

        except Exception as exe:
            logger.exception(
                "AI extraction failed for inspection %s",
                inspection.pk,
            )

            analysis.status = "FAILED"
            analysis.error_message = str(exe)[:2000]
            analysis.processed_at = timezone.now()

            analysis.save(
                update_fields=[
                    "structured_data",
                    "status",
                    "error_message",
                    "processed_at",
                ]
            )

            inspection.status = Inspection.Status.FAILED
            inspection.save(update_fields=["status", "updated_at"])

            return Response(
                {
                    "detail": (
                        "AI extraction failed. Check the Django server logs "
                        "for the underlying error."
                    ),
                    "analysis_id": analysis.pk,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="verify",
    )
    def verify(self, request, pk=None):
        inspection = self.get_object()

        # GET: Return AI-extracted fields for review and any
        # previously saved verified data.
        if request.method == "GET":
            analysis = (
                AIAnalysis.objects
                .filter(
                    inspection=inspection,
                    status=AIAnalysis.Status.COMPLETED,
                )
                .order_by("-processed_at", "-id")
                .first()
            )

            verified_data = (
                VerifiedInspectionData.objects
                .filter(inspection=inspection)
                .first()
            )

            # Extract barcode information from all uploaded inspection images.
            barcodes = extract_inspection_barcodes(inspection)

            return Response({
                "inspection_id": inspection.pk,
                "inspection_number": inspection.inspection_number,
                "inspection_status": inspection.status,
                "ai_analysis": (
                    AIAnalysisSerializer(analysis).data
                    if analysis else None
                ),
                "verified_data": (
                    VerifiedDataSerializer(verified_data).data
                    if verified_data else None
                ),
                "barcodes": barcodes,
            })

        # POST: Verification requires a completed AI analysis.
        with transaction.atomic():
            # Lock the inspection while the verification is saved.
            inspection = (
                Inspection.objects
                .select_for_update()
                .get(pk=inspection.pk)
            )

            # Verification is allowed while pending, and an inspector may also
            # correct an already verified / completed inspection (re-verification).
            editable_states = {
                Inspection.Status.VERIFICATION_PENDING,
                Inspection.Status.VERIFIED,
                Inspection.Status.COMPLETED,
            }
            if inspection.status not in editable_states:
                return Response(
                    {
                        "detail": (
                            "This inspection is not awaiting verification."
                        ),
                        "inspection_status": inspection.status,
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            analysis = (
                AIAnalysis.objects
                .filter(
                    inspection=inspection,
                    status=AIAnalysis.Status.COMPLETED,
                )
                .order_by("-processed_at", "-id")
                .first()
            )

            if analysis is None:
                return Response(
                    {
                        "detail": (
                            "A completed AI analysis is required "
                            "before inspector verification."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not isinstance(analysis.structured_data, dict):
                return Response(
                    {
                        "detail": (
                            "AI analysis data is invalid. "
                            "Run AI extraction again."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Resolve product category for compliance evaluation.
            product_category = ""

            # Priority 1: Use the linked Product category.
            if inspection.product_id:
                product_category = (
                    inspection.product.category or ""
                ).strip()

            # Priority 2: Use the previously saved verified category.
            if not product_category:
                existing_verified_data = (
                    VerifiedInspectionData.objects
                    .filter(inspection=inspection)
                    .first()
                )

                if existing_verified_data:
                    product_category = (
                        existing_verified_data.product_category or ""
                    ).strip()

            # Priority 3: Use the category submitted by the inspector.
            if not product_category:
                product_category = request.data.get("product_category", "")

                if not isinstance(product_category, str):
                    product_category = ""

                product_category = product_category.strip()

            # Validate category.
            if not product_category:
                return Response(
                    {
                        "success": False,
                        "detail": (
                            "Product category is required. "
                            "Please select a category before verification."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            # Prevent an empty submission from being marked verified.
            editable_fields = {
                "product_name",
                "brand",
                "mrp",
                "veg_non_veg",
                "net_quantity",
                "manufacturing_date",
                "best_before",
                "expiry_date",
                "batch_number",
                "storage_instructions",
                "barcode",
                "barcode_type",
                "ingredients",
                "nutrition_information",
                "fssai_license",
                "manufacturer",
                "packer",
                "importer",
                "other_declarations",
            }

            submitted_fields = editable_fields.intersection(
                request.data.keys()
            )

            if not submitted_fields:
                return Response(
                    {
                        "detail": (
                            "Submit at least one reviewed label field."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            verified_data = (
                VerifiedInspectionData.objects
                .filter(inspection=inspection)
                .first()
            )

            # Copy request data and insert the resolved category.
            verification_data = request.data.copy()
            verification_data["product_category"] = product_category

            serializer = VerifiedDataSerializer(
                instance=verified_data,
                data=verification_data,
                partial=verified_data is not None,
                context={"request": request},
            )

            serializer.is_valid(raise_exception=True)

            verified_data = serializer.save(
                inspection=inspection,
                verified_by=request.user,
                verified_at=timezone.now(),
                is_verified=True,
            )

            inspection.status = Inspection.Status.VERIFIED
            remarks = request.data.get("inspector_remarks")
            if isinstance(remarks, str):
                inspection.remarks = remarks.strip()
            inspection.save(
                update_fields=["status", "remarks", "updated_at"]
            )
                
        # Verification transaction has committed successfully.
        # Add / update the Product Catalogue entry (must never block verification).
        try:
            sync_product_from_inspection(inspection, verified_data, request.user)
        except Exception:
            logger.exception(
                "Product catalogue sync failed for inspection %s",
                inspection.inspection_number,
            )

        # Now start Compliance evaluation separately.

        inspection.status = Inspection.Status.EVALUATING
        inspection.save(update_fields=["status", "updated_at"])

        try:
            compliance_result = evaluate_inspection_compliance(
                inspection=inspection,
                user=request.user,
            )

            # Compliance evaluation succeeded.
            inspection.status = Inspection.Status.COMPLETED
            inspection.completed_at = timezone.now()

            inspection.save(
                update_fields=[
                    "status",
                    "completed_at",
                    "updated_at",
                ]
            )

            return Response(
                {
                    "detail": (
                        "Inspector verification and compliance evaluation "
                        "completed successfully."
                    ),
                    "inspection_status": inspection.status,
                    "verified_data": VerifiedDataSerializer(
                        verified_data
                    ).data,
                    "compliance_result": {
                        "id": compliance_result.pk,
                        "overall_status": compliance_result.overall_status,
                        "pack_name": compliance_result.pack_name,
                        "pack_version": compliance_result.pack_version,

                        "compliant_count": compliance_result.compliant_count,
                        "non_compliant_count": compliance_result.non_compliant_count,
                        "requires_verification_count": (
                            compliance_result.verification_count
                        ),
                        "not_applicable_count": (
                            compliance_result.not_applicable_count
                        ),
                    },
                },
                status=status.HTTP_200_OK,
            )

        except Exception as exc:
            logger.exception(
                "Compliance evaluation failed for inspection %s",
                inspection.inspection_number,
            )

            # Keep verified data. A technical evaluation failure
            # must not be treated as a product compliance violation.
            inspection.status = Inspection.Status.VERIFIED
            inspection.save(
                update_fields=["status", "updated_at"]
            )

            return Response(
                {
                    "detail": (
                        "Inspection verification succeeded, but compliance "
                        "evaluation could not be completed."
                    ),
                    "inspection_status": inspection.status,
                    "verified_data": VerifiedDataSerializer(
                        verified_data
                    ).data,
                    "compliance_evaluation": {
                        "status": "FAILED",
                        "message": (
                            str(exc)
                            if isinstance(exc, ComplianceError)
                            else "Check the Django server logs for the evaluation error."
                        ),
                        "can_retry": True,
                    },
                },
                status=status.HTTP_200_OK,
            )

    # ================= RETRY COMPLIANCE EVALUATION =================

    @action(detail=True, methods=["post"], url_path="evaluate")
    def evaluate(self, request, pk=None):
        """
        Re-run the compliance evaluation for an inspection that was verified but
        whose evaluation failed (for example, no rule pack existed for its category).
        """
        inspection = self.get_object()

        if inspection.status != Inspection.Status.VERIFIED:
            return Response(
                {
                    "detail": "Only a verified inspection awaiting evaluation can be re-evaluated.",
                    "inspection_status": inspection.status,
                },
                status=status.HTTP_409_CONFLICT,
            )

        inspection.status = Inspection.Status.EVALUATING
        inspection.save(update_fields=["status", "updated_at"])

        try:
            result = evaluate_inspection_compliance(inspection=inspection, user=request.user)
        except ComplianceError as exc:
            inspection.status = Inspection.Status.VERIFIED
            inspection.save(update_fields=["status", "updated_at"])
            return Response(
                {"detail": str(exc), "inspection_status": inspection.status},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        except Exception:
            logger.exception("Re-evaluation failed for inspection %s", inspection.inspection_number)
            inspection.status = Inspection.Status.VERIFIED
            inspection.save(update_fields=["status", "updated_at"])
            return Response(
                {
                    "detail": "Compliance evaluation could not be completed. Check the server logs.",
                    "inspection_status": inspection.status,
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        inspection.status = Inspection.Status.COMPLETED
        inspection.completed_at = timezone.now()
        inspection.save(update_fields=["status", "completed_at", "updated_at"])
        return Response(
            {
                "detail": "Compliance evaluation completed.",
                "inspection_status": inspection.status,
                "compliance_result": {
                    "id": result.pk,
                    "overall_status": result.overall_status,
                    "pack_name": result.pack_name,
                    "pack_version": result.pack_version,
                },
            }
        )
