from django.contrib import admin

from .models import *

admin.site.register(Inspection)
admin.site.register(InspectionImage)
admin.site.register(OCRResult)
admin.site.register(AIAnalysis)
admin.site.register(VerifiedInspectionData)
@admin.register(InspectionProductCategory)
class InspectionProductCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    list_editable = (
        "is_active",
    )

    ordering = (
        "name",
    )
